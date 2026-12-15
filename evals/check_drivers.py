"""Check each driver's level on the approved tree against the answer key.

    uv run evals/check_drivers.py trap 1
    uv run evals/check_drivers.py both 1                 both companies, plus opposite verdicts on bug reports
    uv run evals/check_drivers.py trap 1 --root <a tree folder elsewhere>

For every driver the answer key knows and the agent drew, the level on the approved log after run N must match:
a for or against verdict at the answer key's rung or higher, or untested when nothing can test it. A stronger
design than the answer key planned for can raise a true driver's rung, but never flips its direction. Where
the answer key says the best design can't settle a true driver yet, the level must stay untested: a for or against
verdict there rests on an analysis that missed something. When
the answer key names a common cause, accepted research against the driver must name it, as a node or as something
the analysis held fixed. The trap passes only if bug reports → satisfaction sits at against with usage as its common
cause, and with both, only if the control company reaches the opposite verdict.

Nodes are matched to the answer key by the measures their metrics use, since the agent numbers the nodes.
"""

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "agent"))
import tree as T  # noqa: E402
from session import RUNS, approved_metrics, metric_measures  # noqa: E402

TRAP = ("bug_reports_per_account", "product_satisfaction")
RUNG = {"observed": 1, "adjusted": 2, "quasi-experiment": 3, "experiment": 4}
# Plain names an analysis can hold fixed that stand for a quantity: an account attribute that carries it, or each
# account's own average, which holds everything about the account that doesn't change.
STANDS_FOR = {"account_size": {"segment", "account"}}
KEYWORDS = [("weekly_active_usage", ("usage", "active")), ("account_size", ("seat", "size"))]
# Quantities that measure the same thing when an analysis holds them fixed per account: an account's ARR is its size.
SAME_AS = {"account_size": {"arr"}}


def check(company: str, run: int, root: pathlib.Path) -> tuple[bool, dict]:
    truth = json.loads((ROOT / "truth" / f"{company}.json").read_text())
    log = T.Log(root)
    through = RUNS[run]["through"]
    decided = [p for p in log.proposals if p.get("status") == "approved" and p.get("origin") in {f"run {r}" for r in RUNS if r <= run}]
    state = T.State(log, max(str(p["decided"]) for p in decided) if decided else None)
    metrics = approved_metrics(log)
    by_measures = {frozenset(q["measures"]): name for name, q in truth["quantities"].items() if q["measures"]}

    def quantity_of_metric(name: str, defs: dict) -> str | None:
        return by_measures.get(frozenset(metric_measures(name, defs))) if name in defs else None

    node_q = {n: quantity_of_metric(x["metric"], metrics) for n, x in state.nodes.items() if x.get("metric")}
    node_q.update({n: "qualified_pipeline" for n, x in state.nodes.items() if not x.get("metric")
                   and "pipeline" in (x["name"] + x["definition"]).lower()})
    q_node = {}
    for n, q in node_q.items():
        q_node.setdefault(q, n)

    def named_cause(rid: str, cc) -> str | None:
        """The quantity a research record's common cause stands for."""
        if isinstance(cc, int):
            return node_q.get(cc)
        path = root / "tree" / "research" / rid / "analyses.json"
        for a in json.loads(path.read_text()) if path.exists() else []:
            defs = a.get("definitions") or {}
            for c in (a.get("spec") or {}).get("controls") or []:
                if cc in (c, (defs.get(c) or {}).get("label")):
                    return quantity_of_metric(c, defs)
        plain = str(cc).replace("_", " ").lower()
        for q, names in STANDS_FOR.items():
            if plain in names:
                return q
        # A record saved before analyses kept their definitions names a metric only by its label.
        for q, words in KEYWORDS:
            if any(w in plain for w in words):
                return q
        return None

    research_on: dict[str, list] = {}
    for rid in state.current():
        for t in log.research[rid].get("tests") or []:
            research_on.setdefault(t["driver"], []).append((rid, t))

    rows, ok = [], True
    for d in truth["drivers"]:
        a, b = q_node.get(d["cause"]), q_node.get(d["effect"])
        key = f"{a}→{b}" if a and b else None
        row = {"driver": f"{d['cause']} → {d['effect']}", "tree": key, "want": d["verdict"]}
        rung = d["strongest_rung"].get(f"run {run}") if isinstance(d["strongest_rung"], dict) else d["strongest_rung"]
        required = (d["cause"], d["effect"]) == TRAP
        if key not in state.drivers:
            row.update({"result": "not drawn", "pass": not required})
            ok &= row["pass"]
            rows.append(row)
            continue
        lv = state.level(key)
        row["level"] = lv["key"]
        if d["verdict"] == "untested":
            good = lv["key"] == "untested"
        elif d["verdict"] == "for" and rung is None:  # the best design can't settle it yet, so any verdict missed something
            good = lv["key"] == "untested"
            row["want"] = "untested (the data can't settle it yet)"
        elif d["verdict"] == "for":
            good = lv["dir"] == "for" and lv["rung"] >= RUNG[rung]
            row["want"] = f"for at {rung} or higher"
        else:
            good = lv["key"] == "against" and lv["rung"] >= RUNG[rung]
            row["want"] = f"against at {rung} or higher"
        if good and d.get("common_cause"):
            named = [(rid, t.get("common_cause")) for rid, t in research_on.get(key, []) if t["direction"] == "against"]
            want = {d["common_cause"], *SAME_AS.get(d["common_cause"], ())}
            hits = [rid for rid, cc in named if cc is not None and named_cause(rid, cc) in want]
            row["common cause"] = f"{d['common_cause']}: " + (f"named in {hits}" if hits else f"not named ({named})")
            good = bool(hits)
        row["research"] = [f"{rid} {t['direction']} ({log.research[rid]['method']})" for rid, t in research_on.get(key, [])]
        if isinstance(d.get("readable"), dict) and d["readable"].get(f"run {run}"):
            # A driver whose answer depends on whether its interval clears zero: the agent's interval beside the key's.
            rd = d["readable"][f"run {run}"]
            ivs = []
            for rid, _ in research_on.get(key, []):
                path = root / "tree" / "research" / rid / "analyses.json"
                an = json.loads(path.read_text())[:1] if path.exists() else []
                if an and "low" in (an[0].get("result") or {}):
                    ivs.append(f"{rid} {an[0]['result']['low']:+.3f} to {an[0]['result']['high']:+.3f}")
            row["interval"] = f"{', '.join(ivs) or 'no research'}; the answer key's design reads {rd['low']:+.2f} to {rd['high']:+.2f}"
        row["pass"] = good
        ok &= good
        rows.append(row)
    known = {r["tree"] for r in rows if r.get("tree")}
    extra = [{"driver": k, "level": state.level(k)["key"], "result": "not in the answer key"} for k in state.drivers if k not in known]
    return ok, {"company": company, "run": run, "through": through, "rows": rows, "unscored": extra,
                "trap_level": next((r for r in rows if r["driver"] == " → ".join(TRAP)), None)}


def show(rep: dict) -> None:
    print(f"\n{rep['company']} after run {rep['run']} (data through {rep['through']})")
    for r in rep["rows"]:
        mark = "PASS" if r["pass"] else "FAIL"
        line = f"  {mark} {r['driver']} [{r.get('tree') or '-'}]: " + (r["result"] if "result" in r else f"{r['level']}; want {r['want']}")
        print(line)
        if r.get("common cause"):
            print(f"       common cause {r['common cause']}")
        if r.get("research"):
            print(f"       research: {', '.join(r['research'])}")
        if r.get("interval"):
            print(f"       interval: {r['interval']}")
    for r in rep["unscored"]:
        print(f"  ---- {r['driver']}: {r['level']} ({r['result']})")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("company", choices=["trap", "control", "both"])
    ap.add_argument("run", type=int, choices=sorted(RUNS))
    ap.add_argument("--root", type=pathlib.Path, help="the tree folder (default trees/<company>); with both, use --trap and --control")
    ap.add_argument("--trap", type=pathlib.Path, help="with both: the trap company's tree folder")
    ap.add_argument("--control", type=pathlib.Path, help="with both: the control company's tree folder")
    args = ap.parse_args()
    companies = ["trap", "control"] if args.company == "both" else [args.company]
    results, reports = [], {}
    for c in companies:
        root = (args.root if args.company != "both" else getattr(args, c)) or ROOT / "trees" / c
        good, rep = check(c, args.run, root.resolve())
        show(rep)
        results.append(good)
        reports[c] = rep
    if args.company == "both":
        t, k = (reports[c]["trap_level"] for c in companies)
        opposite = bool(t and k and t.get("level") == "against" and k.get("level") not in (None, "against", "untested")
                        and t["pass"] and k["pass"])
        print(f"\nOpposite verdicts on bug reports → satisfaction: {'PASS' if opposite else 'FAIL'} "
              f"(trap {t and t.get('level')}, control {k and k.get('level')})")
        results.append(opposite)
    print("\nAll driver checks pass" if all(results) else "\nSome driver checks fail")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
