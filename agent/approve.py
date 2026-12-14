"""Approve or reject the agent's proposals, and keep the proposal log.

    uv run agent/approve.py trap ingest run1/draft      add a run's proposals and research to the log, pending
    uv run agent/approve.py trap ingest run2/land       add a run's landing to the log: the run and the questions its data raise
    uv run agent/approve.py trap list                   each pending proposal with its lane, decider, and changes
    uv run agent/approve.py trap approve P1 P2 --on 2025-07-03 --commit
    uv run agent/approve.py trap reject P4 --note "Not until the CRM cleanup lands" --commit
    uv run agent/approve.py trap approve all            the evals' mode: approve every pending proposal in order
    uv run agent/approve.py trap check                  fail if the dbt project's metric file differs from the log

Code computes each proposal's decider and lane when it's decided, from the tree as it stands then, and refuses a
proposal whose changes no longer apply. --on stamps the company's date (default: the day after it was proposed,
and never before the last decision); git keeps the real one. --by names who decided (default: the decider).
Approving writes the approved metrics to companies/<company>/dbt/models/metrics/agent.yml. With --commit, each call
is one commit, for one decider, that records who decided.
"""

import argparse
import datetime
import pathlib
import shutil
import subprocess
import sys

import yaml

import tree as T
from session import ROOT, approved_metrics, reconcile_check


def metric_file(company: str) -> pathlib.Path:
    return ROOT / "companies" / company / "dbt" / "models" / "metrics" / "agent.yml"


def metric_text(log: T.Log) -> str:
    metrics = list(approved_metrics(log).values())
    return ("# The metrics the approved tree uses. agent/approve.py writes this file from the proposal log; don't edit it.\n"
            + yaml.safe_dump({"metrics": metrics}, sort_keys=False, allow_unicode=True, width=110))


def describe(c: dict, log: T.Log) -> str:
    """One change in plain words."""
    if "add_node" in c:
        x = c["add_node"]
        what = f"metric {x['metric']}" if x.get("metric") else f"not measured; needs {x.get('needs')}"
        return f"Add node {x['node']}, {x['name']} ({what})" + (f", formula {x['formula']}" if x.get("formula") else "")
    if "set_target" in c:
        x = c["set_target"]
        return f"Target on node {x['node']}: {x['value']} by {x['by']}, counting from {x['from']}"
    if "add_driver" in c:
        x = c["add_driver"]
        return f"Driver {x['driver']} ({x['sign']}): {x['statement']}"
    if "accept_research" in c:
        rid = c["accept_research"]["research"]
        r = log.research.get(rid, {})
        tests = "; ".join(f"{t['driver']} {t['direction']}: {t['finding']}" for t in r.get("tests") or [])
        ds = r.get("describes") or {}
        what = tests or (f"node {ds.get('node')} from {ds.get('month')}, {ds.get('explanation')}: {ds.get('finding', '')}" if ds else "")
        extra = "".join(f", {k} {r[k]}" for k in ("replaces", "delivers") if r.get(k))
        return f"Accept {rid} ({r.get('method', '?')}{extra}): {what}"
    if "add_initiative" in c:
        x = c["add_initiative"]
        kind = {"research": "Plan research", "data": "Data initiative", "business": "Business initiative"}[x["kind"]]
        what = "; ".join(f"{k} {', '.join(str(v) for v in x[k])}" for k in ("answers", "measures", "fixes", "moves") if x.get(k))
        return f"{kind} {x['initiative']}: {x['name']}, owned by {x['owner']}" + (f", due {x['due']}" if x.get("due") else "") + (
            f" ({what})" if what else "")
    if "change_node" in c:
        x = c["change_node"]
        return f"Change node {x['node']}: " + ", ".join(f"{k} {v}" for k, v in x.items() if k != "node")
    if "answer_question" in c:
        x = c["answer_question"]
        return f"Answer {x['question']} ({x['state']}, citing {', '.join(x.get('cites') or [])}): {x['text']}"
    return yaml.safe_dump(c, default_flow_style=True, width=200).strip()


def state_of(log: T.Log, company: str, root: pathlib.Path, date: str | None = None) -> T.State:
    """The tree as decided, with the check a metric change's decider needs. It queries MetricFlow only when used."""
    state = T.State(log, date)
    state.reconciles = reconcile_check(company, root, log)
    return state


def ingest(root: pathlib.Path, company: str, phase: str, commit: bool = False, trailers: list[str] | None = None) -> None:
    log, src = T.Log(root), root / phase
    pfile = src / "proposals.yaml"
    proposals = (yaml.safe_load(pfile.read_text()) or []) if pfile.exists() else []
    qfile = src / "questions.yaml"
    questions = (yaml.safe_load(qfile.read_text()) or []) if qfile.exists() else []
    if questions and any(q["id"] in {x["id"] for x in log.questions} for q in questions):
        sys.exit(f"{phase}'s questions are already in the log.")
    known = {p["id"] for p in log.proposals}
    if proposals and all(p["id"] in known for p in proposals):
        sys.exit(f"{phase} is already in the log.")
    clash = [p["id"] for p in proposals if p["id"] in known]
    if clash:
        sys.exit(f"{phase} reuses ids the log already holds: {clash}. Rerun that phase on the current log.")
    rdir = src / "research"
    records = sorted(rdir.iterdir()) if rdir.exists() else []
    taken = [d.name for d in records if (log.dir / "research" / d.name).exists()]
    if taken:
        sys.exit(f"The log already holds research {taken}.")
    for d in records:
        shutil.copytree(d, log.dir / "research" / d.name)
    log.questions += questions
    run = yaml.safe_load((src / "run.yaml").read_text())
    if not any(r["run"] == run["run"] for r in log.runs):
        log.runs.append({k: run[k] for k in ("run", "landed", "date", "through")})
    for p in proposals:
        q = {"id": p["id"], "origin": p["origin"], "source": phase}
        q.update({k: v for k, v in p.items() if k not in q})
        log.proposals.append(q)
    log.save()
    if commit:
        ids = ", ".join(p["id"] for p in proposals)
        if proposals:
            message = f"Add {phase}'s proposals to the log, pending\n\n" + "\n".join(f"- {p['id']}: {p['title']}" for p in proposals) + "\n"
        else:
            ids = ", ".join(q["id"] for q in questions)
            message = (f"Run {run['run']}'s data land: {len(questions)} question(s) asked by the data\n\n"
                       + "\n".join(f"- {q['id']}: {q['text']}" for q in questions) + "\n")
        message += "\n" + "\n".join(trailers) + "\n" if trailers else ""
        subprocess.run(["git", "add", str(log.dir)], cwd=ROOT, check=True)
        subprocess.run(["git", "commit", "-q", "-F", "-"], input=message, text=True, cwd=ROOT, check=True)
        print(f"Committed {ids}" + (" as pending." if proposals else "."))
    print(f"Added {len(proposals)} pending proposal(s) from {phase}" + (f", research {[d.name for d in records]}" if records else "")
          + (f", questions {[q['id'] for q in questions]}" if questions else "") + f", and run {run['run']} as landed {run['landed']}.")
    show(T.Log(root), company)


def show(log: T.Log, company: str) -> None:
    """Each pending proposal, judged on the tree as if the pending ones before it were approved."""
    state = state_of(log, company, log.root)
    pending = [p for p in log.proposals if p.get("status") == "pending"]
    if not pending:
        print("No proposals are pending.")
    for p in pending:
        problems = T.check_applies(state, p["changes"])
        try:
            who = T.proposal_decider(state, p["changes"])[0]
            head = f"{T.lane(who)}, decided by {who}"
        except (ValueError, KeyError) as e:
            head = f"can't be decided on the tree as it stands ({e})"
        if not problems:
            state.apply(p["changes"])
        print(f"\n{p['id']} [{head}] {p['title']}\n  {p['summary']}")
        for c in p["changes"]:
            print(f"  - {describe(c, log)}")
        if problems:
            print("  Can't apply yet: " + "; ".join(problems))


def decide(root: pathlib.Path, company: str, ids: list[str], status: str, on: str | None, by: str | None, note: str | None,
           commit: bool, trailers: list[str]) -> None:
    log = T.Log(root)
    pending = [p["id"] for p in log.proposals if p.get("status") == "pending"]
    if ids == ["all"]:
        ids = pending
    bad = [i for i in ids if i not in pending]
    if bad:
        sys.exit(f"Not pending: {bad}. Pending: {pending or 'none'}.")
    last = max([str(p["decided"]) for p in log.proposals if p.get("decided")], default="")
    done = []
    for pid in sorted(ids, key=lambda i: pending.index(i)):
        p, state = log.proposal(pid), state_of(log, company, root)
        if status == "approved":
            problems = T.check_applies(state, p["changes"])
            if problems:
                sys.exit(f"{pid} can't be approved: " + "; ".join(problems) + ". Nothing was decided.")
        try:
            who = T.proposal_decider(state, p["changes"])[0]
        except ValueError as e:
            if status == "approved":
                sys.exit(f"{pid} {e}. Nothing was decided.")
            who = p.get("decider")
        except KeyError:
            who = p.get("decider")  # a rejected proposal may name nodes that never joined the tree
        day = on or max(str(datetime.date.fromisoformat(str(p["proposed"])) + datetime.timedelta(days=1)), last)
        if day < last or day < str(p["proposed"]):
            sys.exit(f"{pid}: {day} is before it was proposed ({p['proposed']}) or before the last decision ({last}).")
        last = day
        changes = p.pop("changes")
        p.update({"status": status, "decided": day, "decider": who, "decided_by": by or who})
        if note:
            p["note"] = note
        p["changes"] = changes
        done.append(p)
    deciders = sorted({p["decider"] for p in done})
    if commit and len(deciders) > 1:
        sys.exit(f"One commit records one decider, and these need {deciders}. Decide them in separate calls.")
    log.save()
    canonical = root.resolve() == (ROOT / "trees" / company).resolve()
    mf = metric_file(company)
    if canonical and mf.parent.parent.exists():
        mf.parent.mkdir(exist_ok=True)
        mf.write_text(metric_text(log))
    verb = "Approved" if status == "approved" else "Rejected"
    for p in done:
        print(f"{verb} {p['id']} on {p['decided']} ({T.lane(p['decider'])}, {p['decided_by']}): {p['title']}")
    if commit:
        idlist = ", ".join(p["id"] for p in done)
        what = done[0]["title"] if len(done) == 1 else f"{len(done)} proposals for {done[0]['decider']}"
        msg = f"{'Approve' if status == 'approved' else 'Reject'} {idlist}: {what}"
        body = "\n".join(f"- {p['id']}: {p['title']}" for p in done)
        lines = [f"Decided-by: {done[0]['decided_by']}", f"Decided-on: {done[0]['decided']} (company date)"] + trailers
        message = f"{msg}\n\n{body}\n\n" + "\n".join(lines) + "\n"
        subprocess.run(["git", "add", str(log.dir)], cwd=ROOT, check=True)
        subprocess.run(["git", "commit", "-q", "-F", "-"], input=message, text=True, cwd=ROOT, check=True)
        print("Committed.")


def check(root: pathlib.Path, company: str) -> None:
    mf = metric_file(company)
    want = metric_text(T.Log(root))
    if not mf.exists() or mf.read_text() != want:
        sys.exit(f"{mf.relative_to(ROOT)} differs from the approved log. Run: uv run agent/approve.py {company} sync")
    print(f"{mf.relative_to(ROOT)} matches the approved log.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("company", choices=["trap", "control"])
    ap.add_argument("--root", type=pathlib.Path, help="the tree's folder (default trees/<company>)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    sub.add_parser("check")
    sub.add_parser("sync")
    i = sub.add_parser("ingest")
    i.add_argument("phase", help="a run phase's folder under the root, such as run1/draft")
    i.add_argument("--commit", action="store_true", help="commit the ingested proposals")
    i.add_argument("--trailer", action="append", default=[], help="an extra commit trailer line")
    for name in ("approve", "reject"):
        d = sub.add_parser(name)
        d.add_argument("ids", nargs="+", help="proposal ids, or all")
        d.add_argument("--on", help="the company date of the decision, YYYY-MM-DD")
        d.add_argument("--by", help="who decided (default: the decider code computes)")
        d.add_argument("--note")
        d.add_argument("--commit", action="store_true", help="commit the decision")
        d.add_argument("--trailer", action="append", default=[], help="an extra commit trailer line")
    a = ap.parse_args()
    root = (a.root or ROOT / "trees" / a.company).resolve()
    if a.cmd == "list":
        show(T.Log(root), a.company)
    elif a.cmd == "ingest":
        ingest(root, a.company, a.phase, a.commit, a.trailer)
    elif a.cmd == "check":
        check(root, a.company)
    elif a.cmd == "sync":
        metric_file(a.company).write_text(metric_text(T.Log(root)))
        print("Wrote", metric_file(a.company).relative_to(ROOT))
    else:
        decide(root, a.company, a.ids, "approved" if a.cmd == "approve" else "rejected", a.on, a.by, a.note, a.commit, a.trailer)


if __name__ == "__main__":
    main()
