"""
tests/fb72_synth.py - a synthetic world for the FB72 lab: random prices, invented companies and invented SEC facts.
Nothing here is market data. Used by tests/test_fb72.py to run every lab stage end to end without the GitHub caches.
"""
from __future__ import annotations

from datetime import date, timedelta


def months(a, b):
    out, y, m = [], int(a[:4]), int(a[5:7])
    while f"{y:04d}-{m:02d}" <= b:
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def _fact(val, end, filed, form, start=None):
    d = {"val": val, "end": end, "filed": filed, "form": form, "accn": f"0000000000-{filed[2:4]}-{abs(hash((end, filed))) % 999999:06d}"}
    if start:
        d["start"] = start
    return d


def companyfacts(i: int, rng, late_10k: dict | None = None) -> dict:
    """Annual 10-K facts for fiscal years 2012-2025 (December year ends, filed late February), 10-Q net income for
    Q1-Q3, cover-page share counts. late_10k: {year: filed date} overrides."""
    g = {}

    def add(concept, unit, rec, tax="us-gaap"):
        g.setdefault(tax, {}).setdefault(concept, {"units": {}})["units"].setdefault(unit, []).append(rec)
    rev, ni_m, assets = 1e9 * (1 + i % 7), 0.08, 2e9 * (1 + i % 5)
    sh = 1e8 * (1 + i % 3)
    for y in range(2012, 2026):
        rev *= 1 + rng.normal(0.05, 0.10)
        assets *= 1 + rng.normal(0.04, 0.06)
        ni = rev * (ni_m + rng.normal(0, 0.03))
        ocf = ni * (1 + rng.normal(0.2, 0.4))
        sh *= 1 + rng.normal(-0.01, 0.03)
        filed = (late_10k or {}).get(y) or f"{y + 1}-02-{20 + i % 7:02d}"
        s, e = f"{y}-01-01", f"{y}-12-31"
        for c, v in (("Revenues", rev), ("NetIncomeLoss", ni), ("NetCashProvidedByUsedInOperatingActivities", ocf),
                     ("PaymentsToAcquirePropertyPlantAndEquipment", rev * abs(rng.normal(0.05, 0.02))),
                     ("ShareBasedCompensation", rev * abs(rng.normal(0.02, 0.02))), ("GrossProfit", rev * 0.4),
                     ("PaymentsForRepurchaseOfCommonStock", max(0.0, ocf * rng.normal(0.1, 0.2)))):
            add(c, "USD", _fact(float(v), e, filed, "10-K", s))
        if (i % 9 == 0 and y >= 2019) or (i % 2 == 0):
            add("PaymentsOfDividends", "USD", _fact(float(ni * 0.3), e, filed, "10-K", s))
        add("WeightedAverageNumberOfDilutedSharesOutstanding", "shares", _fact(float(sh), e, filed, "10-K", s))
        for c, v in (("Assets", assets), ("Liabilities", assets * 0.5), ("StockholdersEquity", assets * 0.5),
                     ("LongTermDebtNoncurrent", assets * max(0.0, 0.3 + rng.normal(0, 0.08))), ("AccountsReceivableNetCurrent", rev * 0.15),
                     ("InventoryNet", rev * 0.1)):
            add(c, "USD", _fact(float(v), e, filed, "10-K"))
        add("EntityCommonStockSharesOutstanding", "shares", _fact(float(sh * 0.99), filed, filed, "10-K"), tax="dei")
        for q, (qs, qe) in enumerate((("01-01", "03-31"), ("04-01", "06-30"), ("07-01", "09-30"))):
            fq = (date.fromisoformat(f"{y}-{qe}") + timedelta(days=40)).isoformat()
            add("NetIncomeLoss", "USD", _fact(float(ni / 4 * (1 + rng.normal(0, 0.3))), f"{y}-{qe}", fq, "10-Q", f"{y}-{qs}"))
    return {"cik": 1000 + i, "entityName": f"Synthetic {i}", "facts": g}


class FakeSec:
    def __init__(self, docs):
        self.docs = docs

    def get(self, cik):
        return self.docs.get(cik)


def world(n: int = 60, seed: int = 7):
    import numpy as np
    from tools.fb631.strategy import sessions
    rng = np.random.default_rng(seed)
    S = sessions()
    ns = len(S)
    syms = [f"S{i:03d}" for i in range(n)] + ["SPY"]
    r = rng.normal(0.0003, 0.015, size=(n + 1, ns))
    for j in range(0, n, 6):                       # a few crashes
        k = rng.integers(400, ns - 400)
        r[j, k:k + 40] -= 0.01
    c = 40 * np.exp(np.cumsum(r, axis=1))
    o = c * (1 + rng.normal(0, 0.003, size=c.shape))
    h, lo = np.maximum(o, c) * 1.004, np.minimum(o, c) * 0.996
    v = np.full(c.shape, 2e6)
    f = np.cumprod(np.where(np.arange(ns) % 63 == 0, 1.004, 1.0))
    al = c * (f / f[-1])[None, :]
    B = {"symbols": syms, "pos": {s: j for j, s in enumerate(syms)}, "dates": S, "o": o, "h": h, "l": lo, "c": c, "v": v,
         "raw": c.copy(), "all": al}
    M = months("2015-01", "2026-11")
    last = {}
    for k, d in enumerate(S):
        last[d[:7]] = k
    idx = [last[m] for m in M]
    L = {"syms": syms, "M": M, "meta": {}, "raw": c[:, idx].copy(), "tot": al[:, idx].copy(), "vol": np.full((n + 1, len(M)), 4e7),
         "facts": {}, "cik_of": {j: 1000 + j for j in range(n + 1)}, "inactive": set()}
    sics = ["3571", "2834", "1311", "4911", "5411", "3674", "6022", "7372", "2080", "3711"]
    docs = {}
    for i in range(n):
        late = {2019: "2020-03-30"} if i == 7 else None
        cf = companyfacts(i, rng, late)
        k8 = [(f"{y}-{m:02d}-15T16:05:00.000Z", "2.02,9.01") for y in range(2015, 2025) for m in (2, 5, 8, 11)]
        if i % 10 == 3:
            k8.append(("2019-06-10T17:00:00.000Z", "1.03"))
        forms = [(a, "8-K", it) for a, it in k8]
        if i % 15 == 4:                            # a few spin-offs (Form 10-12B) for the ecosystem tests
            forms.append(("2018-03-01T12:00:00.000Z", "10-12B", ""))
        docs[1000 + i] = {"cf": cf, "sub": {"cik": 1000 + i, "sic": sics[i % len(sics)],
                                           "filings": {"recent": {"acceptanceDateTime": [a for a, _, _ in forms], "form": [f for _, f, _ in forms],
                                                                  "items": [it for _, _, it in forms]}}}}
    shells = {1005: {"closing": "2019-06-15", "op": None}}
    U = lambda L_, t: [(j, 1.0) for j in range(n) if np.isfinite(L_["raw"][j, t])]  # noqa: E731
    return {"L": L, "SEC": FakeSec(docs), "B": B, "shells": shells, "universe": U}
