"""Synthetic inputs for the FB69.1 tests (SYNTHETIC DATA ONLY): factor_data's synthetic market turned into companyfacts
and submissions documents, with one filer made a SPAC shell that combines on 3 Jun 2019 (8-K 5.06 accepted 5 Jun 2019),
one that changes its revenue concept (stale-concept case) and one whose cover share count is one class of two."""
from __future__ import annotations

import json
from datetime import date, timedelta

SPAC, STALE, MULTI, IPO, REVERSE, CONTRA, ZERO, BANK = "1001", "1002", "1003", "1004", "1005", "1006", "1007", "1008"
CLOSING, KNOWN = "2019-06-03", "2019-06-05T21:10:00Z"


def _accn(cik, filed, form="10-K"):
    return f"{int(cik):010d}-{filed[2:4]}-{filed[5:7]}{filed[8:10]}{'1' if form != '10-K' else '0'}"


def docs(sec: dict) -> tuple:
    """(companyfacts documents, submissions documents) for every synthetic filer."""
    from tools import factor_data as FD
    cfs, subs = {}, {}
    for cik, f in sec["facts"].items():
        g, dei, filings = {}, {}, {}
        for label, rows in f.items():
            for end, val, filed in rows:
                a = _accn(cik, filed)
                filings[a] = {"form": "10-K", "filingDate": filed, "reportDate": _fy_end(filed), "acceptanceDateTime": filed + "T21:00:00.000Z", "items": ""}
                if label == "shares_dei":
                    dei.setdefault("EntityCommonStockSharesOutstanding", {"units": {"shares": []}})["units"]["shares"].append(
                        {"end": end, "val": val, "filed": filed, "accn": a, "form": "10-K"})
                    continue
                concept = (FD.FLOW.get(label) or FD.INSTANT.get(label))[0]
                o = {"end": end, "val": val, "filed": filed, "accn": a, "form": "10-K"}
                if label in FD.FLOW:
                    o["start"] = (date.fromisoformat(end) - timedelta(days=364)).isoformat()
                g.setdefault(concept, {"units": {"USD": []}})["units"]["USD"].append(o)
        cfs[cik] = {"cik": int(cik), "entityName": sec["names"][cik], "facts": {"us-gaap": g, "dei": dei}}
        subs[cik] = {"cik": cik, "name": sec["names"][cik].upper(), "sic": "3600", "formerNames": [], "filings": {"recent": _cols(filings)}}
    _make_spac(cfs[SPAC], subs[SPAC])
    _make_stale(cfs[STALE])
    _make_multiclass(cfs[MULTI])
    _make_late_revenue(cfs[IPO], subs[IPO])
    _make_reverse_merger(subs[REVERSE])
    _make_stale(cfs[CONTRA], contradiction=True)
    _make_zero_shadow(cfs[ZERO])
    _make_bank(cfs[BANK])
    return cfs, subs


def _fy_end(filed: str) -> str:
    return f"{int(filed[:4]) - 1}-12-31"


def _cols(filings: dict) -> dict:
    keys = ("form", "filingDate", "reportDate", "acceptanceDateTime", "items")
    rows = sorted(filings.items(), key=lambda kv: kv[1]["acceptanceDateTime"], reverse=True)
    return {"accessionNumber": [a for a, _ in rows], **{k: [r[k] for _, r in rows] for k in keys}}


def _make_spac(cf: dict, sub: dict):
    """Before the closing the filer's own 10-Ks are a shell's (trust assets, warrant income, no revenue); its first 10-K
    after the closing presents the operating company's FY2018 as comparatives. One shell 10-K (FY2018) is filed AFTER
    the closing, as happens when a SPAC closes between its year end and its 10-K."""
    g = cf["facts"]["us-gaap"]
    keep = {}
    for c, d in g.items():
        keep[c] = [o for o in d["units"]["USD"] if o["end"] >= "2019-01-01"]
    shell = {"NetIncomeLoss": 4.0e6, "Assets": 2.3e8, "StockholdersEquity": 5.0e6, "Liabilities": 1.0e7,
             "NetCashProvidedByUsedInOperatingActivities": -1.0e6}
    filings = {}
    for y, filed in ((2015, "2016-03-01"), (2016, "2017-03-01"), (2017, "2018-03-01"), (2018, "2019-06-20")):
        a = _accn(cf["cik"], filed)
        filings[a] = {"form": "10-K", "filingDate": filed, "reportDate": f"{y}-12-31", "acceptanceDateTime": filed + "T21:00:00.000Z", "items": ""}
        for c, v in shell.items():
            o = {"end": f"{y}-12-31", "val": v, "filed": filed, "accn": a, "form": "10-K"}
            if c in ("NetIncomeLoss", "NetCashProvidedByUsedInOperatingActivities"):
                o["start"] = f"{y}-01-01"
            keep.setdefault(c, []).append(o)
    # the registrant's first 10-K (FY2019, filed 2020-02-20) also presents FY2018: the operating company's figures
    a = _accn(cf["cik"], "2020-02-20")
    for c, v in {"NetIncomeLoss": -5.0e7, "Assets": 9.0e8, "StockholdersEquity": 4.0e8, "Liabilities": 5.0e8,
                 "Revenues": 3.0e8, "NetCashProvidedByUsedInOperatingActivities": -4.0e7}.items():
        o = {"end": "2018-12-31", "val": v, "filed": "2020-02-20", "accn": a, "form": "10-K"}
        if c in ("NetIncomeLoss", "Revenues", "NetCashProvidedByUsedInOperatingActivities"):
            o["start"] = "2018-01-01"
        keep.setdefault(c, []).append(o)
    for c, obs in keep.items():
        g.setdefault(c, {"units": {"USD": []}})["units"]["USD"] = obs
    F = {a: dict(zip(("form", "filingDate", "reportDate", "acceptanceDateTime", "items"), x))
         for a, *x in zip(sub["filings"]["recent"]["accessionNumber"], *[sub["filings"]["recent"][k] for k in ("form", "filingDate", "reportDate", "acceptanceDateTime", "items")])}
    F = {a: v for a, v in F.items() if v["filingDate"] >= "2020-01-01"}
    F.update(filings)
    F["0001001001-19-000506"] = {"form": "8-K", "filingDate": "2019-06-05", "reportDate": CLOSING, "acceptanceDateTime": KNOWN,
                                 "items": "2.01,5.06,9.01"}
    sub["filings"]["recent"] = _cols(F)
    sub["formerNames"] = [{"name": "SYNTHETIC ACQUISITION CORP", "from": "2015-01-10T00:00:00.000Z", "to": CLOSING + "T00:00:00.000Z"}]


def _make_stale(cf: dict, contradiction: bool = False):
    """Revenue moves to a concept outside the map from FY2017; the FY2017 10-K repeats FY2016 under the new concept.
    contradiction: the FY2020 10-K (filed 2021-02-20) also reports a mapped-concept FY2019 revenue that DIFFERS from the
    new concept's FY2019 value - from that day the two are known not to be the same line."""
    g = cf["facts"]["us-gaap"]
    rev = g["Revenues"]["units"]["USD"]
    old = [o for o in rev if o["end"] < "2017-01-01"]
    new = []
    for o in rev:
        if o["end"] >= "2017-01-01":
            new.append(dict(o))
    fy16 = next(o for o in old if o["end"] == "2016-12-31")
    fy17 = next(o for o in new if o["end"] == "2017-12-31")
    new.append({**fy16, "filed": fy17["filed"], "accn": fy17["accn"]})            # the comparative, same value
    g["Revenues"]["units"]["USD"] = old
    g["HealthCareOrganizationPatientServiceRevenueLessProvisionForBadDebts"] = {"units": {"USD": new}}
    if contradiction:
        fy19 = next(o for o in new if o["end"] == "2019-12-31")
        fy20 = next(o for o in new if o["end"] == "2020-12-31")
        g["Revenues"]["units"]["USD"].append({**fy19, "val": fy19["val"] * 0.8, "filed": fy20["filed"], "accn": fy20["accn"]})


def _make_multiclass(cf: dict):
    """The cover count is one class of two (a quarter of the shares); the diluted average is the total."""
    dei = cf["facts"]["dei"]["EntityCommonStockSharesOutstanding"]["units"]["shares"]
    wad = []
    for o in dei:
        y = int(o["end"][:4]) - 1
        wad.append({"start": f"{y}-01-01", "end": f"{y}-12-31", "val": o["val"], "filed": o["filed"], "accn": o["accn"], "form": "10-K"})
        o["val"] = o["val"] / 4
    cf["facts"]["us-gaap"]["WeightedAverageNumberOfDilutedSharesOutstanding"] = {"units": {"shares": wad}}


def _make_late_revenue(cf: dict, sub: dict):
    """An IPO prospectus in 2014, revenue in the SEC data only from the FY2018 10-K (filed 2019-02-20): before that the
    filer is not a known operating company, however its later facts look (the look-ahead amendment 4 removed)."""
    rev = cf["facts"]["us-gaap"]["Revenues"]["units"]["USD"]
    cf["facts"]["us-gaap"]["Revenues"]["units"]["USD"] = [o for o in rev if o["end"] >= "2018-01-01"]
    r = sub["filings"]["recent"]
    F = {a: dict(zip(("form", "filingDate", "reportDate", "acceptanceDateTime", "items"), x))
         for a, *x in zip(r["accessionNumber"], *[r[k] for k in ("form", "filingDate", "reportDate", "acceptanceDateTime", "items")])}
    F["0001004000-14-000424"] = {"form": "424B4", "filingDate": "2014-03-01", "reportDate": "", "acceptanceDateTime": "2014-03-01T12:00:00.000Z", "items": ""}
    sub["filings"]["recent"] = _cols(F)


def _make_reverse_merger(sub: dict):
    """An operating company (revenue every year) that became a shell and closed a reverse merger on 1 Mar 2023 (8-K 5.06
    accepted 3 Mar 2023): until then its own trading and reports are its own (amendment 6)."""
    r = sub["filings"]["recent"]
    F = {a: dict(zip(("form", "filingDate", "reportDate", "acceptanceDateTime", "items"), x))
         for a, *x in zip(r["accessionNumber"], *[r[k] for k in ("form", "filingDate", "reportDate", "acceptanceDateTime", "items")])}
    F["0001005000-23-000506"] = {"form": "8-K", "filingDate": "2023-03-03", "reportDate": "2023-03-01",
                                 "acceptanceDateTime": "2023-03-03T21:00:00.000Z", "items": "2.01,5.06,9.01"}
    sub["filings"]["recent"] = _cols(F)


def _make_zero_shadow(cf: dict):
    """FY2016-2018 10-Ks tag Revenues = 0 and the real figure under RevenueFromContractWithCustomerExcludingAssessedTax
    in the same filing (the Flowserve pattern)."""
    g = cf["facts"]["us-gaap"]
    rev = g["Revenues"]["units"]["USD"]
    alt = []
    for o in rev:
        if "2016-12-31" <= o["end"] <= "2018-12-31":
            alt.append(dict(o))
            o["val"] = 0.0
    g["RevenueFromContractWithCustomerExcludingAssessedTax"] = {"units": {"USD": alt}}


def _make_bank(cf: dict):
    """A bank: no FB40 revenue concept before FY2018 (it starts tagging Revenues in the FY2018 10-K), but interest
    income every year - an operating company throughout (amendment 12)."""
    g = cf["facts"]["us-gaap"]
    rev = g["Revenues"]["units"]["USD"]
    g["InterestAndDividendIncomeOperating"] = {"units": {"USD": [dict(o) for o in rev]}}
    g["Revenues"]["units"]["USD"] = [o for o in rev if o["end"] >= "2018-01-01"]


def spac_prices(P: dict, M: list, sym_index: int):
    """The shell trades flat near $10 until the closing month (low volatility: what F3 would buy)."""
    import numpy as np
    rng = np.random.default_rng(7)
    k = M.index(CLOSING[:7])
    for a in ("raw", "split", "all", "vwap"):
        P[a][sym_index, :k + 1] = 10.0 + rng.normal(0, 0.02, k + 1)
    P["vol"][sym_index, :k + 1] = 3e6


def inputs():
    """(P, sec, cfs, subs) with the shell's trading in the prices."""
    import numpy as np
    from tools import factor_data as FD
    P, sec = FD.synthetic_inputs()
    P = {k: (np.array(v, copy=True) if k in ("raw", "split", "all", "vol", "vwap") else v) for k, v in P.items()}
    M = [str(m) for m in P["months"]]
    spac_prices(P, M, [str(s) for s in P["symbols"]].index("S001"))
    cfs, subs = docs(sec)
    sec2 = {"facts": {c: FD.extract(cf) for c, cf in cfs.items()}, "names": sec["names"], "tickers": sec["tickers"],
            "generated": "synthetic"}
    sec2["facts"] = {c: v for c, v in sec2["facts"].items() if v}
    return P, sec2, cfs, subs


def dump(obj) -> str:
    return json.dumps(obj, sort_keys=True)
