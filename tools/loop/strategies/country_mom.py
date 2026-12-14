"""Country momentum: hold the single-country ETFs with the best past-year return (Asness, Moskowitz & Pedersen 2013;
Quantpedia's free page "Momentum effect in country equity indexes")."""
from __future__ import annotations

from ..data import COUNTRIES
from .base import apply_filters, cap_gross, equal, month_ends, ret_over, top_k

ID = "country_mom"
LIBRARY_ID = "AMP2013-COUNTRY-MOM"
UNIVERSE = COUNTRIES
PARAMS = {"lookback_months": 12, "top_k": 6}
GRID = {"lookback_months": [3, 6, 9, 12], "top_k": [2, 3, 4, 6]}
RULES = ("At each month's last close, rank the 18 single-country ETFs ({n} listed in tools/loop/data.py COUNTRIES) by "
         "their return over the last {lookback_months} months, skipping the most recent month (21 trading days a month). "
         "Hold the top {top_k} in equal weights, but only those whose return beats the cash ETF's over the same months; "
         "the rest is in cash (BIL). Deviation from the source: the paper ranks country index futures long-short by "
         "terciles; our accounts hold ETFs long only.").replace("{n}", str(len(COUNTRIES)))


def targets(closes, days, p, filters=()):
    me = month_ends(days)
    n = 21 * int(p["lookback_months"])
    out = []
    for i in range(len(days)):
        if not me[i]:
            out.append(None)
            continue
        cash = ret_over(closes["BIL"], i - 21, n - 21) if n > 21 else ret_over(closes["BIL"], i, n)
        sc = {}
        for s in UNIVERSE:
            r = ret_over(closes[s], i - 21, n - 21) if n > 21 else ret_over(closes[s], i, n)
            sc[s] = r
        picks = [s for s in top_k(sc, int(p["top_k"])) if cash is not None and sc[s] > cash]
        w = equal(picks)
        w = {s: x * len(picks) / int(p["top_k"]) for s, x in w.items()}   # an empty slot stays in cash
        out.append(cap_gross(apply_filters(w, closes, days, i, filters)))
    return out
