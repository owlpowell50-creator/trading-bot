"""A small synthetic world for the FB63.1 backtest test (no network, no real prices)."""
from __future__ import annotations

import math
from datetime import date, timedelta


def _cf_and_sub(cik: int, growth: float, margin0: float, dmargin: float, last_fy: int = 2025):
    facts = {k: [] for k in ("Revenues", "NetIncomeLoss", "NetCashProvidedByUsedInOperatingActivities", "GrossProfit",
                             "PaymentsToAcquirePropertyPlantAndEquipment")}
    shares = []
    filings = []
    val = lambda fy: {  # noqa: E731
        "Revenues": 100e6 * growth ** (fy - 2010),
        "NetIncomeLoss": 100e6 * growth ** (fy - 2010) * (margin0 + dmargin * (fy - 2010)),
        "NetCashProvidedByUsedInOperatingActivities": 1.2 * 100e6 * growth ** (fy - 2010) * (margin0 + dmargin * (fy - 2010)),
        "GrossProfit": 0.4 * 100e6 * growth ** (fy - 2010),
        "PaymentsToAcquirePropertyPlantAndEquipment": 0.05 * 100e6 * growth ** (fy - 2010)}
    for fy in range(2012, last_fy + 1):
        filed = date(fy + 1, 2, 25)
        accn = f"{cik:010d}-{(fy + 1) % 100:02d}-000001"
        filings.append({"accessionNumber": accn, "acceptanceDateTime": f"{filed.isoformat()}T16:05:00.000Z", "form": "10-K",
                        "filingDate": filed.isoformat(), "reportDate": f"{fy}-12-31", "items": ""})
        for y in (fy - 2, fy - 1, fy):
            if y < 2010:
                continue
            for c, v in val(y).items():
                facts[c].append({"start": f"{y}-01-01", "end": f"{y}-12-31", "val": v, "accn": accn, "fy": fy, "fp": "FY",
                                 "form": "10-K", "filed": filed.isoformat()})
        shares.append({"end": f"{fy + 1}-02-15", "val": 50e6, "accn": accn, "fy": fy, "fp": "FY", "form": "10-K", "filed": filed.isoformat()})
        for q, (mm, dd) in enumerate(((5, 1), (8, 1), (11, 1))):
            t = date(fy + 1, mm, dd)
            filings.append({"accessionNumber": f"{cik:010d}-{(fy + 1) % 100:02d}-1000{q}", "acceptanceDateTime": f"{t.isoformat()}T21:10:00.000Z",
                            "form": "8-K", "filingDate": t.isoformat(), "reportDate": t.isoformat(), "items": "2.02,9.01"})
        t = date(fy + 1, 2, 20)
        filings.append({"accessionNumber": f"{cik:010d}-{(fy + 1) % 100:02d}-10009", "acceptanceDateTime": f"{t.isoformat()}T21:10:00.000Z",
                        "form": "8-K", "filingDate": t.isoformat(), "reportDate": t.isoformat(), "items": "2.02,9.01"})
    cf = {"cik": cik, "entityName": f"SYNTH {cik}", "facts": {
        "us-gaap": {c: {"label": c, "units": {"USD": v}} for c, v in facts.items()},
        "dei": {"EntityCommonStockSharesOutstanding": {"label": "shares", "units": {"shares": shares}}}}}
    filings.sort(key=lambda f: f["acceptanceDateTime"])
    keys = ("accessionNumber", "acceptanceDateTime", "form", "filingDate", "reportDate", "items", "primaryDocument")
    sub = {"cik": str(cik), "name": f"SYNTH {cik} INC", "sic": "3600", "formerNames": [],
           "filings": {"recent": {k: [f.get(k) for f in filings] for k in keys}}}
    return cf, sub


class Store:
    def __init__(self, d):
        self.d = d

    def get(self, cik):
        return self.d.get(cik)


def world():
    import numpy as np
    from tools.fb631.strategy import sessions
    D = [x for x in sessions() if "2015-06-01" <= x <= "2026-11-30"]
    syms = ["AAA", "BBB", "SPY"]
    n = len(D)
    i = np.arange(n)
    c = np.vstack([20 * np.exp(0.0009 * i + 0.03 * np.sin(i / 9.0)),
                   50 * np.exp(-0.0004 * i + 0.02 * np.sin(i / 7.0)),
                   200 * np.exp(0.0003 * i + 0.01 * np.sin(i / 11.0))])
    split = D.index(next(x for x in D if x >= "2020-06-01"))
    raw = c.copy()
    raw[0, :split] *= 2.0                               # AAA: a 2-for-1 split on 2020-06-01 (as traded, twice the price before)
    al = c.copy()
    for k in range(1, n):                               # SPY: a quarterly dividend of 0.4% (fully adjusted series lower before)
        if D[k][5:7] in ("03", "06", "09", "12") and D[k - 1][5:7] != D[k][5:7]:
            al[2, :k] *= 0.996
    B = {"symbols": syms, "pos": {s: j for j, s in enumerate(syms)}, "dates": D, "c": c, "o": c * 0.998, "h": c * 1.01,
         "l": c * 0.99, "v": np.full_like(c, 2e6), "raw": raw, "all": al}
    M = sorted({x[:7] for x in D})
    L = {"M": M, "syms": syms, "cik_of": {0: 1001, 1: 1002}, "inactive": set()}
    sec = {}
    for cik, g, m0, dm in ((1001, 1.2, 0.10, 0.004), (1002, 0.95, 0.05, -0.002)):
        cf, sub = _cf_and_sub(cik, g, m0, dm)
        sec[cik] = {"cf": cf, "sub": sub}
    return L, Store(sec), B, (lambda L_, t: [(0, 1.0), (1, 1.0)])
