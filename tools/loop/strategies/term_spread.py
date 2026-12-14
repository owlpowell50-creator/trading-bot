"""Bond duration timing on the yield-curve slope: long Treasuries when the curve is steep (term premium;
Campbell & Shiller 1991)."""
from __future__ import annotations

from .base import apply_filters, cap_gross, month_ends

ID = "term_spread"
LIBRARY_ID = "TERM-SPREAD-BONDS"
UNIVERSE = ("TLT", "IEF", "SHY")
SIGNALS = ("^TNX", "^IRX")
PARAMS = {"window_months": 60, "bond": 0}
GRID = {"window_months": [24, 36, 60, 120], "bond": [0, 1]}
BONDS = {0: "TLT", 1: "IEF"}
RULES = ("At each month's last close: slope = 10-year yield (^TNX) minus 3-month yield (^IRX). If the slope is above "
         "its median over the last {window_months} months, hold the long bond ETF (bond 0: TLT, 1: IEF); otherwise "
         "hold SHY. Benchmark remains SPY (the repository's bar); the bond comparison is in the report.")


def targets(closes, days, p, filters=()):
    me = month_ends(days)
    t, b = closes["^TNX"], closes["^IRX"]
    hist, out = [], []
    for i in range(len(days)):
        if not me[i]:
            out.append(None)
            continue
        if t[i] is None or b[i] is None:
            out.append(None)
            continue
        hist.append(t[i] - b[i])
        w = hist[-int(p["window_months"]):]
        if len(w) < min(24, int(p["window_months"])):
            out.append({"SHY": 1.0})
            continue
        med = sorted(w)[len(w) // 2]
        wt = {BONDS[int(p["bond"])]: 1.0} if hist[-1] > med else {"SHY": 1.0}
        out.append(cap_gross(apply_filters(wt, closes, days, i, filters)))
    return out
