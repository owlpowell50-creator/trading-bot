"""Betting against beta, long only, on sector ETFs: hold the lowest-beta sectors (Frazzini & Pedersen 2014;
Baker, Bradley & Wurgler 2011)."""
from __future__ import annotations

from ..data import SECTORS
from .base import apply_filters, beta, cap_gross, month_ends, top_k

ID = "low_beta_sectors"
LIBRARY_ID = "FP2014-BAB-SECTORS"
UNIVERSE = SECTORS
PARAMS = {"beta_days": 252, "top_k": 3}
GRID = {"beta_days": [126, 252, 504], "top_k": [2, 3, 4, 5]}
RULES = ("At each month's last close, estimate each sector SPDR's beta to SPY from the last {beta_days} daily "
         "returns. Hold the {top_k} lowest-beta sectors in equal weights. Deviation from the source: BAB levers the "
         "low-beta leg to beta 1 and shorts the high-beta leg; our accounts do neither.")


def targets(closes, days, p, filters=()):
    me = month_ends(days)
    out = []
    for i in range(len(days)):
        if not me[i]:
            out.append(None)
            continue
        sc = {s: beta(closes[s], closes["SPY"], i, int(p["beta_days"])) for s in UNIVERSE}
        picks = top_k(sc, int(p["top_k"]), highest_first=False)
        out.append(cap_gross(apply_filters({s: 1.0 / int(p["top_k"]) for s in picks}, closes, days, i, filters)))
    return out
