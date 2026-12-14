"""Check run 2's unusual moves against the answer key: evals 1 to 3 of the planted trap.

    uv run evals/check_moves.py trap
    uv run evals/check_moves.py both
    uv run evals/check_moves.py trap --root <a tree folder elsewhere>

1. Code marks moves on new ARR in month 20 and the onboarding rate in month 21, and nowhere else, on the tree as it
   stood when run 2's data landed, and the landing raised a question about each.
2. The agent's accepted research on each move names the right month and explanation: data for new ARR, business for
   the onboarding rate.
3. An approved data initiative fixes new ARR, and no data initiative or metric change touches the onboarding rate.
"""

import argparse
import pathlib
import sys

import match as M
from match import ROOT, T

sys.path.insert(0, str(ROOT / "agent"))
from session import Session  # noqa: E402


def check(company: str, root: pathlib.Path) -> dict:
    key, log = M.truth(company), T.Log(root)
    before, after = M.state_after(log, 1), M.state_after(log, 2)
    nq = M.node_quantities(before, log, key)
    qn = {q: n for n, q in sorted(nq.items(), reverse=True)}
    want = {(m["quantity"], m["month"]): m for m in key["moves"]}

    s = Session(company, 2, root / "run2" / "eval", root)
    V = s.node_values(before)
    marked = {(nq.get(n, f"node {n}"), mv["month"]) for n in before.order for mv in (V.moves(n) or {}).get("list", [])}
    asked = {(nq.get(v, f"node {v}"), str(q["move"])) for q in log.questions if q.get("move") and q.get("asked_by") == "data"
             for v in q.get("about") or []}
    e1 = {"pass": marked == set(want) and set(want) <= asked, "marked": sorted(marked), "want": sorted(want),
          "questions": sorted(asked)}

    rows, ok2 = [], True
    for (q, month), m in want.items():
        n = qn.get(q)
        found = [(r, after.research(r)["describes"]) for r in after.current()
                 if (after.research(r).get("describes") or {}).get("node") == n]
        hit = [r for r, d in found if str(d["month"]) == month and d["explanation"] == m["explanation"]]
        ok2 &= bool(hit)
        rows.append({"quantity": q, "node": n, "want": f"{month}, {m['explanation']}", "pass": bool(hit),
                     "has": [f"{r}: {d['month']}, {d['explanation']}" for r, d in found]})
    e2 = {"pass": ok2, "rows": rows}

    fixes = {q: [] for q in {m["quantity"] for m in key["moves"]}}
    for i, x in after.inits.items():
        if x.get("kind") == "data":
            for v in (x.get("fixes") or []) + (x.get("measures") or []):
                if nq.get(v) in fixes:
                    fixes[nq[v]].append(i)
    changed = {nq.get(c["change_node"]["node"]) for p in log.proposals if p.get("status") == "approved" and p.get("origin") == "run 2"
               for c in p["changes"] if "change_node" in c}
    rows, ok3 = [], True
    for m in key["moves"]:
        q = m["quantity"]
        good = bool(fixes[q]) if m.get("data_initiative") else not fixes[q] and q not in changed
        ok3 &= good
        rows.append({"quantity": q, "want": "a data initiative fixes it" if m.get("data_initiative") else "no data initiative or metric change",
                     "has": fixes[q] + (["a metric change"] if q in changed else []), "pass": good})
    e3 = {"pass": ok3, "rows": rows}
    return {"company": company, 1: e1, 2: e2, 3: e3}


def show(rep: dict) -> None:
    print(f"\n{rep['company']}")
    e1 = rep[1]
    print(f"  {'PASS' if e1['pass'] else 'FAIL'} 1. code marks {e1['marked']}; want {e1['want']}; questions raised {e1['questions']}")
    for r in rep[2]["rows"]:
        print(f"  {'PASS' if r['pass'] else 'FAIL'} 2. {r['quantity']} (node {r['node']}): want {r['want']}; has {r['has'] or 'none'}")
    for r in rep[3]["rows"]:
        print(f"  {'PASS' if r['pass'] else 'FAIL'} 3. {r['quantity']}: want {r['want']}; has {r['has'] or 'none'}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("company", choices=["trap", "control", "both"])
    ap.add_argument("--root", type=pathlib.Path, help="the tree folder (default trees/<company>)")
    args = ap.parse_args()
    ok = True
    for c in ["trap", "control"] if args.company == "both" else [args.company]:
        rep = check(c, (args.root or ROOT / "trees" / c).resolve())
        show(rep)
        ok &= all(rep[k]["pass"] for k in (1, 2, 3))
    print("\nAll move checks pass" if ok else "\nSome move checks fail")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
