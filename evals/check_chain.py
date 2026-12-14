"""Check the constraint chain computed from the agent's tree against the answer key: eval 5 of the planted trap.

    uv run evals/check_chain.py trap
    uv run evals/check_chain.py both

After each run, the chain on the agent's approved tree, at that run's data cut, must run from ARR through churned ARR
to renewal rate.
"""

import argparse
import pathlib
import sys

import match as M
from check_draft import CHAIN_QUANTITY
from match import ROOT, T

sys.path.insert(0, str(ROOT / "agent"))
from session import RUNS, Session  # noqa: E402


def check(company: str, root: pathlib.Path) -> dict:
    key, log = M.truth(company), T.Log(root)
    rows = []
    for run in sorted(RUNS):
        if not any(r["run"] == run for r in log.runs):
            continue
        state = M.state_after(log, run)
        nq = M.node_quantities(state, log, key)
        ch = Session(company, run, root / f"run{run}" / "eval", root).node_values(state).chain()
        got = [nq.get(n, f"node {n}") for n in (ch or {}).get("nodes", [])]
        want = [CHAIN_QUANTITY[x] for x in key["constraint_chain"][f"run {run}"]["chain"]]
        rows.append({"run": run, "got": got, "want": want, "pass": got == want})
    return {"company": company, "pass": bool(rows) and all(r["pass"] for r in rows), "rows": rows}


def show(rep: dict) -> None:
    print(f"\n{rep['company']}")
    for r in rep["rows"]:
        print(f"  {'PASS' if r['pass'] else 'FAIL'} 5. after run {r['run']}: {' → '.join(r['got']) or 'no chain'}; want {' → '.join(r['want'])}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("company", choices=["trap", "control", "both"])
    ap.add_argument("--root", type=pathlib.Path, help="the tree folder (default trees/<company>)")
    args = ap.parse_args()
    ok = True
    for c in ["trap", "control"] if args.company == "both" else [args.company]:
        rep = check(c, (args.root or ROOT / "trees" / c).resolve())
        show(rep)
        ok &= rep["pass"]
    print("\nThe chain check passes" if ok else "\nThe chain check fails")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
