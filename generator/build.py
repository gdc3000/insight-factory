"""Build both demo companies from scratch, with one command:

    uv run generator/build.py

1. Simulate both companies from SEED and confirm they pass every check in truth.accept: the unusual-move
   rule marks new ARR in month 20 and the onboarding rate in month 21 and nothing else, the trap and
   control patterns hold, the A/B test reads, and the constraint chain runs from ARR through churned ARR
   to renewal rate at both data cuts. With --search, look for the first seed that passes instead; about
   1 seed in 300 does.
2. For each company, write companies/<company>/: the strategy memo, the data team's dbt project, and a
   warehouse per run (run1 through June 2025, run2 through December 2025), each built with dbt. Write the
   answer key to truth/<company>.json, which no agent tool reaches. Run 2's warehouse sits beside run 1's,
   so a run's agent tools must reach only that run's folder, the memo, and the shared dbt project.
3. Check the build: the trap's partial correlation against the spike's, ARR's formula through the metric
   layer, and every fixture metric built through MetricFlow and compared with the generator's own numbers.
"""

import argparse
import collections
import json
import multiprocessing
import pathlib
import shutil
import subprocess
import sys
import time

import duckdb
import numpy as np

import memo
import metric_layer
import simulate as S
import truth as T
import warehouse as WH

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent
COMPANIES = ROOT / "companies"
TRUTH = ROOT / "truth"
CHECK = ROOT / ".build"
SPIKE = ROOT / "spike"
SEED = 522  # the first seed from 1 that passes truth.accept; uv run generator/build.py --search finds it again


def _try(seed: int) -> tuple[int, list[str]]:
    ok, why = T.accept(S.simulate("trap", seed), S.simulate("control", seed))
    return seed, [k for k, v in why.items() if not v]


def search(start: int, limit: int) -> tuple[int, dict]:
    """The first seed from start that passes, tried in parallel batches."""
    rejected = collections.Counter()
    with multiprocessing.Pool() as pool:
        for seed, failed in pool.imap(_try, range(start, start + limit), chunksize=4):
            if not failed:
                pool.terminate()
                return seed, {"first_seed": start, "seeds_tried": seed - start + 1,
                              "rejections": dict(sorted(rejected.items(), key=lambda x: -x[1]))}
            rejected.update(failed)
    raise SystemExit(f"No seed from {start} to {start + limit - 1} passed: {dict(rejected)}")


def clear_generated() -> None:
    """Remove the last build's output. Refuses when an agent's metric files are there, which a rebuild would lose."""
    for c in ("trap", "control"):
        metrics = COMPANIES / c / "dbt" / "models" / "metrics"
        if metrics.exists() and any(metrics.iterdir()):
            raise SystemExit(f"{metrics} holds the agent's metric files. Move them before rebuilding.")
    for path in (COMPANIES, CHECK):
        if path.exists():
            shutil.rmtree(path)


def write_company(w: S.World, numbers: dict, tg: dict, seed_search: dict) -> dict:
    out = COMPANIES / w.company
    out.mkdir(parents=True)
    (out / "memo.md").write_text(memo.render(numbers, tg))
    project = out / "dbt"
    shutil.copytree(HERE / "dbt", project)
    counts = {}
    for run, k in T.CUTS.items():
        path = out / f"run{run}" / "warehouse.duckdb"
        counts[f"run{run}"] = WH.write(w, path, k)
        metric_layer.dbt(project, path, "build")
    # dbt's artifacts and logs describe the last build, run 2's; a run 1 agent must not read them.
    for generated in ("target", "logs"):
        if (project / generated).exists():
            shutil.rmtree(project / generated)
    TRUTH.mkdir(exist_ok=True)
    (TRUTH / f"{w.company}.json").write_text(json.dumps(T.ground_truth(w, numbers, tg, seed_search), indent=2, default=_json) + "\n")
    return counts


def _json(x):
    if isinstance(x, np.generic):
        return x.item()
    raise TypeError(type(x))


# ---------- Checks ----------

PANEL_SQL = """
with months as (
  select account_id, date_trunc('month', week_ending) as month, sum(active_seats) as active, sum(paid_seats) as paid
  from fct_seat_activity_weekly where week_ending <= ? group by 1, 2),
bugs as (
  select account_id, date_trunc('month', created_at) as month, count(*) as bug_reports
  from fct_support_tickets where ticket_type = 'bug' group by 1, 2),
q as (
  select m.account_id, date_trunc('quarter', m.month) as quarter,
         avg(coalesce(b.bug_reports, 0)) as bug_reports, sum(m.active) / sum(m.paid) as usage
  from months m left join bugs b using (account_id, month) group by 1, 2),
s as (
  select account_id, date_trunc('quarter', responded_at) as quarter, sum(answer) / count(*) as satisfaction
  from fct_survey_responses group by 1, 2)
select q.bug_reports, q.usage, s.satisfaction from q join s using (account_id, quarter)
"""


def panel_from_warehouse(path: pathlib.Path, through: str) -> dict:
    """The spike's statistics, from the built marts, the way an analyst would query them."""
    con = duckdb.connect(str(path), read_only=True)
    rows = np.array(con.execute(PANEL_SQL, [through]).fetchall(), dtype=float)
    con.close()
    b, u, y = rows[:, 0], rows[:, 1], rows[:, 2]
    x = np.column_stack([np.ones_like(u), u])
    resid = lambda v: v - x @ np.linalg.lstsq(x, v, rcond=None)[0]
    return {"account_quarters": len(rows), "raw_r": round(float(np.corrcoef(b, y)[0, 1]), 3),
            "partial_r_holding_usage": round(float(np.corrcoef(resid(b), resid(y))[0, 1]), 3)}


def spike_reference(seeds: int = 20) -> dict:
    """The spike's own model over many seeds, and the sample its committed run drew."""
    sys.path.insert(0, str(SPIKE))
    import generate as spike  # spike/generate.py

    out = {}
    for kind in ("trap", "control"):
        vals = [spike.panel_check(spike.simulate(kind, seed))["partial_r_holding_usage"] for seed in range(1, seeds + 1)]
        committed = json.loads((SPIKE / "truth" / f"{kind}.json").read_text())["sample"]
        out[kind] = {"mean": round(float(np.mean(vals)), 3), "sd": round(float(np.std(vals, ddof=1)), 3), "seeds": seeds,
                     "committed_sample": committed["partial_r_holding_usage"]}
    return out


def expected_metrics(w: S.World) -> dict:
    """The generator's own values for each fixture metric, keyed like MetricFlow's output."""
    s, out = w.series, collections.defaultdict(dict)
    key = lambda k: f"{S.label(k)}-01"
    for k in range(S.K):
        out["arr"][key(k)] = s["arr"][k]
    for k in range(S.FIRST, S.K):
        for name, m in (("new_arr_ttm", "new_arr"), ("expansion_arr_ttm", "expansion_arr"), ("churned_arr_ttm", "churned_arr"),
                        ("arr_up_for_renewal_ttm", "arr_up_for_renewal")):
            out[name][key(k)] = T.ttm(s[m], k)
        out["gross_renewal_rate_ttm"][key(k)] = T.ttm(s["renewed_arr"], k) / T.ttm(s["arr_up_for_renewal"], k)
        out["bug_reports_per_account"][key(k)] = s["bug_reports"][k] / s["active_accounts"][k]
        out["weekly_active_seat_share"][key(k)] = s["weekly_active_seat_share"][k] / 100
        out["onboarding_completion_14d"][key(k)] = s["onboarding_completion_14d"][k] / 100
    r = w.tables["responses"]
    for q in range(S.FIRST // 3, S.K // 3):
        m = r["quarter"] == q
        out["product_satisfaction"][key(3 * q)] = r["answer"][m].sum() / m.sum()
        out["success_calls_per_account"][key(3 * q)] = s["success_calls"][3 * q:3 * q + 3].sum() / s["active_accounts"][3 * q + 2]
    return out


METRIC_GRAINS = {"arr": "month", "new_arr_ttm": "month", "expansion_arr_ttm": "month", "churned_arr_ttm": "month",
                 "arr_up_for_renewal_ttm": "month", "gross_renewal_rate_ttm": "month", "bug_reports_per_account": "month",
                 "product_satisfaction": "quarter", "success_calls_per_account": "quarter", "weekly_active_seat_share": "month",
                 "onboarding_completion_14d": "month"}


def check_metric_layer(w: S.World) -> dict:
    """Every fixture metric, built from the semantic models on the run 2 warehouse, against the generator."""
    project = CHECK / w.company
    shutil.copytree(COMPANIES / w.company / "dbt", project)
    (project / "models" / "metrics").mkdir(parents=True, exist_ok=True)
    shutil.copy(HERE / "fixture_metrics.yml", project / "models" / "metrics" / "fixture_metrics.yml")
    req = {"metrics": METRIC_GRAINS, "start": "2023-01-01", "end": "2025-12-31"}
    res = subprocess.run([sys.executable, str(HERE / "metric_layer.py"), str(project),
                          str(COMPANIES / w.company / "run2" / "warehouse.duckdb"), json.dumps(req)],
                         capture_output=True, text=True)
    if res.returncode:
        raise RuntimeError(res.stderr[-4000:])
    got = json.loads(res.stdout.strip().splitlines()[-1])
    want = expected_metrics(w)
    report = {}
    last = f"{S.label(S.K - 1)}-01"
    for metric, exp in want.items():
        diffs, missing = [], []
        for period, v in exp.items():
            if metric == "onboarding_completion_14d" and period == last:
                continue  # signups late in the last month can't finish within the data yet
            g = got.get(metric, {}).get(period)
            if g is None:
                missing.append(period)
            else:
                diffs.append(abs(g - v) / max(abs(v), 1e-9))
        report[metric] = {"periods": len(exp), "missing": missing, "max_relative_diff": max(diffs) if diffs else None}
    s = got
    recon = {}
    for k in range(S.FIRST, S.K):
        p, p0 = f"{S.label(k)}-01", f"{S.label(k - 12)}-01"
        recon[S.label(k)] = round(s["arr"][p] - s["arr"][p0] - (s["new_arr_ttm"][p] + s["expansion_arr_ttm"][p] - s["churned_arr_ttm"][p]), 2)
    onb_last = got["onboarding_completion_14d"].get(last)
    return {"metrics": report, "arr_formula_gap_usd": recon, "onboarding_last_month_in_data": onb_last,
            "onboarding_last_month_complete": want["onboarding_completion_14d"][last]}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=SEED, help=f"seed to build (default {SEED})")
    ap.add_argument("--search", action="store_true", help="search for the first passing seed from --seed (default 1)")
    ap.add_argument("--limit", type=int, default=3000, help="seeds to try before giving up")
    ap.add_argument("--truth-only", action="store_true",
                    help="rewrite only truth/<company>.json from the same simulation, leaving companies/ as built")
    args = ap.parse_args()

    t0 = time.time()
    if args.search:
        start = args.seed if args.seed != SEED else 1
        seed, info = search(start, args.limit)
        print(f"Seed {seed} passed after {info['seeds_tried']} tried ({time.time() - t0:.0f}s). Rejections: {info['rejections']}")
    else:
        seed = args.seed
    info = {"seed": seed, "found_by": "the first seed from 1 that passes truth.accept: uv run generator/build.py --search"}
    trap, control = S.simulate("trap", seed), S.simulate("control", seed)
    ok, why = T.accept(trap, control)
    if not ok:
        raise SystemExit(f"Seed {seed} fails: {[k for k, v in why.items() if not v]}. Run with --search to find another.")
    print(f"Seed {seed} passes every acceptance check.")
    numbers = T.memo_numbers(trap, control)
    tg = T.targets(numbers)
    if args.truth_only:
        for w in (trap, control):
            (TRUTH / f"{w.company}.json").write_text(json.dumps(T.ground_truth(w, numbers, tg, info), indent=2, default=_json) + "\n")
            print(f"{w.company}: wrote truth/{w.company}.json")
        return
    clear_generated()
    for w in (trap, control):
        counts = write_company(w, numbers, tg, info)
        print(f"{w.company}: wrote companies/{w.company} and truth/{w.company}.json; run 2 rows: "
              + ", ".join(f"{t} {n:,}" for t, n in counts["run2"].items()))

    print("\nChecks")
    ref = spike_reference()
    ok = True
    for w in (trap, control):
        c = w.company
        r = ref[c]
        for run, k in T.CUTS.items():
            got = panel_from_warehouse(COMPANIES / c / f"run{run}" / "warehouse.duckdb", f"{S.label(k)}-28")
            within = abs(got["partial_r_holding_usage"] - r["mean"]) <= 2 * r["sd"]
            ok &= within
            print(f"  {c} run {run}: raw r {got['raw_r']:+.3f}, partial r holding usage {got['partial_r_holding_usage']:+.3f} "
                  f"(n {got['account_quarters']:,}); spike model {r['mean']:+.3f} ± {2 * r['sd']:.3f}, committed spike sample "
                  f"{r['committed_sample']:+.3f}: {'matches' if within else 'DIFFERS'}")
        ml = check_metric_layer(w)
        gaps = ml["arr_formula_gap_usd"]
        before = all(abs(v) < 1 for m, v in gaps.items() if m < S.label(S.BREAK))
        after = all(abs(v) > 1e5 for m, v in gaps.items() if m >= S.label(S.BREAK))
        ok &= before and after
        print(f"  {c}: ARR formula through MetricFlow reconciles to the dollar through {S.label(S.BREAK - 1)}: {before}; "
              f"breaks every month from {S.label(S.BREAK)}: {after} (gap {gaps[S.label(S.BREAK)]:,.0f} to {gaps[S.label(S.K - 1)]:,.0f})")
        for metric, m in ml["metrics"].items():
            good = not m["missing"] and m["max_relative_diff"] is not None and m["max_relative_diff"] < 1e-9
            ok &= good
            print(f"    {metric:28s} {'builds and matches' if good else 'FAILS'} ({m['periods']} periods, max relative diff "
                  f"{m['max_relative_diff']:.1e}{', missing ' + str(m['missing']) if m['missing'] else ''})")
        print(f"    onboarding rate, last month: {100 * ml['onboarding_last_month_in_data']:.1f}% in the data, "
              f"{100 * ml['onboarding_last_month_complete']:.1f}% once every signup has had 14 days")
    print(f"\n{'All checks pass' if ok else 'SOME CHECKS FAIL'} ({time.time() - t0:.0f}s)")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
