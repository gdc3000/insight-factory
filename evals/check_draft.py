"""Check a run's draft tree (loop steps 1 to 3) against the answer key, approving every proposal.

    uv run evals/check_draft.py trap 1
    uv run evals/check_draft.py trap 1 --dir <a run folder elsewhere>

1. Every node's metric parses and queries through MetricFlow on the run's warehouse.
2. ARR's and churned ARR's formulas reconcile every month from January 2024 through the run's last month.
3. Qualified pipeline stays not measured and names the data it needs.
4. The constraint chain, computed from the agent's tree by the views' arithmetic, runs from ARR through
   churned ARR to renewal rate.

Nodes are matched to the answer key by the measures their metrics use, since the agent numbers the nodes.
"""

import argparse
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "agent"))
import formula as F  # noqa: E402
from session import FIRST_QUERY, METRIC_LAYER, RUNS, SCALE, TOLERANCE, metric_measures, month_end  # noqa: E402

CHAIN_QUANTITY = {"arr": "arr", "churned_arr_ttm": "churned_arr", "gross_renewal_rate_ttm": "renewal_rate"}


def mi(ym: str) -> int:
    y, m = map(int, ym.split("-"))
    return y * 12 + m - 1


def load(run_dir: pathlib.Path) -> tuple[dict, dict, dict, dict]:
    proposals = yaml.safe_load((run_dir / "proposals.yaml").read_text()) or []
    metrics = {m["name"]: m for m in (yaml.safe_load((run_dir / "metrics.yml").read_text()) or {}).get("metrics", [])}
    nodes, targets, drivers = {}, {}, {}
    for p in proposals:
        for c in p["changes"]:
            if "add_node" in c:
                nodes[c["add_node"]["node"]] = c["add_node"]
            elif "set_target" in c:
                targets[c["set_target"]["node"]] = c["set_target"]
            elif "add_driver" in c:
                drivers[c["add_driver"]["driver"]] = c["add_driver"]
    return nodes, targets, drivers, metrics


def query(company: str, run: int, metrics: dict, names: list[str]) -> dict:
    """Values for each named metric at its grain, in display units, from a fresh copy of the metric layer."""
    scratch = pathlib.Path(tempfile.mkdtemp(prefix="if-check-"))
    shutil.copytree(ROOT / "companies" / company / "dbt", scratch / "dbt", ignore=shutil.ignore_patterns("target", "logs", "metrics"))
    (scratch / "dbt" / "models" / "metrics").mkdir()
    (scratch / "dbt" / "models" / "metrics" / "agent.yml").write_text(yaml.safe_dump({"metrics": list(metrics.values())}, sort_keys=False))
    shutil.copy(ROOT / "companies" / company / f"run{run}" / "warehouse.duckdb", scratch / "warehouse.duckdb")
    req = {"metrics": {n: metrics[n]["config"]["meta"]["grain"] for n in names}, "start": FIRST_QUERY,
           "end": month_end(RUNS[run]["through"])}
    res = subprocess.run([sys.executable, str(METRIC_LAYER), str(scratch / "dbt"), str(scratch / "warehouse.duckdb"), json.dumps(req)],
                         capture_output=True, text=True)
    if res.returncode:
        raise SystemExit("MetricFlow failed on the run's metrics:\n" + res.stderr[-3000:])
    raw = json.loads(res.stdout.strip().splitlines()[-1])
    return {n: {p[:7]: (None if v is None else v * SCALE[metrics[n]["config"]["meta"]["format"]]) for p, v in s.items()}
            for n, s in raw.items()}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("company", choices=["trap", "control"])
    ap.add_argument("run", type=int, choices=sorted(RUNS))
    ap.add_argument("--dir", type=pathlib.Path, help="the run folder (default trees/<company>/run<N>)")
    args = ap.parse_args()
    run_dir = args.dir or ROOT / "trees" / args.company / f"run{args.run}" / "draft"
    through = RUNS[args.run]["through"]
    truth = json.loads((ROOT / "truth" / f"{args.company}.json").read_text())
    nodes, targets, drivers, metrics = load(run_dir)
    by_measures = {frozenset(q["measures"]): name for name, q in truth["quantities"].items() if q["measures"]}

    def quantity(n: int) -> str | None:
        m = nodes[n].get("metric")
        return by_measures.get(frozenset(metric_measures(m, metrics))) if m else None

    def label(n: int) -> str:
        q = quantity(n)
        return f"{n} {nodes[n]['name']}" + (f" [{q}]" if q else "")

    print(f"{args.company} run {args.run}: {len(nodes)} nodes, {sum(1 for n in nodes.values() if n.get('formula'))} formulas, "
          f"{len(targets)} targets, {len(drivers)} drivers, {len(metrics)} metric definitions\n")
    for n in sorted(nodes):
        x = nodes[n]
        what = f"metric {x['metric']}" if x.get("metric") else f"needs {x.get('needs')}"
        t = targets.get(n)
        print(f"  {label(n)}: {what}" + (f"; formula {x['formula']}" if x.get("formula") else "")
              + (f"; target {t['value']} by {t['by']} from {t['from']}" if t else ""))
    for k, d in drivers.items():
        print(f"  driver {k} ({d['sign']}): {d['statement']}")
    print()

    results = {}
    # 1. Every node's metric parses and queries.
    used = sorted({x["metric"] for x in nodes.values() if x.get("metric")}
                  | {m for x in nodes.values() if x.get("formula") for m in F.refs(x["formula"])[1]})
    values = query(args.company, args.run, metrics, used)
    empty = [m for m in used if not any(v is not None for v in values.get(m, {}).values())]
    results["1 metrics parse and query"] = not empty
    print(f"1. {len(used)} metrics parse and query through MetricFlow on run {args.run}'s warehouse"
          + (f"; no values: {empty}" if empty else "") + ".")

    def node_value(n, month):
        m = nodes.get(n, {}).get("metric")
        return values.get(m, {}).get(month) if m else None

    def metric_value(name, month):
        return values.get(name, {}).get(month)

    # 2. ARR's and churned ARR's formulas reconcile from January 2024.
    ok2 = True
    for q in ("arr", "churned_arr"):
        found = [n for n in nodes if quantity(n) == q]
        if len(found) != 1 or not nodes[found[0]].get("formula"):
            ok2 = False
            print(f"2. {q}: {'no node' if not found else 'several nodes' if len(found) > 1 else f'node {found[0]} has no formula'}.")
            continue
        n = found[0]
        tree = F.parse(nodes[n]["formula"])
        months = [f"{y}-{m:02d}" for y in (2024, 2025) for m in range(1, 13) if f"{y}-{m:02d}" <= through]
        gaps = [(p, F.evaluate(tree, p, node_value, metric_value), node_value(n, p)) for p in months]
        missing = [p for p, f, v in gaps if f is None or v is None]
        worst = max((abs(f - v) for p, f, v in gaps if f is not None and v is not None), default=None)
        good = not missing and worst is not None and worst <= TOLERANCE
        ok2 &= good
        print(f"2. {label(n)}: {nodes[n]['formula']} reconciles {months[0]} to {months[-1]}: {good} "
              f"(largest gap {worst if worst is None else round(worst, 6)}{', missing ' + str(missing) if missing else ''}).")
    results["2 ARR and churned ARR reconcile"] = ok2

    # 3. Qualified pipeline stays not measured.
    pipe = [n for n, x in nodes.items() if "pipeline" in x["name"].lower()]
    ok3 = len(pipe) == 1 and not nodes[pipe[0]].get("metric") and bool(str(nodes[pipe[0]].get("needs") or "").strip())
    results["3 pipeline not measured"] = ok3
    unmeasured = [f"{n} {x['name']} (needs {x.get('needs')})" for n, x in nodes.items() if not x.get("metric")]
    print(f"3. Pipeline node(s) {pipe}: not measured and names its data: {ok3}. Not measured: {unmeasured}.")

    # 4. The constraint chain, by the views' chainAt arithmetic.
    L = through

    def last_month(n):
        ps = [p for p, v in values.get(nodes[n].get("metric"), {}).items() if v is not None and p <= L]
        return max(ps) if ps else None

    def pace(n):
        t, lm = targets.get(n), last_month(n)
        if not t or not lm or not nodes[n].get("metric"):
            return None
        start = node_value(n, t["from"])
        if start is None:
            return None
        if mi(lm) >= mi(t["by"]):
            return t["value"]
        return start + (t["value"] - start) * (mi(lm) - mi(t["from"])) / (mi(t["by"]) - mi(t["from"]))

    goal = next(n for n, x in nodes.items() if x.get("goal"))
    chain, cur, costs = [goal], goal, []
    while nodes[cur].get("formula"):
        kids = [t for t in F.terms(nodes[cur]["formula"]) if t in targets and pace(t) is not None]
        if not kids:
            break
        tree = F.parse(nodes[cur]["formula"])
        base = F.evaluate(tree, L, node_value, metric_value)
        up = nodes[cur]["better"] == "up"
        cost = {}
        for t in kids:
            alt = F.evaluate(tree, L, node_value, metric_value, {t: pace(t)})
            cost[t] = (alt - base) if up else (base - alt)
        best = max(cost, key=cost.get)
        costs.append({label(k): round(v, 3) for k, v in cost.items()})
        chain.append(best)
        cur = best
    want = [CHAIN_QUANTITY[m] for m in truth["constraint_chain"][f"run {args.run}"]["chain"]]
    got = [quantity(n) for n in chain]
    results["4 constraint chain"] = got == want
    print(f"4. Chain at {L}: {' → '.join(label(n) for n in chain)}; answer key: {' → '.join(want)}: {got == want}.")
    for c in costs:
        print(f"   costs: {c}")
    print(f"   answer key costs at ARR: {truth['constraint_chain'][f'run {args.run}']['costs_at_arr']}")

    print(f"\n{'All four checks pass' if all(results.values()) else 'SOME CHECKS FAIL: ' + ', '.join(k for k, v in results.items() if not v)}")
    sys.exit(0 if all(results.values()) else 1)


if __name__ == "__main__":
    main()
