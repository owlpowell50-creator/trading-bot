"""Same-calendar-month seasonality across sector ETFs (Heston & Sadka 2008; Keloharju, Linnainmaa & Nyberg 2016)."""
from __future__ import annotations

from ..data import SECTORS
from .base import apply_filters, cap_gross, month_ends, top_k

ID = "seasonality"
LIBRARY_ID = "HS2008-SEASONALITY"
UNIVERSE = SECTORS
PARAMS = {"years": 10, "top_k": 3}
GRID = {"years": [5, 8, 10, 15], "top_k": [2, 3, 4]}
RULES = ("At each month's last close, for each sector SPDR take its returns in the coming calendar month in each of "
         "the last {years} years (at least 5 years needed; fewer if the ETF is younger) and average them. Hold the "
         "{top_k} sectors with the highest average, equal weights, for that month.")


def _month_returns(col, days):
    """(year, month) -> return over that calendar month, from month-end closes known at the time."""
    me = month_ends(days)
    out, prev = {}, None
    for i, d in enumerate(days):
        if me[i]:
            if prev is not None and col[prev] and col[i]:
                out[(int(d[:4]), int(d[5:7]))] = col[i] / col[prev] - 1.0
            prev = i
    return out


def targets(closes, days, p, filters=()):
    me = month_ends(days)
    mr = {s: _month_returns(closes[s], days) for s in UNIVERSE}
    out = []
    for i in range(len(days)):
        if not me[i]:
            out.append(None)
            continue
        y, m = int(days[i][:4]), int(days[i][5:7])
        ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
        sc = {}
        for s in UNIVERSE:
            xs = [mr[s][(ny - k, nm)] for k in range(1, int(p["years"]) + 1) if (ny - k, nm) in mr[s]]
            sc[s] = sum(xs) / len(xs) if len(xs) >= 5 else None
        picks = top_k(sc, int(p["top_k"]))
        out.append(cap_gross(apply_filters({s: 1.0 / int(p["top_k"]) for s in picks}, closes, days, i, filters)))
    return out
