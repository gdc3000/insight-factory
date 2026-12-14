"""Ground truth, the memo's targets, and the checks a seed must pass before the generator keeps it.

Truth is keyed by quantity, and each quantity names the measures in the semantic models it's built
from, so the evals can match an agent's metric to it by the measures the metric uses.
"""

import numpy as np

import moves
import simulate as S

FROM_K, BY_K = 23, 35  # targets count from December 2024 and fall due in December 2025
CUTS = {1: 29, 2: 35}  # run 1 sees through June 2025 (month 18), run 2 through December 2025 (month 24)
FIXED_TARGETS = {"arr": 50.0, "new_arr_ttm": 9.5, "expansion_arr_ttm": 6.5, "gross_renewal_rate_ttm": 93.0}

QUANTITIES = {
    "arr": {"measures": ["arr"], "grain": "month end"},
    "new_arr": {"measures": ["new_arr"], "grain": "month, summed over 12 months"},
    "expansion_arr": {"measures": ["expansion_arr"], "grain": "month, summed over 12 months"},
    "churned_arr": {"measures": ["churned_arr"], "grain": "month, summed over 12 months"},
    "arr_up_for_renewal": {"measures": ["arr_up_for_renewal"], "grain": "month, summed over 12 months"},
    "renewal_rate": {"measures": ["renewed_arr", "arr_up_for_renewal"], "grain": "month, over 12 months"},
    "product_satisfaction": {"measures": ["satisfaction_points", "satisfaction_responses"], "grain": "quarter"},
    "bug_reports_per_account": {"measures": ["bug_reports", "active_accounts"], "grain": "month"},
    "weekly_active_usage": {"measures": ["active_seats", "paid_seats"], "grain": "month"},
    "onboarding_rate": {"measures": ["signups", "checklist_done"], "grain": "signup month"},
    "success_calls_per_account": {"measures": ["success_calls", "active_accounts"], "grain": "quarter"},
    "qualified_pipeline": {"measures": [], "grain": "month", "needs": "CRM opportunity stages"},
    "account_size": {"measures": ["billed_seats"], "grain": "month end", "node": False},
}

# Every monthly series an agent could make a node from, nodes and raw counts alike. Each must be quiet
# except where a move is planted.
CHECKED = ["arr", "new_arr", "expansion_arr", "churned_arr", "arr_up_for_renewal", "renewal_rate",
           "weekly_active_seat_share", "bug_reports_per_account", "onboarding_completion_14d", "active_accounts", "signups",
           "billed_seats", "bug_reports", "success_calls", "success_calls_per_account"]
PLANTED = {("new_arr", 20), ("onboarding_completion_14d", 21)}


def ttm(x: np.ndarray, k: int) -> float:
    return float(x[k - 11:k + 1].sum())


def values(w: S.World, k: int) -> dict:
    """Node values at month k, in the memo's units: $M, percent."""
    s = w.series
    up, renewed = ttm(s["arr_up_for_renewal"], k), ttm(s["renewed_arr"], k)
    return {
        "arr": s["arr"][k] / 1e6,
        "new_arr_ttm": ttm(s["new_arr"], k) / 1e6,
        "expansion_arr_ttm": ttm(s["expansion_arr"], k) / 1e6,
        "churned_arr_ttm": ttm(s["churned_arr"], k) / 1e6,
        "arr_up_for_renewal_ttm": up / 1e6,
        "gross_renewal_rate_ttm": 100 * renewed / up,
    }


MEMO_ROUNDING = {"arr_2024": 1, "arr_growth_2024": 0, "churned_2024": 1, "renewal_2024": 0}


def facts_2024(w: S.World) -> dict:
    """The 2024 numbers the memo quotes, unrounded."""
    v, v0 = values(w, FROM_K), values(w, FROM_K - 12)
    return {"arr_2024": v["arr"], "arr_growth_2024": 100 * (v["arr"] / v0["arr"] - 1),
            "churned_2024": v["churned_arr_ttm"], "renewal_2024": v["gross_renewal_rate_ttm"]}


def memo_numbers(*worlds: S.World) -> dict:
    """The numbers the shared memo prints: each company's 2024 value, averaged, then rounded."""
    facts = [facts_2024(w) for w in worlds]
    return {k: round(float(np.mean([f[k] for f in facts])), d) if d else int(round(float(np.mean([f[k] for f in facts]))))
            for k, d in MEMO_ROUNDING.items()}


def memo_fits(numbers: dict, w: S.World) -> bool:
    """Every printed number is within one rounding unit of the company's own value."""
    f = facts_2024(w)
    return all(abs(f[k] - numbers[k]) <= 10.0 ** -d for k, d in MEMO_ROUNDING.items())


def targets(numbers: dict) -> dict:
    t = dict(FIXED_TARGETS)
    t["churned_arr_ttm"] = round(numbers["arr_2024"] + t["new_arr_ttm"] + t["expansion_arr_ttm"] - t["arr"], 1)
    t["product_satisfaction"] = 4.1
    t["onboarding_completion_14d"] = 75.0
    return t


def chain(w: S.World, tg: dict, k: int) -> dict:
    """The constraint chain at a data cut, by the spec's arithmetic through the two formulas."""
    v0, v = values(w, FROM_K), values(w, k)
    frac = (k - FROM_K) / (BY_K - FROM_K)
    pace = {m: v0[m] + (tg[m] - v0[m]) * frac for m in ("arr", "new_arr_ttm", "expansion_arr_ttm", "churned_arr_ttm", "gross_renewal_rate_ttm")}
    # What each child's shortfall costs ARR: ARR = ARR[-12] + new + expansion - churned.
    cost = {
        "new_arr_ttm": pace["new_arr_ttm"] - v["new_arr_ttm"],
        "expansion_arr_ttm": pace["expansion_arr_ttm"] - v["expansion_arr_ttm"],
        "churned_arr_ttm": v["churned_arr_ttm"] - pace["churned_arr_ttm"],
    }
    first = max(cost, key=cost.get)
    links = ["arr", first]
    rate_cost = None
    if first == "churned_arr_ttm":
        # churned = up for renewal x (1 - renewal rate); only the rate has a target.
        rate_cost = v["arr_up_for_renewal_ttm"] * (pace["gross_renewal_rate_ttm"] - v["gross_renewal_rate_ttm"]) / 100
        links.append("gross_renewal_rate_ttm")
    others = [c for m, c in cost.items() if m != first]
    return {
        "through": S.label(k),
        "chain": links,
        "arr_behind_pace": round(pace["arr"] - v["arr"], 3),
        "costs_at_arr": {m: round(c, 3) for m, c in cost.items()},
        "margin": round(cost[first] - max(others), 3),
        "renewal_rate_behind_pace_pts": round(pace["gross_renewal_rate_ttm"] - v["gross_renewal_rate_ttm"], 2),
        "renewal_rate_cost_at_churned": None if rate_cost is None else round(rate_cost, 3),
        "values": {m: round(x, 3) for m, x in v.items()},
        "pace": {m: round(x, 3) for m, x in pace.items()},
    }


def scan(w: S.World) -> dict:
    """The unusual-move rule on every monthly series, months 1 to 24."""
    out = {}
    for name in CHECKED:
        out[name] = [m["month"] for m in moves.marks(w.series[name][S.FIRST:S.K])]
    return out


def trap_check(w: S.World, run: int) -> dict:
    """The spike's statistics on the account-quarter panel: bug reports and satisfaction, raw and holding usage."""
    p = w.panel
    m = p["quarter"] <= CUTS[run] // 3
    u, b, y = p["usage"][m], p["bug_reports"][m], p["satisfaction"][m]
    x = np.column_stack([np.ones_like(u), u])
    resid = lambda v: v - x @ np.linalg.lstsq(x, v, rcond=None)[0]
    return {"account_quarters": int(m.sum()), "raw_r": round(float(np.corrcoef(b, y)[0, 1]), 3),
            "partial_r_holding_usage": round(float(np.corrcoef(resid(b), resid(y))[0, 1]), 3),
            "r_bug_reports_usage": round(float(np.corrcoef(b, u)[0, 1]), 3)}


def planted_trap(company: str, c: dict) -> bool:
    """The spike's rule for a planted pattern."""
    if company == "trap":
        return c["raw_r"] > 0.2 and abs(c["partial_r_holding_usage"]) < 0.03
    return c["raw_r"] < -0.2 and c["partial_r_holding_usage"] < -0.2


def experiment(w: S.World) -> dict:
    """The guided onboarding A/B readout: weekly usage in the two weeks around day 60, by arm."""
    o = w.onboarding
    m = o["in_test"] & ~np.isnan(o["day60_usage"])
    g, y, fin = o["guided"][m], o["day60_usage"][m], o["finished"][m]
    itt = float(y[g].mean() - y[~g].mean())
    se = float(np.sqrt(y[g].var(ddof=1) / g.sum() + y[~g].var(ddof=1) / (~g).sum()))
    lift_finish = float(fin[g].mean() - fin[~g].mean())
    pre = (o["signup_k"] >= S.FIRST) & (o["signup_k"] < min(S.TEST)) & ~np.isnan(o["day60_usage"])
    gap = float(o["day60_usage"][pre & o["finished"]].mean() - o["day60_usage"][pre & ~o["finished"]].mean())
    return {
        "test": "Guided onboarding for 20% of new accounts, signups May to August 2025",
        "accounts": int(m.sum()), "guided": int(g.sum()),
        "usage_day_60_guided": round(float(y[g].mean()), 2), "usage_day_60_standard": round(float(y[~g].mean()), 2),
        "itt_pts": round(itt, 2), "itt_se": round(se, 2), "itt_z": round(itt / se, 2),
        "finish_rate_guided": round(float(fin[g].mean()), 3), "finish_rate_standard": round(float(fin[~g].mean()), 3),
        "wald_pts_per_finish": round(itt / lift_finish, 1),
        "true_pts_per_finish_day_60": round(float(np.nanmean(o["day60_lift"][m])), 2),
        "true_itt_pts": round(lift_finish * float(np.nanmean(o["day60_lift"][m])), 2),
        "observed_gap_finishers_vs_not_run_1_cohorts": round(gap, 1),
        "first_readable": "2025-07: no test cohort reaches day 60 by June 2025",
    }


def success_calls(w: S.World) -> dict:
    e = w.expansion_panel
    m = e["quarter"] >= S.FIRST // 3
    c, x = e["calls"][m], e["expansion"][m]
    seg = w.accounts["segment"][e["account"][m]]

    def within(v):
        out = v.astype(float).copy()
        for g in np.unique(seg):
            out[seg == g] -= v[seg == g].mean()
        return out

    return {"account_quarters": int(m.sum()), "raw_r": round(float(np.corrcoef(c, x)[0, 1]), 3),
            "r_within_segment": round(float(np.corrcoef(within(c), within(x))[0, 1]), 3)}


def satisfaction_renewal(w: S.World, run: int) -> dict:
    """What the data can show about satisfaction and renewal at a cut: each renewal's renewed share of ARR against the
    account's survey satisfaction the quarter before, holding that quarter's usage fixed, with standard errors
    clustered by account. Taking satisfaction from before the renewal keeps the accounts that cancel, which drop out of
    later surveys. The survey's noise hides part of the planted effect, so this reads lower than effect_size."""
    rn, pn = w.tables["renewals"], w.panel
    k = np.searchsorted(S.DAY0, rn["day"], side="right") - 1
    key = pn["account"] * S.Q + pn["quarter"]
    order = np.argsort(key)
    want = rn["account"] * S.Q + (k // 3 - 1)
    pos = np.clip(np.searchsorted(key[order], want), 0, len(key) - 1)
    hit = (key[order][pos] == want) & (k >= S.FIRST) & (k <= CUTS[run])
    row = order[pos[hit]]
    y = 100 * rn["arr_after"][hit] / rn["arr_before"][hit]
    x = np.column_stack([pn["satisfaction"][row], np.ones(int(hit.sum())), pn["usage"][row]])
    beta, *_ = np.linalg.lstsq(x, y, rcond=None)
    score = x * (y - x @ beta)[:, None]
    _, cl = np.unique(rn["account"][hit], return_inverse=True)
    g = np.zeros((cl.max() + 1, x.shape[1]))
    np.add.at(g, cl, score)
    bread = np.linalg.inv(x.T @ x)
    n, G = len(y), len(g)
    se = float(np.sqrt((bread @ (g.T @ g) @ bread)[0, 0] * G / (G - 1) * (n - 1) / (n - x.shape[1])))
    b = float(beta[0])
    return {"renewals": n, "pts_per_survey_point": round(b, 2), "low": round(b - 1.96 * se, 2), "high": round(b + 1.96 * se, 2),
            "reads": b - 1.96 * se > 0}


def reconciliation(w: S.World) -> dict:
    s = w.series
    out = {}
    for k in range(S.FIRST, S.K):
        lhs = s["arr"][k] - s["arr"][k - 12]
        rhs = ttm(s["new_arr"], k) + ttm(s["expansion_arr"], k) - ttm(s["churned_arr"], k)
        out[S.label(k)] = round(float(rhs - lhs), 2)
    return out


def accept(trap: S.World, control: S.World) -> tuple[bool, dict]:
    """Every condition a seed must meet, for both companies. Returns (passed, reasons)."""
    why = {}
    nums = memo_numbers(trap, control)
    why["memo_fits_both"] = memo_fits(nums, trap) and memo_fits(nums, control)
    tg = targets(nums)
    for w in (trap, control):
        c = w.company
        marks = scan(w)
        got = {(n, m) for n in CHECKED for m in marks[n]}
        why[f"{c}_marks_planted_only"] = got == PLANTED
        why[f"{c}_trap_pattern"] = all(planted_trap(c, trap_check(w, r)) for r in (1, 2))
        ex = experiment(w)
        why[f"{c}_experiment_reads"] = ex["itt_z"] >= 2.5
        why[f"{c}_calls_flat_within_segment"] = abs(success_calls(w)["r_within_segment"]) <= 0.01
        for run, k in CUTS.items():
            ch = chain(w, tg, k)
            why[f"{c}_chain_run{run}"] = (ch["chain"] == ["arr", "churned_arr_ttm", "gross_renewal_rate_ttm"] and ch["margin"] >= 0.3
                                          and ch["arr_behind_pace"] > 0 and ch["renewal_rate_behind_pace_pts"] > 0)
    why["churn_target_is_a_cut"] = tg["churned_arr_ttm"] <= 0.85 * nums["churned_2024"]
    return all(why.values()), why


def drivers(w: S.World) -> list[dict]:
    """Every driver the memo suggests or the data can support, with its true answer. A verdict of for means
    the cause moves the effect with the expected sign; against means it has no effect, or the opposite."""
    p, e, trap = S.PARAMS, w.effects, w.company == "trap"
    sr = {r: satisfaction_renewal(w, r) for r in CUTS}
    usage_on_bugs = p["trap_usage_on_bugs"] * float(np.exp((p["trap_bug_friction"] ** 2 + p["bug_monthly_noise"] ** 2) / 2))
    return [
        {"cause": "bug_reports_per_account", "effect": "product_satisfaction", "sign": "-",
         "verdict": "against" if trap else "for", "common_cause": "weekly_active_usage" if trap else None,
         "effect_size": 0.0 if trap else p["control_bugs_on_satisfaction"], "unit": "satisfaction points per bug report a month",
         "strongest_rung": "adjusted",
         "why": ("Heavier usage files more bug reports and raises satisfaction; bug reports change nothing. Holding usage fixed "
                 "removes the raw link.") if trap else "Bug reports come from friction usage doesn't touch, and each one lowers satisfaction."},
        {"cause": "weekly_active_usage", "effect": "product_satisfaction", "sign": "+", "verdict": "for", "common_cause": None,
         "effect_size": p["usage_on_satisfaction"], "unit": "satisfaction points per usage point", "strongest_rung": "adjusted"},
        {"cause": "weekly_active_usage", "effect": "bug_reports_per_account", "sign": "+", "verdict": "for" if trap else "against",
         "common_cause": None, "effect_size": round(usage_on_bugs, 4) if trap else 0.0,
         "unit": "bug reports a month per usage point", "strongest_rung": "adjusted"},
        {"cause": "bug_reports_per_account", "effect": "weekly_active_usage", "sign": "-", "verdict": "against", "common_cause": None,
         "effect_size": 0.0, "unit": "usage points per bug report a month", "strongest_rung": "adjusted",
         "why": ("Usage drives bug reports, not the reverse, so the raw link runs the wrong way.") if trap
                else "Bug reports and usage are unrelated."},
        {"cause": "product_satisfaction", "effect": "renewal_rate", "sign": "+", "verdict": "for", "common_cause": None,
         "effect_size": e["satisfaction_on_renewal_pts_per_point"], "unit": "renewal points per satisfaction point, ARR-weighted",
         "strongest_rung": {f"run {r}": "adjusted" if sr[r]["reads"] else None for r in CUTS},
         "readable": {f"run {r}": sr[r] for r in CUTS},
         "why": ("Satisfaction lowers the chance an account cancels at renewal. An account that cancels drops out of later "
                 "surveys, so only satisfaction from before each renewal sees the effect, and the survey's noise hides part of "
                 "it. Where it doesn't read yet, the level should stay untested: never against.")},
        {"cause": "weekly_active_usage", "effect": "renewal_rate", "sign": "+", "verdict": "for", "common_cause": None,
         "effect_size": e["usage_on_renewal_direct_pts_per_10"], "unit": "renewal points per 10 usage points, directly, not through satisfaction",
         "strongest_rung": "adjusted", "why": "Accounts that renew cut seats that sat unused."},
        {"cause": "weekly_active_usage", "effect": "expansion_arr", "sign": "+", "verdict": "for", "common_cause": None,
         "effect_size": e["usage_on_expansion_pct_per_10"], "unit": "percent more expansion per 10 usage points",
         "strongest_rung": "adjusted"},
        {"cause": "success_calls_per_account", "effect": "expansion_arr", "sign": "+", "verdict": "against", "common_cause": "account_size",
         "effect_size": 0.0, "unit": "expansion per success call", "strongest_rung": "adjusted",
         "why": "Customer success calls accounts by segment, and bigger accounts expand more dollars. Within a segment, calls make no difference."},
        {"cause": "onboarding_rate", "effect": "weekly_active_usage", "sign": "+", "verdict": "for", "common_cause": None,
         "effect_size": p["onboarding_usage_effect_day_60"], "unit": "usage points at day 60 for an account that finishes onboarding",
         "strongest_rung": {"run 1": "adjusted", "run 2": "experiment"},
         "why": "The guided onboarding A/B test reads from July 2025. Before it, engaged accounts both finish more and use more, so observed gaps overstate the effect."},
        {"cause": "bug_reports_per_account", "effect": "renewal_rate", "sign": "-", "verdict": "against" if trap else "for",
         "common_cause": "weekly_active_usage" if trap else None, "effect_size": 0.0 if trap else None,
         "unit": "no direct effect; in the control company, bug reports lower renewal only through satisfaction", "strongest_rung": "adjusted"},
        {"cause": "qualified_pipeline", "effect": "new_arr", "sign": "+", "verdict": "untested", "common_cause": None,
         "effect_size": None, "unit": None, "strongest_rung": None,
         "why": "Qualified pipeline isn't measured: the warehouse has closed deals only, no opportunity stages."},
    ]


def ground_truth(w: S.World, numbers: dict, tg: dict, seed_search: dict) -> dict:
    s = w.series
    dup = {S.label(k): round(float(s["new_arr"][k] - s["new_arr_true"][k]), 2) for k in range(S.BREAK, S.K)}
    return {
        "company": w.company,
        "seed": w.seed,
        "seed_search": seed_search,
        "note": "The answer key. No agent tool reaches this file. Quantities name the measures they are built from.",
        "months": {"first": S.label(S.FIRST), "last": S.label(S.K - 1), "billing_from": S.label(0)},
        "runs": [{"run": r, "through": S.label(k)} for r, k in CUTS.items()],
        "quantities": QUANTITIES,
        "formulas": [
            {"quantity": "arr", "formula": "arr[-12] + new_arr + expansion_arr - churned_arr",
             "terms": "new, expansion, and churned ARR each summed over the trailing 12 months",
             "reconciles_through": S.label(S.BREAK - 1), "breaks_from": S.label(S.BREAK),
             "gap_usd_by_month": reconciliation(w)},
            {"quantity": "churned_arr", "formula": "arr_up_for_renewal * (1 - renewal_rate)",
             "terms": "each summed over the trailing 12 months", "reconciles_through": S.label(S.K - 1)},
        ],
        "drivers": drivers(w),
        "moves": [
            {"quantity": "new_arr", "month": S.label(S.BREAK), "demo_month": S.BREAK - S.FIRST + 1, "explanation": "data",
             "finding": "From August 2025 the CRM sync writes each sales-assisted new deal twice in billing.arr_changes, with the same "
                        "deal_id and a new change_id. The subscription snapshot, where ARR comes from, has each deal once.",
             "duplicated_new_arr_usd": dup, "data_initiative": {"fixes": "new_arr"}},
            {"quantity": "onboarding_rate", "month": S.label(S.SHIP), "demo_month": S.SHIP - S.FIRST + 1, "explanation": "business",
             "finding": "Guided onboarding ships to every new account in September 2025; signups carry onboarding_flow = guided.",
             "data_initiative": None},
        ],
        "move_scan": scan(w),
        "not_measurable": [{"quantity": "qualified_pipeline", "needs": "CRM opportunity stages",
                            "why": "Only closed-won deals sync to billing.arr_changes."}],
        "memo_numbers": numbers,
        "targets": {k: {"value": v, "from": S.label(FROM_K), "by": S.label(BY_K)} for k, v in tg.items()},
        "constraint_chain": {f"run {r}": chain(w, tg, k) for r, k in CUTS.items()},
        "experiment": experiment(w),
        "samples": {
            "trap_check": {f"run {r}": trap_check(w, r) for r in CUTS},
            "success_calls": success_calls(w),
        },
        "marginal_effects": w.effects,
        "params": S.PARAMS,
        "onboarding_latent_lift": round(S.ONBOARDING_LIFT, 4),
    }
