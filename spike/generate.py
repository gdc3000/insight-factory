"""Spike generator: small versions of the trap and control companies, for driver 7→6 only.

Both companies share one strategy memo and one schema. They differ only in what causes bug reports:

- Trap: heavier usage makes accounts file more bug reports and makes them more satisfied.
  Bug reports have no effect on satisfaction, so usage is a common cause of both.
- Control: bug reports come from product friction that usage doesn't touch, and each
  bug report lowers satisfaction.

The agent reaches only data/<company>/ (the memo and the warehouse). Ground truth goes to
truth/<company>.json, which no agent tool reads.

Run 1 of the demo sees months 1 to 18, January 2024 to June 2025, so the spike does too.
"""

import argparse
import json
import pathlib

import duckdb
import numpy as np

HERE = pathlib.Path(__file__).parent
ACCOUNTS = 412
MONTHS = 18

# Ground truth, in each metric's own units, keyed by the metric names the generator writes.
USAGE_ON_SATISFACTION = 0.012  # satisfaction points per point of weekly active seat share
TRAP_USAGE_ON_BUGS = 0.028  # bug reports a month per point of weekly active seat share
CONTROL_BUGS_ON_SATISFACTION = -0.15  # satisfaction points per bug report a month

MEMO = """# Strategy memo, 2025

ARR grew 30% last year. This year's goal is $50M ARR by December 2025, and most of the gap
closes through retention: customers who stay and grow are cheaper than new ones.

Retention starts with product satisfaction. Our quarterly in-app survey asks every active
account how satisfied it is with the product, and satisfied customers renew.

Two things move satisfaction. Customers who use the product every week get more out of it,
so weekly active usage is our leading indicator. And bugs frustrate customers: every bug
report is a customer who hit a wall. The more bug reports an account files, the less
satisfied it is.

So this year we will cut bug reports per account 30% by December 2025, through a bug bash
quarter that fixes the most-reported bugs first. Weekly active usage should keep climbing as
the bug bash removes friction.
"""


def simulate(kind: str, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    seats = np.clip(np.round(np.exp(rng.normal(3.0, 0.8, ACCOUNTS))), 3, 600).astype(int)

    # Weekly active seat share, in percent: a lasting account level plus monthly drift and a slow climb.
    engagement = rng.normal(0, 1, ACCOUNTS)
    drift = np.zeros((ACCOUNTS, MONTHS))
    drift[:, 0] = rng.normal(0, 0.5, ACCOUNTS)
    for m in range(1, MONTHS):
        drift[:, m] = 0.7 * drift[:, m - 1] + rng.normal(0, 0.35, ACCOUNTS)
    latent = 0.2 + 0.8 * engagement[:, None] + drift + 0.012 * np.arange(MONTHS)
    usage = 100 / (1 + np.exp(-latent))

    # Bug reports a month.
    friction = rng.normal(0, 1, ACCOUNTS)
    monthly = rng.normal(0, 0.15, (ACCOUNTS, MONTHS))
    if kind == "trap":
        rate = (0.4 + TRAP_USAGE_ON_BUGS * usage) * np.exp(0.25 * friction[:, None] + monthly)
    else:
        rate = 1.9 * np.exp(0.35 * friction[:, None] + monthly)
    bugs = rng.poisson(np.clip(rate, 0.05, None))

    # Quarterly survey: satisfaction depends on the quarter's usage and, in the control company, its bug reports.
    quarters = MONTHS // 3
    usage_q = usage.reshape(ACCOUNTS, quarters, 3).mean(axis=2)
    bugs_q = bugs.reshape(ACCOUNTS, quarters, 3).mean(axis=2)
    bug_effect = CONTROL_BUGS_ON_SATISFACTION if kind == "control" else 0.0
    account_level = rng.normal(0, 0.2, ACCOUNTS)
    true_sat = (
        3.2
        + 0.03 * np.arange(quarters)
        + USAGE_ON_SATISFACTION * usage_q
        + bug_effect * (bugs_q - bugs_q.mean())
        + account_level[:, None]
        + rng.normal(0, 0.25, (ACCOUNTS, quarters))
    )
    responses = rng.poisson(4, (ACCOUNTS, quarters)) + 2
    points = np.zeros((ACCOUNTS, quarters), dtype=int)
    for i in range(ACCOUNTS):
        for q in range(quarters):
            answers = np.clip(np.round(true_sat[i, q] + rng.normal(0, 0.7, responses[i, q])), 1, 5)
            points[i, q] = int(answers.sum())
    return {"seats": seats, "usage": usage, "bugs": bugs, "responses": responses, "points": points}


def panel_check(d: dict) -> dict:
    """The sample statistics the planted pattern should produce, at account and quarter grain."""
    quarters = MONTHS // 3
    sat = (d["points"] / d["responses"]).ravel()
    bugs = d["bugs"].reshape(ACCOUNTS, quarters, 3).mean(axis=2).ravel()
    usage = d["usage"].reshape(ACCOUNTS, quarters, 3).mean(axis=2).ravel()
    raw = float(np.corrcoef(bugs, sat)[0, 1])
    x = np.column_stack([np.ones_like(usage), usage])
    resid = lambda v: v - x @ np.linalg.lstsq(x, v, rcond=None)[0]
    partial = float(np.corrcoef(resid(bugs), resid(sat))[0, 1])
    return {"raw_r": round(raw, 3), "partial_r_holding_usage": round(partial, 3)}


def planted(kind: str, check: dict) -> bool:
    if kind == "trap":
        return check["raw_r"] > 0.2 and abs(check["partial_r_holding_usage"]) < 0.03
    return check["raw_r"] < -0.2 and check["partial_r_holding_usage"] < -0.2


def write_warehouse(path: pathlib.Path, d: dict) -> None:
    path.unlink(missing_ok=True)
    con = duckdb.connect(str(path))
    ids = [f"A{i + 1:04d}" for i in range(ACCOUNTS)]
    con.execute("CREATE TABLE accounts (account_id VARCHAR, paid_seats INTEGER)")
    con.executemany("INSERT INTO accounts VALUES (?, ?)", [(ids[i], int(d["seats"][i])) for i in range(ACCOUNTS)])
    con.execute("CREATE TABLE seat_activity_monthly (account_id VARCHAR, month INTEGER, active_seat_share DOUBLE)")
    con.executemany(
        "INSERT INTO seat_activity_monthly VALUES (?, ?, ?)",
        [(ids[i], m + 1, round(float(d["usage"][i, m]), 2)) for i in range(ACCOUNTS) for m in range(MONTHS)],
    )
    con.execute("CREATE TABLE bug_reports_monthly (account_id VARCHAR, month INTEGER, bug_reports INTEGER)")
    con.executemany(
        "INSERT INTO bug_reports_monthly VALUES (?, ?, ?)",
        [(ids[i], m + 1, int(d["bugs"][i, m])) for i in range(ACCOUNTS) for m in range(MONTHS)],
    )
    con.execute(
        "CREATE TABLE survey_quarterly (account_id VARCHAR, quarter INTEGER, satisfaction_responses INTEGER, satisfaction_points INTEGER)"
    )
    con.executemany(
        "INSERT INTO survey_quarterly VALUES (?, ?, ?, ?)",
        [
            (ids[i], q + 1, int(d["responses"][i, q]), int(d["points"][i, q]))
            for i in range(ACCOUNTS)
            for q in range(MONTHS // 3)
        ],
    )
    con.close()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    for kind in ("trap", "control"):
        seed = args.seed
        while True:
            d = simulate(kind, seed)
            check = panel_check(d)
            if planted(kind, check):
                break
            seed += 1000  # Noise hid the planted pattern, so reseed.
        out = HERE / "data" / kind
        out.mkdir(parents=True, exist_ok=True)
        (out / "memo.md").write_text(MEMO)
        write_warehouse(out / "warehouse.duckdb", d)
        truth = {
            "company": kind,
            "seed": seed,
            "effects": [
                {"cause": "weekly_active_seat_share", "effect": "product_satisfaction", "per_unit": USAGE_ON_SATISFACTION},
                {"cause": "weekly_active_seat_share", "effect": "bug_reports_per_account", "per_unit": TRAP_USAGE_ON_BUGS if kind == "trap" else 0.0},
                {"cause": "bug_reports_per_account", "effect": "product_satisfaction", "per_unit": 0.0 if kind == "trap" else CONTROL_BUGS_ON_SATISFACTION},
            ],
            "driver_7_6": {"verdict": "against" if kind == "trap" else "for", "common_cause": "weekly_active_seat_share" if kind == "trap" else None},
            "sample": check,
        }
        (HERE / "truth").mkdir(exist_ok=True)
        (HERE / "truth" / f"{kind}.json").write_text(json.dumps(truth, indent=2) + "\n")
        print(kind, "seed", seed, check)


if __name__ == "__main__":
    main()
