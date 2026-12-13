"""The unusual-move rule from SPEC.md (Pace and unusual moves), the same rule as movesOf in
web/src/model/model.js.

A month is marked when its change sits more than three times the usual spread from the median change
of all earlier months. The spread is the median absolute deviation, scaled by 1.4826 to match a
standard deviation. The rule needs 12 earlier changes, so with month 1 as the first month the first
month it checks is month 14.
"""

import numpy as np

SCALE = 1.4826
FIRST_CHECKED = 14


def marks(values: list[float] | np.ndarray) -> list[dict]:
    """Marks for a monthly series whose first value is month 1. Returns one dict per marked month."""
    v = np.asarray(values, dtype=float)
    d = {m: v[m - 1] - v[m - 2] for m in range(2, len(v) + 1)}
    out = []
    for t in range(FIRST_CHECKED, len(v) + 1):
        past = np.array([d[m] for m in range(2, t)])
        med = float(np.median(past))
        spread = SCALE * float(np.median(np.abs(past - med)))
        if abs(d[t] - med) > 3 * spread:
            out.append({"month": t, "change": float(d[t]), "median": med, "spread": spread, "up": bool(d[t] > med)})
    return out
