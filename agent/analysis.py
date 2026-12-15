"""Driver tests on an account panel: one row per account and period, built from metrics grouped by account.

The methods are the spike's, generalized to any metrics: correlation, partial correlation, and regression with
standard errors clustered by account. within compares each row with the others in its group, either the same
account (fixed effects) or an account attribute such as segment. lag takes the predictor and controls from earlier
periods. A lagged analysis within account also reports how the predictor's own value in the outcome's period moves
with the lagged design, which says how an effect inside the period reads in the lagged one. Each result names the research method it supports, which sets its rung: code, not the agent, decides it.
"""

import math

import numpy as np

import formula as F


def method_label(method: str, controls: list[str], within: str) -> str:
    """The research method an analysis supports, in the spec's method table."""
    if method == "correlation":
        return "Correlation"
    if method == "partial_correlation":
        return "Partial correlation"
    if controls or within == "account":
        return "Regression with controls"
    if within != "none":
        return "Comparison within groups"
    return "Correlation"


def step(period: str, grain: str, k: int) -> str:
    return F.shift(period, k * (3 if grain == "quarter" else 1))


def assemble(spec: dict, data: dict, grains: dict, dims: dict) -> tuple[dict, dict]:
    """The panel for an analysis. data[name] is {(account, YYYY-MM): value} at the metric's own grain, a quarter at its
    last month. Variables in spec["account_level"] become one value per account, the mean over its periods. A monthly
    metric in a quarterly panel is averaged over the quarter's months. Returns columns and a description."""
    y, x, controls = spec["outcome"], spec["predictor"], list(spec.get("controls") or [])
    acct_level = set(spec.get("account_level") or [])
    names = [y, x] + controls
    timed = [n for n in names if n not in acct_level]
    if y in acct_level:
        raise ValueError("The outcome must vary over time; only a predictor or control can be account-level.")
    grain = "quarter" if any(grains[n] == "quarter" for n in timed) else "month"

    def at_grain(n):
        if grains[n] == grain:
            return data[n]
        sums: dict = {}
        for (a, p), v in data[n].items():
            if v is not None:
                key = (a, F.shift(p[:5] + f"{(int(p[5:7]) - 1) // 3 * 3 + 3:02d}", 0))
                s = sums.setdefault(key, [0.0, 0])
                s[0] += v
                s[1] += 1
        return {k: s[0] / s[1] for k, s in sums.items()}

    series = {n: at_grain(n) for n in timed}
    per_acct = {}
    for n in acct_level:
        acc: dict = {}
        for (a, _), v in data[n].items():
            if v is not None:
                acc.setdefault(a, []).append(v)
        per_acct[n] = {a: sum(vs) / len(vs) for a, vs in acc.items()}
    lag = int(spec.get("lag") or 0)
    rows = {k: [] for k in ["account", "period", *names]}
    rows["predictor_now"] = []  # the predictor in the outcome's own period, when the analysis lags it
    dropped: dict[str, list] = {}  # variable -> outcome values of the rows left out because it was missing
    begins = {n: min((p for (_, p) in series[n]), default=None) for n in timed}
    early: dict[str, int] = {}  # variable -> rows left out because they fall before its data begin
    for (a, p), yv in series[y].items():
        if yv is None or (isinstance(yv, float) and math.isnan(yv)):
            continue
        vals = {y: yv}
        for n in names[1:]:
            if n in acct_level:
                vals[n] = per_acct[n].get(a)
            else:
                vals[n] = series[n].get((a, step(p, grain, -lag)))
        missing = [n for n, v in vals.items() if v is None or (isinstance(v, float) and math.isnan(v))]
        if missing:
            n = missing[0]
            if n in begins and begins[n] and step(p, grain, -lag if n != y else 0) < begins[n]:
                early[n] = early.get(n, 0) + 1
            else:
                dropped.setdefault(n, []).append(float(yv))
            continue
        rows["account"].append(a)
        rows["period"].append(p)
        for n in names:
            rows[n].append(float(vals[n]))
        now = series[x].get((a, p)) if lag and x not in acct_level else None
        rows["predictor_now"].append(math.nan if now is None else float(now))
    within = spec.get("within") or "none"
    if within not in ("none", "account"):
        rows["group"] = [str(dims.get(a, {}).get(within)) for a in rows["account"]]
        keep = [i for i, g in enumerate(rows["group"]) if g != "None"]
        rows = {k: [v[i] for i in keep] for k, v in rows.items()}
    cols = {k: np.array(v) for k, v in rows.items()}
    periods = sorted(set(rows["period"]))
    info = {"grain": grain, "rows": len(rows["period"]), "accounts": len(set(rows["account"])),
            "periods": f"{periods[0]} to {periods[-1]}" if periods else "none", "n_periods": len(periods),
            "outcome_mean": float(np.mean(rows[y])) if rows[y] else None,
            "dropped": {n: {"rows": len(v), "outcome_mean": float(np.mean(v))} for n, v in dropped.items()},
            "begins": {n: begins[n] for n in early}}
    return cols, info


def run(spec: dict, cols: dict, info: dict) -> dict:
    """One method on an assembled panel. Returns the estimate, its 95% interval, and the method it supports."""
    method, y_name, x_name = spec["method"], spec["outcome"], spec["predictor"]
    controls = list(spec.get("controls") or [])
    within = spec.get("within") or "none"
    if method == "correlation" and (controls or within != "none"):
        raise ValueError("A correlation takes no controls and no within. Use partial_correlation or regression.")
    if method == "partial_correlation" and not controls and within == "none":
        raise ValueError("A partial correlation holds something fixed: give controls or within.")
    n = len(cols[y_name])
    if n < 30:
        raise ValueError(f"Only {n} rows have every variable; that's too few to analyze.")
    names = [y_name, x_name] + controls
    v = {k: cols[k].astype(float).copy() for k in names}
    groups = 0
    if within != "none":
        key = cols["account"] if within == "account" else cols["group"]
        _, inv = np.unique(key, return_inverse=True)
        groups = int(inv.max()) + 1
        for k in names:
            means = np.bincount(inv, v[k]) / np.bincount(inv)
            v[k] = v[k] - means[inv]
    y, x = v[y_name], v[x_name]
    if np.std(x) == 0:
        raise ValueError(f"{x_name} doesn't vary once the analysis holds {within} fixed.")
    z = np.column_stack([np.ones(n)] + [v[c] for c in controls]) if within == "none" else (
        np.column_stack([v[c] for c in controls]) if controls else np.zeros((n, 0)))
    label = method_label(method, controls, within)
    out = {"method": label, "rows": n, "accounts": info["accounts"], "grain": info["grain"], "periods": info["periods"],
           "groups_held": groups, "outcome_mean": info["outcome_mean"], "dropped": info["dropped"], "begins": info["begins"]}
    if method in ("correlation", "partial_correlation"):
        rx = x - z @ np.linalg.lstsq(z, x, rcond=None)[0] if z.shape[1] else x
        ry = y - z @ np.linalg.lstsq(z, y, rcond=None)[0] if z.shape[1] else y
        r = float(np.corrcoef(rx, ry)[0, 1])
        dof = n - len(controls) - groups - 3
        half = 1.96 / math.sqrt(max(dof, 1))
        lo, hi = math.tanh(math.atanh(r) - half), math.tanh(math.atanh(r) + half)
        out.update({"statistic": "r" if method == "correlation" else "partial r", "estimate": r, "low": lo, "high": hi})
        return out
    X = np.column_stack([x, z])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    bread = np.linalg.pinv(X.T @ X)
    _, cl = np.unique(cols["account"], return_inverse=True)
    G = int(cl.max()) + 1
    meat = np.zeros((X.shape[1], X.shape[1]))
    scores = X * resid[:, None]
    for g_sum in np.add.reduceat(scores[np.argsort(cl, kind="stable")], np.r_[0, np.cumsum(np.bincount(cl))[:-1]]):
        meat += np.outer(g_sum, g_sum)
    adj = G / (G - 1) * (n - 1) / max(n - X.shape[1] - groups, 1)
    se = float(np.sqrt(np.diag(adj * bread @ meat @ bread))[0])
    b = float(beta[0])
    sd = float(np.std(cols[x_name]))
    out.update({"statistic": "coefficient", "estimate": b, "low": b - 1.96 * se, "high": b + 1.96 * se,
                "per_sd": b * sd, "sd": sd})
    return out


def same_period_slope(spec: dict, cols: dict) -> float | None:
    """In a lagged analysis within account: the slope of the predictor's value in the outcome's own period on the lagged
    predictor, holding the same controls, on the rows that have it. An effect inside the period reads in the lagged
    analysis as about this times its size: demeaning each account's short run of periods makes consecutive values
    of the predictor move apart, so the slope is often negative."""
    if not spec.get("lag") or (spec.get("within") or "none") != "account" or spec["predictor"] in (spec.get("account_level") or []):
        return None
    now = cols.get("predictor_now")
    if now is None:
        return None
    keep = ~np.isnan(now)
    if keep.sum() < 30:
        return None
    controls = list(spec.get("controls") or [])
    _, inv = np.unique(cols["account"][keep], return_inverse=True)

    def demean(v):
        v = v[keep].astype(float)
        return v - (np.bincount(inv, v) / np.bincount(inv))[inv]

    X = np.column_stack([demean(cols[spec["predictor"]])] + [demean(cols[c]) for c in controls])
    if np.std(X[:, 0]) == 0:
        return None
    return float(np.linalg.lstsq(X, demean(now), rcond=None)[0][0])


def describe(spec: dict, res: dict) -> str:
    """The result as the agent reads it."""
    held = []
    if spec.get("controls"):
        held.append("controls " + ", ".join(spec["controls"]))
    if (spec.get("within") or "none") != "none":
        held.append(f"within {spec['within']} ({res['groups_held']} groups)")
    if spec.get("lag"):
        held.append(f"predictor and controls lagged {spec['lag']} {res['grain']}(s)")
    if spec.get("account_level"):
        held.append("one value per account for " + ", ".join(spec["account_level"]))
    est = res["estimate"]
    if res["statistic"] == "coefficient":
        stat = (f"coefficient on {spec['predictor']} {est:+.4g} {spec['outcome']} units per unit (95% CI {res['low']:+.4g} to "
                f"{res['high']:+.4g}), or {res['per_sd']:+.4g} per standard deviation of {spec['predictor']} ({res['sd']:.4g})")
    else:
        stat = f"{res['statistic']} = {est:+.3f} (95% CI {res['low']:+.3f} to {res['high']:+.3f})"
    left = [f"{d['rows']:,} with no {n}{' in the earlier period' if spec.get('lag') and n not in (spec.get('account_level') or []) else ''} "
            f"({spec['outcome']} averages {d['outcome_mean']:.4g} there)" for n, d in (res.get("dropped") or {}).items()
            if d["rows"] >= 0.02 * res["rows"]]
    note = (f" Left out account-{res['grain']}s that have {spec['outcome']}: " + "; ".join(left)
            + f". It averages {res['outcome_mean']:.4g} in the rows analyzed.") if left else ""
    starts = "".join(f" {n}'s data begin in {b}, so earlier periods aren't in the panel." for n, b in (res.get("begins") or {}).items())
    sp = res.get("same_period_slope")
    timing = (f" Within account, {spec['predictor']} in the outcome's own {res['grain']} moves {sp:+.3g} per unit of its lagged "
              f"value, holding the same controls, so an effect of {spec['predictor']} inside the same {res['grain']} reads here "
              f"as about {sp:+.3g} times its size{', with the opposite sign' if sp < 0 else ''}.") if sp is not None else ""
    return (f"{stat}. n = {res['rows']:,} account-{res['grain']}s, {res['accounts']:,} accounts, {res['periods']}"
            + (f"; {'; '.join(held)}" if held else "") + f". Supports the method: {res['method']}.{timing}{starts}{note}")


def experiment(rows: list[tuple[bool, float, float]], spec: dict, info: dict) -> dict:
    """A randomized experiment's readout, one row per assigned account: (treated, predictor, outcome). Returns the
    difference by arm on the outcome and on the predictor (intent to treat), and their ratio: the outcome's change per
    unit of the predictor, which the random assignment identifies when assignment reaches the outcome only through the
    predictor. The ratio's 95% interval comes from the delta method, with the covariance of the two differences."""
    if len(rows) < 30:
        raise ValueError(f"Only {len(rows)} assigned accounts have both the predictor and the outcome; that's too few to read.")
    z = np.array([r[0] for r in rows], dtype=bool)
    d = np.array([r[1] for r in rows], dtype=float)
    y = np.array([r[2] for r in rows], dtype=float)
    if z.sum() < 10 or (~z).sum() < 10:
        raise ValueError(f"The arms hold {int(z.sum())} treated and {int((~z).sum())} other accounts; each needs at least 10.")

    def diff(v):
        return float(v[z].mean() - v[~z].mean()), float(v[z].var(ddof=1) / z.sum() + v[~z].var(ddof=1) / (~z).sum())

    iy, vy = diff(y)
    idd, vd = diff(d)
    cov = float(np.cov(y[z], d[z])[0, 1] / z.sum() + np.cov(y[~z], d[~z])[0, 1] / (~z).sum())
    first_z = idd / math.sqrt(vd) if vd > 0 else 0.0
    if abs(first_z) < 3:
        raise ValueError(f"Assignment moves {spec['predictor']} by only {idd:+.4g} (z {first_z:+.2f}), too little to read its effect "
                         f"on {spec['outcome']}: the ratio would be unstable.")
    ratio = iy / idd
    se = math.sqrt(max(vy - 2 * ratio * cov + ratio ** 2 * vd, 0.0)) / abs(idd)
    return {"method": "Randomized experiment", "statistic": "effect per unit", "estimate": ratio, "low": ratio - 1.96 * se,
            "high": ratio + 1.96 * se, "itt_outcome": iy, "itt_outcome_low": iy - 1.96 * math.sqrt(vy),
            "itt_outcome_high": iy + 1.96 * math.sqrt(vy), "itt_predictor": idd, "first_stage_z": first_z,
            "treated": int(z.sum()), "rows": len(rows), "accounts": len(rows), "grain": "account", "periods": info["periods"],
            "groups_held": 0, "outcome_mean": float(y[~z].mean()), "dropped": info["dropped"], "begins": {},
            "sample": f"{len(rows):,} accounts assigned {info['periods']}, {int(z.sum()):,} of them to {spec['treatment']}"}


def describe_experiment(spec: dict, res: dict) -> str:
    """An experiment's readout as the agent reads it."""
    lost = "; ".join(f"{n:,} {arm} accounts" for arm, n in res["dropped"].items() if n)
    return (f"{spec['experiment']}, {spec['treatment']} against the rest. {spec['outcome']} {spec['months_after']} month(s) after "
            f"assignment: {res['itt_outcome']:+.4g} by arm (95% CI {res['itt_outcome_low']:+.4g} to {res['itt_outcome_high']:+.4g}); "
            f"{spec['outcome']} averages {res['outcome_mean']:.4g} in the other arm. {spec['predictor']} in the months from "
            f"assignment: {res['itt_predictor']:+.4g} by arm (z {res['first_stage_z']:+.1f}). Ratio, {spec['outcome']} per unit of "
            f"{spec['predictor']}: {res['estimate']:+.4g} (95% CI {res['low']:+.4g} to {res['high']:+.4g}). n = {res['sample']}."
            + (f" Left out for a missing value: {lost}." if lost else "") + f" Supports the method: {res['method']}.")
