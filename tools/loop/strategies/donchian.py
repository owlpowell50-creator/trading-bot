"""Channel breakout across asset classes (Donchian channel; KS 151 section 3.15), risk-weighted, long or cash."""
from __future__ import annotations

from .base import apply_filters, cap_gross, highest, lowest, vol

ID = "donchian"
LIBRARY_ID = "KS2018-3.15-CHANNEL"
UNIVERSE = ("SPY", "EFA", "IEF", "TLT", "GLD", "DBC", "VNQ")
PARAMS = {"entry_days": 100, "exit_days": 50}
GRID = {"entry_days": [20, 55, 100, 200], "exit_days": [10, 20, 50]}
RULES = ("Every day at the close, for each of SPY, EFA, IEF, TLT, GLD, DBC and VNQ: buy when the close is above the "
         "highest close of the previous {entry_days} days; sell when it is below the lowest close of the previous "
         "{exit_days} days. Each ETF's slot is the inverse of its 63-day volatility, scaled so that all seven slots "
         "add up to 100% (equal risk per slot); an ETF without a signal leaves its slot in cash (BIL). Weights are reset only on a day "
         "a signal changes. "
         "Deviation from the source: KS 3.15 describes the channel rule for a single stock; here it runs on seven ETFs.")


def targets(closes, days, p, filters=()):
    held = {s: False for s in UNIVERSE}
    out = []
    for i in range(len(days)):
        before = dict(held)
        for s in UNIVERSE:
            c = closes[s][i]
            hi, lo = highest(closes[s], i, int(p["entry_days"])), lowest(closes[s], i, int(p["exit_days"]))
            if c is None or hi is None or lo is None:
                continue
            if c > hi:
                held[s] = True
            elif c < lo:
                held[s] = False
        if held == before:
            out.append(None)                   # no signal changed: keep the holdings (they drift with prices)
            continue
        inv = {}
        for s in UNIVERSE:
            v = vol(closes[s], i, 63)
            if v:
                inv[s] = 1.0 / v
        tot = sum(inv.values())
        w = {s: x / tot for s, x in inv.items() if held[s]} if tot else {}
        out.append(cap_gross(apply_filters(w, closes, days, i, filters)))
    return out
