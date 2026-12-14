"""Volatility-managed US stock market exposure (Moreira & Muir 2017), without leverage."""
from __future__ import annotations

from .base import apply_filters, month_ends, vol

ID = "volmanaged"
LIBRARY_ID = "MM2017-VOLMAN"
UNIVERSE = ("SPY",)
PARAMS = {"var_days": 21, "target_vol": 0.15}
GRID = {"var_days": [10, 21, 42, 63], "target_vol": [0.10, 0.12, 0.15, 0.18, 0.20]}
RULES = ("At each month's last close, measure SPY's realised volatility over the last {var_days} trading days and hold "
         "SPY at weight {target_vol} / that volatility, at most 100% (no leverage); the rest is in cash (BIL). "
         "Deviation from the paper: the paper scales by the inverse of last month's realised variance with a constant c "
         "chosen over the full sample (which uses the future) and allows leverage; here the target volatility is a "
         "fixed number chosen in advance or by the walk-forward on past years only, and the weight is capped at 100%.")


def targets(closes, days, p, filters=()):
    me = month_ends(days)
    out = []
    for i in range(len(days)):
        if not me[i]:
            out.append(None)
            continue
        v = vol(closes["SPY"], i, int(p["var_days"]))
        w = {} if not v else {"SPY": min(1.0, float(p["target_vol"]) / v)}
        out.append(apply_filters(w, closes, days, i, filters))
    return out
