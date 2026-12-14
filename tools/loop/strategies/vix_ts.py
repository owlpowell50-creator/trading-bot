"""Equity timing on the VIX term structure: hold SPY while 1-month implied volatility is below 3-month implied
volatility (contango), cash when the curve inverts (practitioner rule; related evidence in Johnson 2017)."""
from __future__ import annotations

from .base import apply_filters, cap_gross

ID = "vix_ts"
LIBRARY_ID = "J2017-VIXTS-TIMING"
UNIVERSE = ("SPY",)
SIGNALS = ("^VIX", "^VIX3M")
PARAMS = {"threshold": 1.0, "smooth_days": 1}
GRID = {"threshold": [0.9, 0.95, 1.0, 1.05], "smooth_days": [1, 5, 10]}
RULES = ("Every day at the close: ratio = VIX / VIX3M, averaged over the last {smooth_days} days. Hold SPY while the "
         "ratio is below {threshold}; otherwise cash (BIL). VIX and VIX3M are index levels known at the close.")


def targets(closes, days, p, filters=()):
    v, v3 = closes["^VIX"], closes["^VIX3M"]
    n = int(p["smooth_days"])
    out = []
    for i in range(len(days)):
        xs = [v[k] / v3[k] for k in range(i - n + 1, i + 1) if k >= 0 and v[k] and v3[k]]
        if len(xs) < n:
            out.append(None)
            continue
        w = {"SPY": 1.0} if sum(xs) / n < float(p["threshold"]) else {}
        out.append(cap_gross(apply_filters(w, closes, days, i, filters)))
    return out
