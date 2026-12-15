"""Check that agent/tree.py computes what the views show, at every step of the as-of picker.

    uv run server/check_parity.py            both companies
    uv run server/check_parity.py trap

web/parity.mjs prints, from the views' model (web/src/model/model.js), the constraint chain and what its first link
costs, each target's pace, each node's unusual moves, and the agent's queue at every step. This replays the log to
the same dates with tree.py, reads the same metric files with Values.from_export, and compares. The MCP server
answers from tree.py, so a difference here means the server and the views would tell an executive different things.
"""

import argparse
import json
import math
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "agent"))
import tree as T  # noqa: E402

CLOSE = 1e-9


def steps(log: T.Log) -> list[dict]:
    """The as-of picker's steps, as the views' STEPS has them: each date with an approved proposal, plus a step when
    each run after the first lands, before that day's decisions."""
    def run_at(date):
        return next((r for r in reversed(log.runs) if str(r["landed"]) <= date), None)

    dates = list(dict.fromkeys(str(p["decided"]) for p in log.proposals if p.get("status") == "approved"))
    out = [{"date": d, "kind": "decisions", "run": run_at(d)} for d in dates]
    out += [{"date": str(r["landed"]), "kind": "data", "run": r} for r in log.runs if r["run"] >= 2]
    return sorted(out, key=lambda s: (s["date"], 0 if s["kind"] == "data" else 1))


def pending_moves(log: T.Log, step: dict) -> set:
    """(node, month) for each move that research pending at the step describes, as the views' stateAt counts pending."""
    date, out = step["date"], set()
    for p in log.proposals:
        done = p.get("status") == "approved" and str(p["decided"]) <= date
        if done or p.get("status") == "rejected" or str(p["proposed"]) > date:
            continue
        if step["kind"] == "data" and str(p["proposed"]) >= date:
            continue
        for c in p["changes"]:
            r = log.research.get((c.get("accept_research") or {}).get("research"), {})
            if r.get("describes"):
                out.add((r["describes"]["node"], str(r["describes"]["month"])))
    return out


def ours(log: T.Log, metrics: dict, step: dict) -> dict:
    state = T.State(log, step["date"])
    if not step["run"]:
        return {"through": None, "chain": None, "pace": {}, "moves": {}, "queue": []}
    v = T.Values.from_export(state, metrics, step["run"]["through"])
    ch = v.chain()
    pace = {}
    for n in state.targets:
        p = v.pace(n)
        if p:
            pace[n] = {"status": p["status"], "gap": p["gap"], "pace": p["pace"], "latest": p["latest"], "month": p["month"]}
    moves = {n: [m["month"] for m in v.moves(n)["list"]] for n in state.nodes if (v.moves(n) or {}).get("list")}
    return {"through": str(step["run"]["through"]),
            "chain": {"nodes": ch["nodes"], "cost": ch["costs"][0][ch["nodes"][1]]} if ch else None,
            "pace": pace, "moves": moves, "queue": [q["id"] for q in T.queue(v, pending_moves(log, step))]}


def same(a, b) -> bool:
    if isinstance(a, float) or isinstance(b, float):
        return isinstance(a, (int, float)) and isinstance(b, (int, float)) and math.isclose(a, b, rel_tol=0, abs_tol=CLOSE)
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def views(company: str) -> list[dict]:
    out = subprocess.run(["node", str(ROOT / "web" / "parity.mjs")], env={**os.environ, "COMPANY": company},
                         capture_output=True, text=True, check=True)
    steps_ = json.loads(out.stdout)
    for s in steps_:  # JSON keys are strings; tree.py's node numbers are ints
        s["pace"] = {int(k): v for k, v in s["pace"].items()}
        s["moves"] = {int(k): v for k, v in s["moves"].items()}
    return steps_


def check(company: str) -> bool:
    root = ROOT / "trees" / company
    log, metrics = T.Log(root), T.load_export(root)
    js, py = views(company), [(s, ours(log, metrics, s)) for s in steps(log)]
    ok = len(js) == len(py)
    print(f"\n{company}: {len(js)} steps in the views, {len(py)} from tree.py")
    for j, (s, p) in zip(js, py):
        if (j["date"], j["kind"]) != (s["date"], s["kind"]):
            print(f"  FAIL step order: views {j['date']} {j['kind']}, tree.py {s['date']} {s['kind']}")
            ok = False
            continue
        bad = [k for k in ("through", "chain", "pace", "moves", "queue") if not same(j[k], p[k])]
        chain = " → ".join(map(str, (p["chain"] or {}).get("nodes", []))) or "no chain"
        print(f"  {'FAIL' if bad else 'PASS'} {s['date']} {s['kind']:9} through {p['through']}: chain {chain}, "
              f"{len(p['pace'])} paces, {sum(map(len, p['moves'].values()))} moves, {len(p['queue'])} in the queue")
        for k in bad:
            print(f"      {k}: views {json.dumps(j[k], default=str)}\n      {' ' * len(k)}  tree.py {json.dumps(p[k], default=str)}")
        ok = ok and not bad
    return ok


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("company", nargs="?", choices=["trap", "control", "both"], default="both")
    a = ap.parse_args()
    results = [check(c) for c in (["trap", "control"] if a.company == "both" else [a.company])]
    print("\nPASS" if all(results) else "\nFAIL")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
