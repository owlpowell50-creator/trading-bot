"""Intermediate-horizon momentum on country and sector ETFs: rank on returns from 12 to 7 months ago
(Novy-Marx 2012)."""
from __future__ import annotations

from ..data import COUNTRIES, SECTORS
from .base import apply_filters, cap_gross, month_ends, top_k

ID = "intermediate_mom"
LIBRARY_ID = "NM2012-INTERMEDIATE-MOM"
UNIVERSE = SECTORS + COUNTRIES
PARAMS = {"far_months": 12, "top_k": 6}
GRID = {"far_months": [9, 12, 15], "top_k": [3, 6, 9]}
RULES = ("At each month's last close, rank the 9 sector SPDRs and 18 country ETFs by their return from {far_months} "
         "months ago to 7 months ago (21 trading days a month). Hold the top {top_k} in equal weights.")


def targets(closes, days, p, filters=()):
    me = month_ends(days)
    a, b = 21 * int(p["far_months"]), 21 * 7
    out = []
    for i in range(len(days)):
        if not me[i]:
            out.append(None)
            continue
        sc = {}
        for s in UNIVERSE:
            x, y = (closes[s][i - a], closes[s][i - b]) if i - a >= 0 else (None, None)
            sc[s] = (y / x - 1.0) if x and y else None
        picks = top_k(sc, int(p["top_k"]))
        out.append(cap_gross(apply_filters({s: 1.0 / int(p["top_k"]) for s in picks}, closes, days, i, filters)))
    return out
