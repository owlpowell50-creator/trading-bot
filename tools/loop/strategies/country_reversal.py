"""Long-horizon mean reversion across national stock markets: hold the countries that fell most over the past years
(Balvers, Wu & Gilliland 2000; KS 151 section 3.9 mean reversion, single-cluster)."""
from __future__ import annotations

from ..data import COUNTRIES
from .base import apply_filters, cap_gross, equal, ret_over, top_k

ID = "country_reversal"
LIBRARY_ID = "BWG2000-COUNTRY-REV"
UNIVERSE = COUNTRIES
PARAMS = {"lookback_months": 36, "top_k": 4}
GRID = {"lookback_months": [24, 36, 48, 60], "top_k": [2, 3, 4, 6]}
RULES = ("At each year's last close, rank the single-country ETFs by their return over the last {lookback_months} months "
         "and hold the {top_k} worst in equal weights for the next year (cash, BIL, for a country without enough "
         "history). Deviation from the source: the paper uses country index returns and a mean-reversion speed "
         "estimated per country; this is the plain contrarian version, long only.")


def targets(closes, days, p, filters=()):
    n = 21 * int(p["lookback_months"])
    out = []
    for i in range(len(days)):
        if not (i + 1 < len(days) and days[i + 1][:4] != days[i][:4]):
            out.append(None)
            continue
        sc = {s: ret_over(closes[s], i, n) for s in UNIVERSE}
        picks = top_k(sc, int(p["top_k"]), highest_first=False)
        w = {s: 1.0 / int(p["top_k"]) for s in picks}
        out.append(cap_gross(apply_filters(w, closes, days, i, filters)))
    return out
