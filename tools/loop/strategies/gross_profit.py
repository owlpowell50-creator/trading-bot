"""Gross profitability on S&P 500 stocks: hold the members with the highest gross profit / total assets (Novy-Marx
2013; JKP profitability theme). Long only."""
from __future__ import annotations

from .. import data as D, sec
from .base import apply_filters, cap_gross, top_k

ID = "gross_profit"
LIBRARY_ID = "NM2013-GP"
UNIVERSE = D.stocks()
PARAMS = {"top_n": 50, "rebalance_month": 6}
GRID = {"top_n": [25, 50, 100], "rebalance_month": [3, 6, 9, 12]}
RULES = ("Once a year, at the last close of month {rebalance_month}: among stocks in the S&P 500 that day, compute "
         "gross profit (or revenue minus cost of revenue) over total assets from the latest 10-K filed before that day "
         "(first-filed values). Hold the {top_n} highest in equal weights for a year. Deviation from the source: "
         "long-short deciles of all US stocks in the paper; long only within the S&P 500 here; financials without a "
         "cost-of-revenue line drop out.")


def targets(closes, days, p, filters=()):
    out = []
    m = int(p["rebalance_month"])
    for i in range(len(days)):
        if not (i + 1 < len(days) and days[i + 1][:7] != days[i][:7] and int(days[i][5:7]) == m):
            out.append(None)
            continue
        d = days[i]
        sc = {}
        for t in UNIVERSE:
            if closes.get(t) is None or closes[t][i] is None or not D.member(t, d):
                continue
            g = sec.gross_profitability(t, d)
            if g is not None:
                sc[t] = g
        picks = top_k(sc, int(p["top_n"]))
        out.append(cap_gross(apply_filters({t: 1.0 / int(p["top_n"]) for t in picks}, closes, days, i, filters)))
    return out
