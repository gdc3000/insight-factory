"""Simulate the demo company month by month, January 2023 to December 2025.

A B2B SaaS company sells seats on annual contracts. About 3,250 accounts hold $18M of ARR in January
2023, and about 200 new accounts sign up each month. Billing data starts in January
2023, so trailing-12-month values are complete from January 2024, which is month 1 of the demo. Product,
support, survey, and CRM data start in January 2024.

The causal model, the same in both companies except where marked:

- Weekly active usage (node 8) is the spike's model: a lasting account level, monthly drift, a slow climb,
  and a small company-wide shock each month. Weekly active seats are drawn around it, and every
  downstream effect reads the realized share, so the measured usage is the cause.
- Onboarding (9 to 8): a new account finishes the checklist within 14 days or never. Engaged accounts
  finish more often. Finishing adds a lasting lift to usage, calibrated to +20 points at day 60.
  Guided onboarding raises the chance of finishing and reaches usage only through it. An A/B test gives
  it to 20% of new accounts from May to August 2025, and it ships to every new account in September.
- Bug reports (7): in the trap company, heavier usage files more bug reports. In the control company,
  bug reports come from product friction that usage doesn't touch.
- Satisfaction (6), surveyed each quarter: usage raises it in both companies. Bug reports lower it in the
  control company only.
- Renewal (5): satisfaction lowers the chance an account cancels at renewal. Usage lowers the share of
  seats an account cuts at renewal, a direct effect.
- Expansion (3): accounts add seats mid-term, more often when usage is high. Expansion dollars scale
  with account size.
- Success calls (10): customer success calls accounts by segment, set from seats at signup, so bigger
  accounts get more calls. Calls change nothing.
- The data break: from August 2025 the CRM sync writes every sales-assisted new deal twice in the ARR
  changes table. The subscription snapshot, where ARR comes from, has each deal once.

Every random draw is made up front with a fixed shape per account and period, so both companies use the
same numbers: accounts, deals, usage, and onboarding match row for row, and only what the trap changes
differs.
"""

import dataclasses
import datetime
import warnings

import numpy as np

K = 36  # months simulated: January 2023 (k = 0) to December 2025 (k = 35)
FIRST = 12  # January 2024: month 1 of the demo
TEST = range(28, 32)  # May to August 2025 (months 17 to 20): the guided onboarding A/B test
SHIP = 32  # September 2025 (month 21): guided onboarding ships to every new account
BREAK = 31  # August 2025 (month 20): the CRM sync starts writing sales-assisted deals twice
EPOCH = datetime.date(1970, 1, 1)
REGIONS = np.array(["North America", "Europe", "Asia Pacific", "Latin America"], dtype=object)
TICKET_TYPES = np.array(["bug", "question", "feature_request"], dtype=object)
SEGMENTS = np.array(["smb", "mid_market", "enterprise"], dtype=object)

PARAMS = {
    "base_accounts": 3250,
    "new_accounts_per_month": 200.0,
    "new_account_growth": 0.0,
    "base_seats_lognormal": [2.65, 0.75, 2, 250],
    "new_seats_lognormal": [2.3, 0.65, 2, 120],
    "price_per_seat": [240, 270, 300, 330, 360],
    "sales_assisted_acv": 5000,
    # Usage, from the spike.
    "usage_base": 0.2,
    "usage_engagement": 0.8,
    "usage_drift_ar": 0.7,
    "usage_drift_innovation": 0.35,
    "usage_drift_start": 0.5,
    "usage_trend_per_month": 0.006,
    "usage_monthly_shock": 0.02,
    "usage_weekly_noise": 0.12,
    # Onboarding.
    "onboarding_logit_jan_2024": 0.28,
    "onboarding_logit_per_month": 0.010,
    "onboarding_engagement": 0.8,
    "guided_onboarding_logit": 2.8,
    "onboarding_usage_effect_day_60": 20.0,  # points of weekly usage; the latent lift is calibrated to it
    "onboarding_historical_rate": 0.55,
    "test_share": 0.2,
    # Bug reports, from the spike.
    "trap_bug_intercept": 0.4,
    "trap_usage_on_bugs": 0.028,
    "trap_bug_friction": 0.25,
    "control_bug_rate": 1.9,
    "control_bug_friction": 0.35,
    "bug_monthly_noise": 0.15,
    "questions_per_month": 0.8,
    "feature_requests_per_month": 0.25,
    # Satisfaction, from the spike.
    "satisfaction_base": 3.2,
    "satisfaction_trend_per_quarter": 0.03,
    "usage_on_satisfaction": 0.012,
    "control_bugs_on_satisfaction": -0.15,
    "bug_center": 2.0,
    "satisfaction_account_sd": 0.2,
    "satisfaction_quarter_sd": 0.25,
    "answer_sd": 0.7,
    "responses_poisson": 4,
    # Renewal.
    "cancel_logit": -2.40,
    "satisfaction_on_cancel_logit": -0.6,
    "satisfaction_center": 3.95,
    "downgrade_chance": 0.6,
    "inactive_allowance": 0.33,
    "inactive_cut": 0.5,
    # Expansion.
    "expansion_chance": 0.045,
    "usage_on_expansion_log": 0.03,
    "expansion_usage_center": 55.0,
    "expansion_size": [0.08, 0.30],
    "expansion_max_seats": 25,
    # Segment from seats at signup. Customer success calls accounts by segment; calls change nothing.
    "segment_seats": [15, 60],
    "calls_per_month_by_segment": [0.02, 0.3, 1.2],
    "calls_account_sd": 0.3,
}


def month_start(k: int) -> datetime.date:
    return datetime.date(2023 + k // 12, k % 12 + 1, 1)


def label(k: int) -> str:
    return f"{2023 + k // 12}-{k % 12 + 1:02d}"


def epoch_day(d: datetime.date) -> int:
    return (d - EPOCH).days


DAY0 = np.array([epoch_day(month_start(k)) for k in range(K + 1)])  # each month's first day
DAYS = np.diff(DAY0)
_first_sunday = epoch_day(datetime.date(2023, 1, 8))
WEEK_END = np.arange(_first_sunday, DAY0[K], 7)  # weeks end on Sundays and belong to the month they end in
WEEK_MONTH = np.searchsorted(DAY0, WEEK_END, side="right") - 1
W = len(WEEK_END)
Q = K // 3
# Epoch day of each anniversary: [year - 2023, month - 1, day of month], days capped at 28.
ANNIV = np.zeros((5, 12, 29), dtype=np.int64)
for _y in range(5):
    for _m in range(12):
        for _d in range(1, 29):
            ANNIV[_y, _m, _d] = epoch_day(datetime.date(2023 + _y, _m + 1, _d))


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def poisson_inv(u: np.ndarray, lam: np.ndarray, kmax: int = 80) -> np.ndarray:
    """Poisson draws from uniforms, so a draw depends only on its own uniform and rate."""
    lam = np.broadcast_to(np.asarray(lam, dtype=float), u.shape)
    out = np.zeros(u.shape, dtype=np.int64)
    p = np.exp(-lam)
    c = p.copy()
    for k in range(1, kmax):
        m = u > c
        if not m.any():
            break
        out[m] = k
        p = p * lam / k
        c = c + p
    return out


def binomial_approx(z: np.ndarray, n: np.ndarray, p: np.ndarray) -> np.ndarray:
    """Binomial draws from standard normals (normal approximation, rounded and clipped)."""
    mean = n * p
    return np.clip(np.rint(mean + z * np.sqrt(mean * (1 - p))), 0, n).astype(np.int64)


def calibrate_onboarding_lift(target_points: float, p: dict = PARAMS) -> float:
    """The latent lift that adds target_points of usage at day 60, on average over new accounts."""
    rng = np.random.default_rng(12345)
    z = rng.normal(size=200_000)
    d = rng.normal(0, p["usage_drift_start"], 200_000)
    w = rng.normal(0, p["usage_weekly_noise"], 200_000)
    trend = p["usage_trend_per_month"] * (np.mean(list(TEST)) + 2 - FIRST)
    base = p["usage_base"] + p["usage_engagement"] * z + d + w + trend

    def ate(c):
        l0 = base - c * p["onboarding_historical_rate"]
        return 100 * float(np.mean(sigmoid(l0 + c) - sigmoid(l0)))

    lo, hi = 0.0, 3.0
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if ate(mid) < target_points else (lo, mid)
    return (lo + hi) / 2


ONBOARDING_LIFT = calibrate_onboarding_lift(PARAMS["onboarding_usage_effect_day_60"])


@dataclasses.dataclass
class World:
    company: str
    seed: int
    n: int
    accounts: dict  # per-account attributes
    tables: dict  # raw source tables, every row, with day and timestamp columns as epoch days and seconds
    series: dict  # monthly series by measure name, k = 0..35
    panel: dict  # account-quarter panel for the trap check
    onboarding: dict  # per new account: test arm, completion, day-60 usage and lift
    effects: dict  # average marginal effects measured on the simulated accounts
    expansion_panel: dict  # account-quarter success calls, expansion, and seats


class Streams:
    """Independent random streams, one per component, from one seed."""

    NAMES = ("arrivals", "accounts", "usage", "weeks", "expansion", "renewal", "bugs", "tickets", "calls",
             "satisfaction", "survey", "onboarding", "times")

    def __init__(self, seed: int):
        children = np.random.SeedSequence(seed).spawn(len(self.NAMES))
        for name, ss in zip(self.NAMES, children):
            setattr(self, name, np.random.default_rng(ss))


def simulate(company: str, seed: int, p: dict = PARAMS) -> World:
    assert company in ("trap", "control")
    trap = company == "trap"
    r = Streams(seed)

    # ---------- Accounts and their fixed draws ----------
    lam = p["new_accounts_per_month"] * np.exp(p["new_account_growth"] * np.arange(K))
    arrivals = r.arrivals.poisson(lam)
    n0 = p["base_accounts"]
    n = n0 + int(arrivals.sum())
    signup_k = np.concatenate([np.full(n0, -1), np.repeat(np.arange(K), arrivals)])

    ra = r.accounts
    base_created = np.sort(ra.integers(epoch_day(datetime.date(2017, 3, 1)), DAY0[0], n0))
    new_day = np.concatenate([DAY0[k] + ra.integers(0, DAYS[k], arrivals[k]) for k in range(K)])
    # No deal closes on February 29, 2024: MetricFlow's 12-month window ending February 28, 2025 would count it.
    new_day[new_day == epoch_day(datetime.date(2024, 2, 29))] -= 1
    created = np.concatenate([base_created, new_day])
    created_date = [EPOCH + datetime.timedelta(days=int(d)) for d in created]
    anniv_month = np.array([d.month - 1 for d in created_date])
    anniv_dom = np.array([min(d.day, 28) for d in created_date])
    mu_b, sd_b, lo_b, hi_b = p["base_seats_lognormal"]
    mu_n, sd_n, lo_n, hi_n = p["new_seats_lognormal"]
    seats0 = np.concatenate([
        np.clip(np.rint(np.exp(ra.normal(mu_b, sd_b, n0))), lo_b, hi_b),
        np.clip(np.rint(np.exp(ra.normal(mu_n, sd_n, n - n0))), lo_n, hi_n),
    ]).astype(np.int64)
    price = ra.choice(p["price_per_seat"], n).astype(np.int64)
    channel = np.where(seats0 * price >= p["sales_assisted_acv"], "sales", "self_serve").astype(object)
    region = REGIONS[ra.choice(len(REGIONS), n, p=[0.55, 0.28, 0.12, 0.05])]
    segment_i = np.searchsorted(p["segment_seats"], seats0, side="right")
    segment = SEGMENTS[segment_i]
    engagement = ra.normal(0, 1, n)
    friction = ra.normal(0, 1, n)
    sat_level = ra.normal(0, p["satisfaction_account_sd"], n)
    call_mult = np.exp(ra.normal(0, p["calls_account_sd"], n))

    ru = r.usage
    drift_start = ru.normal(0, p["usage_drift_start"], n)
    drift_innov = ru.normal(0, p["usage_drift_innovation"], (n, K))
    shock = ru.normal(0, p["usage_monthly_shock"], K)
    week_noise = r.weeks.normal(0, p["usage_weekly_noise"], (n, W))
    week_z = r.weeks.normal(0, 1, (n, W))
    exp_u, exp_size_u = r.expansion.random((n, K)), r.expansion.random((n, K))
    exp_day = r.expansion.integers(1, 29, (n, K))
    cancel_u, down_u = r.renewal.random((n, K)), r.renewal.random((n, K))
    bug_eps = r.bugs.normal(0, 1, (n, K))
    bug_u = r.bugs.random((n, K))
    q_u, f_u = r.tickets.random((n, K)), r.tickets.random((n, K))
    call_u = r.calls.random((n, K))
    sat_noise = r.satisfaction.normal(0, p["satisfaction_quarter_sd"], (n, Q))
    resp_u = r.survey.random((n, Q))
    answer_z = r.survey.normal(0, 1, (n, Q, 16))
    onb_u, onb_test_u = r.onboarding.random(n), r.onboarding.random(n)
    # Days from signup to finishing the checklist, 0 to 13: MetricFlow's 14-day conversion window counts the
    # signup day through day 13.
    onb_days = r.onboarding.integers(0, 14, n)

    # Onboarding for every account that signs up from January 2023.
    is_new = signup_k >= 0
    guided = np.zeros(n, dtype=bool)
    in_test = np.zeros(n, dtype=bool)
    for k in TEST:
        m = signup_k == k
        in_test[m] = True
        guided[m] = onb_test_u[m] < p["test_share"]
    guided[signup_k >= SHIP] = True
    onb_logit = (p["onboarding_logit_jan_2024"] + p["onboarding_logit_per_month"] * (signup_k - FIRST)
                 + p["onboarding_engagement"] * engagement)
    p_finish = sigmoid(onb_logit + p["guided_onboarding_logit"] * guided)
    p_finish_std = sigmoid(onb_logit)
    p_finish_guided = sigmoid(onb_logit + p["guided_onboarding_logit"])
    finished = is_new & (onb_u < p_finish)
    finished_day = np.where(finished, created + onb_days, np.iinfo(np.int64).max)
    lift = ONBOARDING_LIFT

    # ---------- State ----------
    seats = seats0.copy()
    live = signup_k < 0  # active at the start of the month
    cancel_day = np.full(n, np.iinfo(np.int64).max)
    drift = np.zeros(n)
    U = np.full((n, K), np.nan)  # realized monthly usage share, percent
    act_sum_q = np.zeros(n)
    paid_sum_q = np.zeros(n)
    B = np.full((n, K), np.nan)  # bug reports a month, for accounts active that month
    sat_true = np.full((n, Q), np.nan)
    sat_prev = (p["satisfaction_base"] + p["satisfaction_trend_per_quarter"] * (-5) + p["usage_on_satisfaction"]
                * 100 * sigmoid(p["usage_base"] + p["usage_engagement"] * engagement) + sat_level)
    day60_act = np.zeros(n)
    day60_paid = np.zeros(n)
    day60_lift = np.zeros(n)
    day60_weeks = np.zeros(n)

    rows = {t: [] for t in ("subscriptions", "arr_changes", "renewals", "activities", "seat_weeks", "tickets", "responses")}
    exp_events = []  # (account, k, arr_change, u_prev) for marginal effects
    renewal_events = []
    m_new_true, m_new_reported, m_exp, m_churn, m_up, m_renewed = (np.zeros(K) for _ in range(6))
    m_act, m_paid, m_bugs, m_calls = (np.zeros(K) for _ in range(4))
    m_arr, m_accounts, m_seats = (np.zeros(K) for _ in range(3))
    change_seq = 0
    deal_ids = np.full(n, -1)

    for k in range(K):
        new_k = signup_k == k
        present = live | new_k
        start_new = new_k | ((k == 0) & live)
        drift[start_new] = drift_start[start_new]
        cont = present & ~start_new
        drift[cont] = p["usage_drift_ar"] * drift[cont] + drift_innov[cont, k]
        latent = (p["usage_base"] + p["usage_engagement"] * engagement + drift
                  + p["usage_trend_per_month"] * (k - FIRST) + shock[k]
                  - lift * p["onboarding_historical_rate"] * is_new)
        expected_share = 100 * sigmoid(latent + lift * (finished & (finished_day < DAY0[k + 1])))

        # New deals: one ARR change each, written twice by the sync from the break on.
        idx = np.flatnonzero(new_k)
        deal_ids[idx] = 10000 + idx
        acv = seats[idx] * price[idx]
        m_new_true[k] = acv.sum()
        reps = np.where((k >= BREAK) & (channel[idx] == "sales"), 2, 1)
        m_new_reported[k] = (acv * reps).sum()
        for rep in (0, 1):
            sel = reps > rep
            cnt = int(sel.sum())
            if not cnt:
                continue
            rows["arr_changes"].append({
                "change_seq": np.arange(change_seq, change_seq + cnt), "account": idx[sel], "deal": deal_ids[idx[sel]],
                "day": created[idx[sel]], "type": np.full(cnt, "new", dtype=object), "channel": channel[idx[sel]],
                "arr_change": acv[sel], "seats_change": seats[idx[sel]],
                "synced_lag_s": r.times.integers(600, 7200, cnt) + rep * r.times.integers(60, 900, cnt),
            })
            change_seq += cnt

        # Renewals fall on each contract's anniversary.
        due = live & (((signup_k < 0) & (anniv_month == k % 12)) | ((signup_k >= 0) & (k > signup_k) & ((k - signup_k) % 12 == 0)))
        ren_day = DAY0[k] + anniv_dom - 1
        p_cancel = sigmoid(p["cancel_logit"] + p["satisfaction_on_cancel_logit"] * (sat_prev - p["satisfaction_center"]))
        cancel = due & (cancel_u[:, k] < p_cancel)
        u3 = np.nanmean(np.where(np.isnan(U[:, max(0, k - 3):k]), expected_share[:, None], U[:, max(0, k - 3):k]), axis=1) if k else expected_share
        inactive = 1 - u3 / 100
        cut_frac = np.where(down_u[:, k] < p["downgrade_chance"], p["inactive_cut"] * np.maximum(0, inactive - p["inactive_allowance"]), 0.0)
        seats_after = np.where(cancel, 0, np.maximum(1, seats - np.rint(seats * cut_frac))).astype(np.int64)
        di = np.flatnonzero(due)
        if len(di):
            before = seats[di] * price[di]
            after = seats_after[di] * price[di]
            outcome = np.where(cancel[di], "cancelled", np.where(after < before, "downgraded", "renewed")).astype(object)
            rows["renewals"].append({"account": di, "day": ren_day[di], "seats_before": seats[di], "seats_after": seats_after[di],
                                     "arr_before": before, "arr_after": after, "outcome": outcome})
            m_up[k], m_renewed[k] = before.sum(), after.sum()
            m_churn[k] = (before - after).sum()
            renewal_events.append({"account": di, "k": np.full(len(di), k), "arr_before": before, "p_cancel": p_cancel[di],
                                   "u3": u3[di], "downgrade_draw": down_u[di, k] < p["downgrade_chance"], "cancelled": cancel[di]})
        cancel_day[cancel] = ren_day[cancel]

        # Expansion: seats added mid-term, never in a renewal or signup month.
        u_prev = np.where(np.isnan(U[:, k - 1]), expected_share, U[:, k - 1]) if k else expected_share
        p_exp = np.minimum(0.5, p["expansion_chance"] * np.exp(p["usage_on_expansion_log"] * (u_prev - p["expansion_usage_center"])))
        expand = live & ~due & (exp_u[:, k] < p_exp)
        lo_s, hi_s = p["expansion_size"]
        add = np.where(expand, np.clip(np.rint(seats * (lo_s + (hi_s - lo_s) * exp_size_u[:, k])), 1, p["expansion_max_seats"]), 0).astype(np.int64)
        exp_date = DAY0[k] + exp_day[:, k] - 1
        ei = np.flatnonzero(expand)
        if len(ei):
            rows["arr_changes"].append({
                "change_seq": np.arange(change_seq, change_seq + len(ei)), "account": ei, "deal": np.full(len(ei), -1),
                "day": exp_date[ei], "type": np.full(len(ei), "expansion", dtype=object),
                "channel": np.full(len(ei), None, dtype=object), "arr_change": add[ei] * price[ei], "seats_change": add[ei],
                "synced_lag_s": r.times.integers(60, 3600, len(ei)),
            })
            change_seq += len(ei)
            m_exp[k] = (add[ei] * price[ei]).sum()
        exp_events.append({"k": k, "eligible": np.flatnonzero(live & ~due), "p_exp": p_exp[live & ~due],
                           "size": (np.clip(seats * (lo_s + (hi_s - lo_s) * exp_size_u[:, k]), 1, p["expansion_max_seats"]) * price)[live & ~due]})

        # Weekly active seats.
        act_m = np.zeros(n)
        paid_m = np.zeros(n)
        for w in np.flatnonzero(WEEK_MONTH == k):
            e = WEEK_END[w]
            on = present & (created <= e) & (cancel_day > e)
            s = seats + np.where(expand & (e >= exp_date), add, 0)
            s = np.where(due & ~cancel & (e >= ren_day), seats_after, s)
            done = finished & (finished_day <= e)
            lw = latent + week_noise[:, w]
            pw = sigmoid(lw + lift * done)
            active = binomial_approx(week_z[:, w], s, pw)
            oi = np.flatnonzero(on)
            act_m[oi] += active[oi]
            paid_m[oi] += s[oi]
            age = e - created
            d60 = on & is_new & (age >= 50) & (age <= 63)
            day60_act[d60] += active[d60]
            day60_paid[d60] += s[d60]
            day60_lift[d60] += 100 * (sigmoid(lw[d60] + lift) - sigmoid(lw[d60]))
            day60_weeks[d60] += 1
            if k >= FIRST and len(oi):
                rows["seat_weeks"].append({"account": oi, "week": np.full(len(oi), w), "paid_seats": s[oi], "active_seats": active[oi]})
        with np.errstate(invalid="ignore", divide="ignore"):
            U[:, k] = np.where(paid_m > 0, 100 * act_m / np.where(paid_m > 0, paid_m, 1), np.nan)
        act_sum_q += act_m
        paid_sum_q += paid_m
        m_act[k], m_paid[k] = act_m.sum(), paid_m.sum()

        # Share of the month each account was active, for counts.
        start = np.where(new_k, created, DAY0[k])
        end = np.minimum(np.where(cancel, cancel_day, DAY0[k + 1]), DAY0[k + 1])
        frac = np.where(present, np.clip(end - start, 0, None) / DAYS[k], 0.0)
        u_use = np.where(np.isnan(U[:, k]), expected_share, U[:, k])

        # Bug reports and other tickets.
        noise = np.exp(p["bug_monthly_noise"] * bug_eps[:, k])
        if trap:
            rate = (p["trap_bug_intercept"] + p["trap_usage_on_bugs"] * u_use) * np.exp(p["trap_bug_friction"] * friction) * noise
        else:
            rate = p["control_bug_rate"] * np.exp(p["control_bug_friction"] * friction) * noise
        bugs = poisson_inv(bug_u[:, k], rate * frac)
        B[present, k] = bugs[present]
        m_bugs[k] = bugs[present].sum()
        questions = poisson_inv(q_u[:, k], p["questions_per_month"] * frac)
        features = poisson_inv(f_u[:, k], p["feature_requests_per_month"] * frac)

        # Success calls, by segment.
        tier = np.asarray(p["calls_per_month_by_segment"])[segment_i]
        calls = np.where(present, poisson_inv(call_u[:, k], tier * call_mult * frac), 0)
        m_calls[k] = calls.sum()

        if k >= FIRST:
            for kind, counts in (("bug", bugs), ("question", questions), ("feature_request", features)):
                ti = np.repeat(np.arange(n), np.where(present, counts, 0))
                if len(ti):
                    rows["tickets"].append({"account": ti, "start": start[ti], "end": end[ti], "type": np.full(len(ti), kind, dtype=object)})
            ci = np.repeat(np.arange(n), calls)
            if len(ci):
                rows["activities"].append({"account": ci, "start": start[ci], "end": end[ci]})

        # Quarter end: true satisfaction for every account active in the quarter, and the survey.
        if k % 3 == 2:
            q = k // 3
            inq = paid_sum_q > 0
            u_q = np.where(inq, 100 * act_sum_q / np.where(inq, paid_sum_q, 1), np.nan)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                bugs_q = np.nanmean(B[:, k - 2:k + 1], axis=1)
            bug_term = 0.0 if trap else p["control_bugs_on_satisfaction"] * (bugs_q - p["bug_center"])
            ts = (p["satisfaction_base"] + p["satisfaction_trend_per_quarter"] * (q - 4) + p["usage_on_satisfaction"] * u_q
                  + bug_term + sat_level + sat_noise[:, q])
            sat_true[inq, q] = ts[inq]
            sat_prev = np.where(inq, ts, sat_prev)
            if k >= FIRST:
                surveyed = live & ((cancel_day - DAY0[k]) > 10)
                si = np.flatnonzero(surveyed)
                nresp = np.minimum(poisson_inv(resp_u[si, q], p["responses_poisson"]) + 2, np.minimum(seats[si], 16))
                mask = np.arange(16)[None, :] < nresp[:, None]
                answers = np.clip(np.rint(ts[si, None] + p["answer_sd"] * answer_z[si, q, :]), 1, 5).astype(np.int64)
                ri = np.repeat(si, nresp)
                last = np.minimum(cancel_day[ri], DAY0[k + 1]) - DAY0[k]
                rows["responses"].append({"account": ri, "answer": answers[mask], "last_day": last, "first": np.full(len(ri), DAY0[k]),
                                          "quarter": np.full(len(ri), q)})
            act_sum_q[:] = 0
            paid_sum_q[:] = 0

        # Month end.
        seats = np.where(expand, seats + add, seats)
        seats = np.where(due, np.where(cancel, seats, seats_after), seats)
        live = present & ~cancel
        li = np.flatnonzero(live)
        # Term end: the next anniversary after this month.
        year = k // 12 + (anniv_month[li] <= k % 12)
        rows["subscriptions"].append({"account": li, "k": np.full(len(li), k), "paid_seats": seats[li], "price_per_seat": price[li],
                                      "arr": seats[li] * price[li], "term_end": ANNIV[year, anniv_month[li], anniv_dom[li]]})
        m_arr[k] = (seats[li] * price[li]).sum()
        m_accounts[k] = len(li)
        m_seats[k] = seats[li].sum()

    tables = {t: _concat(v) for t, v in rows.items()}
    _stamp_times(tables, r.times)
    tables["accounts"] = {"account": np.arange(n), "created": created, "region": region, "channel": channel, "segment": segment}
    ni = np.flatnonzero(is_new)
    fi = np.flatnonzero(finished)
    signup_ts = np.zeros(n, dtype=np.int64)
    signup_ts[ni] = created[ni] * 86400 + r.times.integers(8 * 3600, 20 * 3600, len(ni))
    done_ts = np.where(onb_days[fi] == 0, signup_ts[fi] + r.times.integers(900, 3 * 3600, len(fi)),
                       finished_day[fi] * 86400 + r.times.integers(8 * 3600, 22 * 3600, len(fi)))
    tables["events"] = {
        "account": np.concatenate([ni, fi]),
        "type": np.array(["signup"] * len(ni) + ["checklist_done"] * len(fi), dtype=object),
        "ts": np.concatenate([signup_ts[ni], done_ts]),
        "flow": np.array([("guided" if guided[i] else "standard") for i in ni] + [None] * int(finished.sum()), dtype=object),
    }
    ti = np.flatnonzero(in_test)
    tables["assignments"] = {"account": ti, "ts": tables["events"]["ts"][np.searchsorted(ni, ti)],
                             "variant": np.where(guided[ti], "guided", "standard").astype(object)}

    # Monthly series, k = 0..35.
    signups = np.bincount(signup_k[is_new], minlength=K).astype(float)
    finished_k = np.bincount(signup_k[finished], minlength=K).astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        series = {
            "arr": m_arr,
            "new_arr": m_new_reported,
            "new_arr_true": m_new_true,
            "expansion_arr": m_exp,
            "churned_arr": m_churn,
            "arr_up_for_renewal": m_up,
            "renewed_arr": m_renewed,
            "renewal_rate": 100 * m_renewed / m_up,
            "weekly_active_seat_share": 100 * m_act / m_paid,
            "bug_reports": m_bugs,
            "active_accounts": m_accounts,
            "bug_reports_per_account": m_bugs / m_accounts,
            "signups": signups,
            "onboarding_completion_14d": 100 * finished_k / signups,
            "billed_seats": m_seats,
            "success_calls": m_calls,
            "success_calls_per_account": m_calls / m_accounts,
        }

    # Account-quarter panel, quarters with survey answers (2024 on).
    resp = tables["responses"]
    pts = np.zeros((n, Q))
    cnt = np.zeros((n, Q))
    np.add.at(pts, (resp["account"], resp["quarter"]), resp["answer"])
    np.add.at(cnt, (resp["account"], resp["quarter"]), 1)
    sw = tables["seat_weeks"]
    qa = np.zeros((n, Q))
    qp = np.zeros((n, Q))
    np.add.at(qa, (sw["account"], WEEK_MONTH[sw["week"]] // 3), sw["active_seats"])
    np.add.at(qp, (sw["account"], WEEK_MONTH[sw["week"]] // 3), sw["paid_seats"])
    ai, qi = np.nonzero(cnt)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        bq = np.nanmean(B.reshape(n, Q, 3)[ai, qi], axis=1)
    panel = {"account": ai, "quarter": qi, "satisfaction": pts[ai, qi] / cnt[ai, qi],
             "bug_reports": bq, "usage": 100 * qa[ai, qi] / qp[ai, qi], "seats": seats0[ai]}

    onboarding = {
        "account": ni, "signup_k": signup_k[ni], "in_test": in_test[ni], "guided": guided[ni], "finished": finished[ni],
        "p_finish_standard": p_finish_std[ni], "p_finish_guided": p_finish_guided[ni],
        "day60_usage": np.where(day60_paid[ni] > 0, 100 * day60_act[ni] / np.maximum(day60_paid[ni], 1), np.nan),
        "day60_lift": np.where(day60_weeks[ni] > 0, day60_lift[ni] / np.maximum(day60_weeks[ni], 1), np.nan),
    }

    effects = _marginal_effects(p, renewal_events, exp_events)
    expansion_panel = _expansion_panel(tables, n, seats0)
    accounts = {"signup_k": signup_k, "seats0": seats0, "segment": segment, "price": price, "channel": channel, "deal": deal_ids,
                "engagement": engagement, "guided": guided, "in_test": in_test, "finished": finished}
    return World(company, seed, n, accounts, tables, series, panel, onboarding, effects, expansion_panel)


def _concat(parts: list[dict]) -> dict:
    if not parts:
        return {}
    return {c: np.concatenate([p[c] for p in parts]) for c in parts[0]}


def _stamp_times(t: dict, rng: np.random.Generator) -> None:
    """Timestamps for rows that only carry an active window, drawn from a stream nothing else uses."""
    for name in ("tickets", "activities"):
        v = t[name]
        span = np.maximum(v["end"] - v["start"], 1)
        day = v["start"] + np.floor(rng.random(len(span)) * span).astype(np.int64)
        v["ts"] = day * 86400 + rng.integers(7 * 3600, 21 * 3600, len(span))
    v = t["responses"]
    span = np.maximum(np.minimum(v["last_day"], 28) - 1, 1)
    v["ts"] = (v["first"] + np.floor(rng.random(len(span)) * span).astype(np.int64)) * 86400 + rng.integers(8 * 3600, 22 * 3600, len(span))
    c = t["arr_changes"]
    order = np.argsort(c["day"] * 86400 + c["synced_lag_s"], kind="stable")
    for col in c:
        c[col] = c[col][order]
    c["synced_ts"] = c["day"] * 86400 + c["synced_lag_s"]


def _marginal_effects(p: dict, renewal_events: list, exp_events: list) -> dict:
    """Average marginal effects over the simulated renewals and accounts, in each measure's units."""
    ev = {c: np.concatenate([e[c] for e in renewal_events]) for c in renewal_events[0]}
    keep = ev["k"] >= FIRST
    w = ev["arr_before"][keep]
    pc = ev["p_cancel"][keep]
    # Renewal points per satisfaction point: ARR-weighted change in the chance of keeping the ARR.
    d_sat = -p["satisfaction_on_cancel_logit"] * pc * (1 - pc)
    sat_on_renewal = 100 * float(np.sum(w * d_sat) / np.sum(w))
    # Renewal points per 10 usage points, direct: fewer seats cut by accounts that renew.
    inactive = 1 - ev["u3"][keep] / 100
    cutting = ev["downgrade_draw"][keep] & (inactive > p["inactive_allowance"]) & ~ev["cancelled"][keep]
    d_use = np.where(cutting, p["inactive_cut"] * 0.10, 0.0)  # 10 points less inactive, less cut
    usage_on_renewal = 100 * float(np.sum(w * d_use) / np.sum(w))
    # Expansion: the chance of adding seats is log-linear in usage, so 10 points multiply it.
    rate = float(np.exp(10 * p["usage_on_expansion_log"]) - 1)
    exp_k = [e for e in exp_events if e["k"] >= FIRST]
    dollars = sum(float(np.sum(e["p_exp"] * e["size"])) for e in exp_k) / max(1, sum(len(e["eligible"]) for e in exp_k))
    return {
        "satisfaction_on_renewal_pts_per_point": round(sat_on_renewal, 2),
        "usage_on_renewal_direct_pts_per_10": round(usage_on_renewal, 2),
        "usage_on_expansion_pct_per_10": round(100 * rate, 1),
        "usage_on_expansion_usd_per_account_month_per_10": round(dollars * rate, 2),
    }


def _expansion_panel(t: dict, n: int, seats0: np.ndarray) -> dict:
    """Account-quarter success calls, expansion dollars, and billed seats, 2024 on."""
    sub = t["subscriptions"]
    m = sub["k"] >= FIRST
    acct, q = sub["account"][m], sub["k"][m] // 3
    key = acct * Q + q
    seats = np.zeros(n * Q)
    np.maximum.at(seats, key, sub["paid_seats"][m])
    present = np.zeros(n * Q, dtype=bool)
    present[key] = True
    calls = np.zeros(n * Q)
    a = t["activities"]
    np.add.at(calls, a["account"] * Q + (np.searchsorted(DAY0, a["ts"] // 86400, side="right") - 1) // 3, 1)
    exp = np.zeros(n * Q)
    c = t["arr_changes"]
    e = (c["type"] == "expansion") & (c["day"] >= DAY0[FIRST])
    np.add.at(exp, c["account"][e] * Q + (np.searchsorted(DAY0, c["day"][e], side="right") - 1) // 3, c["arr_change"][e])
    idx = np.flatnonzero(present)
    return {"account": idx // Q, "quarter": idx % Q, "calls": calls[idx], "expansion": exp[idx], "seats": seats[idx]}
