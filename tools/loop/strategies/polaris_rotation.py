"""Polaris's published ETF rotation: Matt Erickson, senior and tactical ETF portfolio manager at Polaris Greystone
Financial Group, "Building a better tactical portfolio" (Seeking Alpha 4079932, 2017)."""
from __future__ import annotations

from .base import apply_filters, cap_gross, month_ends, ret_over, top_k

ID = "polaris_rotation"
LIBRARY_ID = "ERICKSON2017-ROTATION"
UNIVERSE = ("SPY", "EFA", "TLT", "SHY")
PARAMS = {"lookback_months": 3, "top_k": 3}
GRID = {"lookback_months": [1, 3, 6, 12], "top_k": [2, 3]}
RULES = ("At each month's last close, rank US stocks (SPY), developed markets abroad (EFA), 20+ year Treasuries (TLT) and "
         "1-3 year Treasuries (SHY) by their return over the last {lookback_months} months and hold the best {top_k} in "
         "equal weights. Trade only when the list changes. Deviation from the source: SPY stands in for the Russell 3000 "
         "fund (IWV), which the repository has no prices for.")


def targets(closes, days, p, filters=()):
    me = month_ends(days)
    n, k = 21 * int(p["lookback_months"]), int(p["top_k"])
    out, last = [], None
    for i in range(len(days)):
        sc = {s: ret_over(closes[s], i, n) for s in UNIVERSE} if me[i] else {}
        if not me[i] or None in sc.values():
            out.append(None)
            continue
        w = apply_filters({s: 1.0 / k for s in top_k(sc, k)}, closes, days, i, filters)
        if last is not None and set(w) == last:
            out.append(None)
            continue
        last = set(w)
        out.append(cap_gross(w))
    return out
