"""Sector momentum rotation with a market moving-average filter, on the sector SPDRs (KS 151 section 4.1.1;
Moskowitz & Grinblatt 1999; Faber's sector rotation)."""
from __future__ import annotations

from ..data import SECTORS
from .base import apply_filters, cap_gross, month_ends, ret_over, sma, top_k

ID = "sector_mom_ma"
LIBRARY_ID = "KS2018-4.1.1-SECTOR-MA"
UNIVERSE = SECTORS
PARAMS = {"lookback_months": 6, "top_k": 3}
GRID = {"lookback_months": [3, 6, 9, 12], "top_k": [2, 3, 4]}
RULES = ("At each month's last close: if SPY is above its 200-day average, hold the {top_k} sector SPDRs with the best "
         "{lookback_months}-month return in equal weights; otherwise cash (BIL). Differs from the dead H-048/H-049 "
         "(sector mutual funds, no filter) by using the tradable SPDRs and the market filter.")


def targets(closes, days, p, filters=()):
    me = month_ends(days)
    m200 = sma(closes["SPY"], 200)
    n = 21 * int(p["lookback_months"])
    out = []
    for i in range(len(days)):
        if not me[i]:
            out.append(None)
            continue
        if m200[i] is None or closes["SPY"][i] is None or closes["SPY"][i] <= m200[i]:
            out.append({})
            continue
        picks = top_k({s: ret_over(closes[s], i, n) for s in UNIVERSE}, int(p["top_k"]))
        out.append(cap_gross(apply_filters({s: 1.0 / int(p["top_k"]) for s in picks}, closes, days, i, filters)))
    return out
