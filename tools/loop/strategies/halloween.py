"""The Halloween indicator: stocks from November to April, cash from May to October (Bouman & Jacobsen 2002)."""
from __future__ import annotations

from .base import apply_filters

ID = "halloween"
LIBRARY_ID = "BJ2002-HALLOWEEN"
UNIVERSE = ("SPY",)
PARAMS = {"out_month": 5, "in_month": 11}
GRID = {"out_month": [5], "in_month": [11]}      # the paper's months only: nothing is tuned
RULES = ("Hold SPY from the last close of October to the last close of April; hold cash (BIL) from the last close of "
         "April to the last close of October. The switch is made at the close of the month's last trading day.")


def targets(closes, days, p, filters=()):
    out = []
    for i, d in enumerate(days):
        nxt = days[i + 1] if i + 1 < len(days) else None
        m_next = int(nxt[5:7]) if nxt else int(d[5:7])
        in_season = m_next >= int(p["in_month"]) or m_next < int(p["out_month"])
        w = {"SPY": 1.0} if in_season else {}
        out.append(apply_filters(w, closes, days, i, filters))
    return out
