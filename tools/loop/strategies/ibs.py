"""Internal bar strength on SPY: buy when SPY closes near the day's low, sell when it closes near the high (KS 151
section 4.4 ETF mean reversion; Quantpedia/practitioner IBS rule)."""
from __future__ import annotations

from .base import apply_filters, cap_gross

ID = "ibs"
LIBRARY_ID = "KS2018-4.4-IBS"
UNIVERSE = ("SPY",)
SIGNALS = ("SPY.high", "SPY.low", "SPY.close")
PARAMS = {"buy_below": 0.2, "sell_above": 0.8}
GRID = {"buy_below": [0.1, 0.2, 0.3], "sell_above": [0.5, 0.7, 0.8, 0.9]}
RULES = ("Every day at the close: IBS = (close - low) / (high - low) of SPY's day (adjusted, from data/loop/prices.csv). "
         "Buy SPY (100%) at the close when IBS is below {buy_below}; sell at the close when IBS is above {sell_above}; "
         "cash (BIL) otherwise. Trades at the closing price (a market-on-close order).")


def targets(closes, days, p, filters=()):
    hi, lo, cl = closes["SPY.high"], closes["SPY.low"], closes["SPY.close"]
    want, held, out = False, False, []
    for i in range(len(days)):
        if None in (hi[i], lo[i], cl[i]) or hi[i] <= lo[i]:
            out.append(None)
            continue
        x = (cl[i] - lo[i]) / (hi[i] - lo[i])
        if not want and x < float(p["buy_below"]):
            want = True
        elif want and x > float(p["sell_above"]):
            want = False
        now = want and bool(apply_filters({"SPY": 1.0}, closes, days, i, filters))
        if now == held:
            out.append(None)
            continue
        held = now
        out.append(cap_gross({"SPY": 1.0} if now else {}))
    return out
