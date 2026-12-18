"""Run 2 of the loop, repeated from the canonical run 1 trees, with evals 1 to 5 and a pass rate per check.

    uv run evals/repeat.py both --repeats 3 --auth subscription
    uv run evals/repeat.py trap --repeats 1 --out .build/evals/smoke --only "move 2" "move 10" 10→8

Each repeat copies trees/<company> with run 1 decided into <out>/<company>/r<k>, then lands run 2's data, ingests the
landing, runs the test phase, ingests its proposals, approves every one (so the score measures the agent alone), and
scores the tree. Once run 2 is in the canonical log, the copy comes from git, at the commit before run 2's data
landed. The companies run side by side; repeats run one after another. Each repeat keeps its folder, so a person can
pick one as the demo run. The ids match the canonical log's, since every repeat starts from it.
"""

import argparse
import concurrent.futures
import datetime
import io
import json
import pathlib
import shutil
import subprocess
import sys
import tarfile
import tempfile

import check_chain
import check_drivers
import check_moves
from match import ROOT

CHECKS = ["1 moves marked", "2 moves explained", "3 data initiative", "4 driver levels", "5 constraint chain"]


def step(args: list[str], log: pathlib.Path) -> None:
    with log.open("a") as f:
        f.write(f"\n$ {' '.join(args)}\n")
        f.flush()
        res = subprocess.run([sys.executable, *args], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, text=True)
    if res.returncode:
        raise RuntimeError(f"{' '.join(args)} failed; see {log}")


def copy_run1(company: str, dest: pathlib.Path) -> None:
    """Copy trees/<company> as it stood with run 1 decided. Before run 2 lands, that's the working tree, less any later
    run's folder. After, it's the tree at the parent of the commit that added trees/<company>/run2."""
    src = ROOT / "trees" / company
    if not (src / "run2").exists():
        shutil.copytree(src, dest, ignore=lambda d, names: [n for n in names if pathlib.Path(d) == src
                                                           and n.startswith("run") and n != "run1"])
        return
    git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, check=True).stdout
    landed = git("log", "--diff-filter=A", "--format=%H", "--", f"trees/{company}/run2").decode().split()[-1]
    with tempfile.TemporaryDirectory() as tmp:
        tarfile.open(fileobj=io.BytesIO(git("archive", f"{landed}^", f"trees/{company}"))).extractall(tmp, filter="data")
        shutil.copytree(pathlib.Path(tmp) / "trees" / company, dest)


def one(company: str, k: int, out: pathlib.Path, auth: str, only: list[str] | None) -> dict:
    dest = out / company / f"r{k}"
    copy_run1(company, dest)
    log = dest / "repeat.log"
    root = ["--root", str(dest)]
    step(["agent/agent.py", company, "2", "land", *root], log)
    step(["agent/approve.py", company, *root, "ingest", "run2/land"], log)
    step(["agent/agent.py", company, "2", "test", *root, "--auth", auth, *(["--only", *only] if only else [])], log)
    step(["agent/approve.py", company, *root, "ingest", "run2/test"], log)
    step(["agent/approve.py", company, *root, "approve", "all"], log)
    meta = json.loads((dest / "run2" / "test" / "meta.json").read_text())
    moves = check_moves.check(company, dest)
    drivers_ok, drivers = check_drivers.check(company, 2, dest)
    chain = check_chain.check(company, dest)
    rep = {"company": company, "repeat": k, "root": str(dest), "cost_usd_estimate": meta["cost_usd_estimate"],
           "items": [{x: i.get(x) for x in ("item", "result", "turns", "cost_usd_estimate")} for i in meta["items"]],
           "checks": {CHECKS[0]: moves[1]["pass"], CHECKS[1]: moves[2]["pass"], CHECKS[2]: moves[3]["pass"],
                      CHECKS[3]: drivers_ok, CHECKS[4]: chain["pass"]},
           "moves": moves, "drivers": drivers, "chain": chain}
    (dest / "eval.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False, default=str) + "\n")
    return rep


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("company", choices=["trap", "control", "both"])
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--auth", choices=["api", "subscription"], default="api")
    ap.add_argument("--out", type=pathlib.Path, help="default .build/evals/<timestamp>")
    ap.add_argument("--only", nargs="+", help="test phase: only these items, for a smoke test")
    args = ap.parse_args()
    out = (args.out or ROOT / ".build" / "evals" / datetime.datetime.now().strftime("%Y%m%d-%H%M")).resolve()
    if out.exists():
        sys.exit(f"{out} exists. Pick another --out.")
    companies = ["trap", "control"] if args.company == "both" else [args.company]
    reps: list[dict] = []
    for k in range(1, args.repeats + 1):
        with concurrent.futures.ThreadPoolExecutor(len(companies)) as pool:
            futs = {c: pool.submit(one, c, k, out, args.auth, args.only) for c in companies}
            done = {}
            for c, f in futs.items():
                try:
                    done[c] = f.result()
                except Exception as e:  # a failed step: record it and keep going
                    done[c] = {"company": c, "repeat": k, "error": str(e), "checks": {x: False for x in CHECKS}}
        if len(companies) == 2 and all("drivers" in done[c] for c in companies):
            t, n = (done[c]["drivers"]["trap_level"] for c in companies)
            opposite = bool(t and n and t.get("level") == "against" and n.get("level") not in (None, "against", "untested")
                            and t["pass"] and n["pass"])
            for c in companies:
                done[c]["checks"][CHECKS[3]] = done[c]["checks"][CHECKS[3]] and opposite
                done[c]["opposite_verdicts"] = opposite
        for c in companies:
            r = done[c]
            reps.append(r)
            line = ", ".join(f"{x.split()[0]} {'pass' if v else 'FAIL'}" for x, v in r["checks"].items())
            iv = next((row.get("interval") for row in (r.get("drivers") or {}).get("rows", []) if row.get("interval")), None)
            print(f"{c} r{k}: {line}; ${r.get('cost_usd_estimate', 0) or 0:.2f}" + (f"; error: {r['error']}" if r.get("error") else "")
                  + (f"\n    satisfaction → renewal interval: {iv}" if iv else ""), flush=True)
    summary = {}
    print("\nPass rate per check")
    for c in companies:
        mine = [r for r in reps if r["company"] == c]
        summary[c] = {x: f"{sum(r['checks'][x] for r in mine)}/{len(mine)}" for x in CHECKS}
        summary[c]["cost_usd_estimate"] = round(sum(r.get("cost_usd_estimate") or 0 for r in mine), 2)
        print(f"  {c}: " + "; ".join(f"{x} {summary[c][x]}" for x in CHECKS) + f" (${summary[c]['cost_usd_estimate']:.2f})")
    (out / "report.json").write_text(json.dumps({"summary": summary, "repeats": [{k: v for k, v in r.items() if k in
                                                 ("company", "repeat", "root", "checks", "cost_usd_estimate", "items", "error",
                                                  "opposite_verdicts")} for r in reps]}, indent=1, ensure_ascii=False) + "\n")
    print(f"\nReport: {out / 'report.json'}")


if __name__ == "__main__":
    main()
