"""Short-term reversal when liquidity is scarce: buy SPY after a sharp weekly fall while the VIX is above its
one-year average (Nagel 2012: reversal profits rise with the VIX; KS 151 section 3.9 short-term reversal)."""
from __future__ import annotations

from .base import apply_filters, cap_gross, ret_over, sma

ID = "vix_reversal"
LIBRARY_ID = "N2012-VIX-REVERSAL"
UNIVERSE = ("SPY",)
SIGNALS = ("^VIX",)
PARAMS = {"drop": -0.03, "hold_days": 5}
GRID = {"drop": [-0.02, -0.03, -0.04, -0.06], "hold_days": [3, 5, 10]}
RULES = ("Every day at the close: if SPY's 5-day return is below {drop} and the VIX close is above its 252-day "
         "average, buy SPY (100%) and hold it for {hold_days} trading days (a new signal restarts the count); "
         "otherwise cash (BIL). Deviation from the source: the paper's reversal is a cross-section of stocks; this "
         "is the index version, long only.")


def targets(closes, days, p, filters=()):
    spy, vix = closes["SPY"], closes["^VIX"]
    vm = sma(vix, 252)
    left, held, out = 0, False, []
    for i in range(len(days)):
        r = ret_over(spy, i, 5)
        if r is not None and vix[i] is not None and vm[i] is not None and r < float(p["drop"]) and vix[i] > vm[i]:
            left = int(p["hold_days"])
        elif left > 0:
            left -= 1
        now = left > 0 and bool(apply_filters({"SPY": 1.0}, closes, days, i, filters))
        if now == held:
            out.append(None)
            continue
        held = now
        out.append(cap_gross({"SPY": 1.0} if now else {}))
    return out
