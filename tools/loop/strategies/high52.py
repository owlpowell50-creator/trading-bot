"""52-week-high momentum on sector ETFs: hold the sectors closest to their 52-week high (George & Hwang 2004;
applied to industries by Moskowitz & Grinblatt-style sector portfolios)."""
from __future__ import annotations

from ..data import SECTORS
from .base import apply_filters, cap_gross, month_ends, top_k

ID = "high52"
LIBRARY_ID = "GH2004-52WH"
UNIVERSE = SECTORS
PARAMS = {"window_days": 252, "top_k": 3}
GRID = {"window_days": [63, 126, 252, 504], "top_k": [2, 3, 4, 5]}
RULES = ("At each month's last close, for each of the nine sector SPDRs compute close / highest close of the last "
         "{window_days} days (including today). Hold the {top_k} sectors with the highest ratio, equal weights. "
         "Deviation from the source: the paper ranks individual stocks long-short; here sector ETFs, long only.")


def targets(closes, days, p, filters=()):
    me = month_ends(days)
    n = int(p["window_days"])
    out = []
    for i in range(len(days)):
        if not me[i]:
            out.append(None)
            continue
        sc = {}
        for s in UNIVERSE:
            w = closes[s][max(0, i - n + 1):i + 1]
            sc[s] = (closes[s][i] / max(w)) if len(w) == n and None not in w else None
        picks = top_k(sc, int(p["top_k"]))
        w = {s: 1.0 / int(p["top_k"]) for s in picks}
        out.append(cap_gross(apply_filters(w, closes, days, i, filters)))
    return out
