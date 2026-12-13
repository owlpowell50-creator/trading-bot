"""Time-series momentum across asset classes, long or cash (Moskowitz, Ooi & Pedersen 2012; KS 151 section 4.6)."""
from __future__ import annotations

from .base import apply_filters, cap_gross, month_ends, ret_over, vol

ID = "tsmom"
LIBRARY_ID = "MOP2012-TSMOM"
UNIVERSE = ("SPY", "EFA", "IEF", "TLT", "GLD", "DBC", "VNQ")
PARAMS = {"lookback_months": 12, "vol_days": 63}
GRID = {"lookback_months": [3, 6, 9, 12, 15], "vol_days": [21, 63, 126]}
TARGET_VOL = 0.40          # the paper's 40% annual volatility per position
RULES = ("At each month's last close, for each of SPY, EFA, IEF, TLT, GLD, DBC and VNQ: if its return over the last "
         "{lookback_months} months (21 trading days a month) is above the cash ETF's return over the same months, hold it "
         "with weight (40% / its annualised volatility over the last {vol_days} days) / 7; otherwise hold none of it. "
         "If the weights add up to more than 100% they are scaled down to 100% (no leverage). The rest is in cash (BIL). "
         "Deviation from the paper: the paper goes short when the sign is negative and uses futures; our accounts hold ETFs "
         "long only, so a negative signal means cash.")


def targets(closes, days, p, filters=()):
    me = month_ends(days)
    n = 21 * int(p["lookback_months"])
    out = []
    for i in range(len(days)):
        if not me[i]:
            out.append(None)
            continue
        cash = ret_over(closes["BIL"], i, n)
        w = {}
        for s in UNIVERSE:
            r, v = ret_over(closes[s], i, n), vol(closes[s], i, int(p["vol_days"]))
            if r is None or v is None or v <= 0 or cash is None:
                continue
            if r > cash:
                w[s] = TARGET_VOL / v / len(UNIVERSE)
        out.append(cap_gross(apply_filters(w, closes, days, i, filters)))
    return out
