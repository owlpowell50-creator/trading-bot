"""
build.py - turn the real prices into the blind market file the simulation server reads.

    python -m tools.blindsim.build BARS_DIR OUT.pkl KEY.json

Hides what would name the period: symbols get random ids, every price series is multiplied by its own random factor
(returns stay exact), volumes too, dates become day numbers (weekday and year number are kept). KEY.json maps ids back
to names for the final report and must stay out of the bots' reach. BARS_DIR comes from tools/blindsim/fetch.py.
"""
from __future__ import annotations

import gzip
import json
import pickle
import random
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
WARM, FIRST, LAST = "2018-01-02", "2019-01-02", "2024-12-31"
S = "Communication Services|Consumer Discretionary|Consumer Staples|Energy|Financials|Health Care|Industrials|Information Technology|Materials|Real Estate|Utilities".split("|")
# Sectors of companies that later left the index (hand-filled: a blank would have given away that a stock would leave).
LEFT = {
    "Communication Services": "IPGP_ MTCH TRIP ATVI CBS CTL DISCA DISCK DISH EA FB IPG NLSN_ PARA SNI TWTR TWX VIAB VIAC",
    "Consumer Discretionary": "AAP BBWI BWA CPRI CZR ETSY GT HOG HRB KMX KSS LEG LKQ M MAT MHK NWL PENN POOL PVH UA UAA VFC WHR FL GPS HBI JWN KORS LB TIF WYND",
    "Consumer Staples": "CAG COTY CPB LW K WBA",
    "Energy": "FTI HP NOV RRC APC BHGE CHK COG CTRA CXO ANDV HES HFC MRO NBL NFX PXD XEC",
    "Financials": "AIV_ AMG BHF BIO_ JEF LNC NAVI UNM ZION BBT BK CMA DFS ETFC FI FLT FRC LLL_ MMC PBCT RE SBNY SIVB STI TMK WLTW XL",
    "Health Care": "BIO INCY_ MOH NKTR PRGO TFX XRAY ABC ABMD AET AGN ALXN ANTM CELG CERN CTLT ESRX EVHC HOLX MYL OGN PDCO PKI TECH VAR WCG",
    "Industrials": "AAL ALK AMTM AYI FLR FLS RHI ARNC CDAY COL DAY FBHS HRS INFO JEC KSU LLL NLSN RTN SRCL UTX",
    "Information Technology": "DXC ENPH EPAM ILMN_ IPGP PAYC SEDG VNT WU XRX ADS ANSS CA CSRA CTXS FLIR JNPR MXIM NLOK QRVO RHT SYMC TSS XLNX",
    "Materials": "CE EMN FMC MKTX_ SIG_ BLL DWDP MON PX SEE WRK",
    "Real Estate": "AIV MAC SLG VNO AVB DRE EQR GGP HCP PEAK",
    "Utilities": "AES SCG",
}
EXTRA = {"ILMN": "Health Care", "LUMN": "Communication Services", "MKTX": "Financials", "SIG": "Consumer Discretionary"}
FUNDS = {  # label, sector
    "SPY": ("broad stock fund (whole market)", None), "RSP": ("broad stock fund (equal weights)", None),
    "QQQ": ("large growth-company stock fund", None), "IWM": ("small-company stock fund", None), "MDY": ("mid-size-company stock fund", None),
    "EFA": ("foreign developed-market stock fund", None), "EEM": ("emerging-market stock fund", None),
    "MTUM": ("momentum-style stock fund", None), "QUAL": ("quality-style stock fund", None), "USMV": ("low-volatility stock fund", None),
    "VLUE": ("value-style stock fund", None), "IWD": ("large value-company stock fund", None),
    "TLT": ("long government bond fund", None), "IEF": ("medium government bond fund", None), "SHY": ("short government bond fund", None),
    "BIL": ("Treasury bill fund", None), "AGG": ("broad bond fund", None), "TIP": ("inflation-linked bond fund", None),
    "LQD": ("investment-grade company bond fund", None), "HYG": ("high-yield company bond fund", None),
    "GLD": ("precious-metal fund", None), "SLV": ("precious-metal fund", None), "DBC": ("commodity fund", None),
    "USO": ("commodity fund", None), "UUP": ("currency fund", None), "VNQ": ("sector stock fund", "Real Estate"),
    "XLB": ("sector stock fund", "Materials"), "XLE": ("sector stock fund", "Energy"), "XLF": ("sector stock fund", "Financials"),
    "XLI": ("sector stock fund", "Industrials"), "XLK": ("sector stock fund", "Information Technology"),
    "XLP": ("sector stock fund", "Consumer Staples"), "XLU": ("sector stock fund", "Utilities"),
    "XLV": ("sector stock fund", "Health Care"), "XLY": ("sector stock fund", "Consumer Discretionary"),
}
# Failed banks: the shares stopped trading and re-opened over the counter at pennies; holders were left with about this share.
CUT = {"ARNC": "2020-03-31"}       # the ticker passed to a spun-off company the next day (the old one became HWM)
PAYOUT = {"SIVB": 0.01, "SBNY": 0.01, "FRC": 0.10}


def sectors():
    g = pd.read_csv(ROOT / "data/statarb/gics_current.csv")
    out = {t: s for t, s in zip(g.ticker, g.gics_sector) if s in S}
    for s, names in LEFT.items():
        for t in names.split():
            if not t.endswith("_"):
                out.setdefault(t, s)
    for t, s in EXTRA.items():
        out.setdefault(t, s)
    return out


def main(folder: Path, out: Path, key: Path):
    rnd = random.SystemRandom()
    fund = pd.read_csv(ROOT / "data/loop/prices.csv", usecols=["symbol", "date", "adjclose"]).pivot(index="date", columns="symbol", values="adjclose")
    fund = fund.loc[WARM:LAST]
    days = list(fund["SPY"].dropna().index)
    fund = fund.reindex(days).ffill()
    st = pd.read_csv(ROOT / "data/statarb/closes.csv.gz", index_col=0).reindex(days)
    mem = pd.read_csv(ROOT / "data/statarb/membership.csv")
    vol = pd.read_csv(ROOT / "data/statarb/monthly.csv")
    miss = json.loads(gzip.open(folder / "missing.json.gz", "rt").read())
    sec, letters = sectors(), rnd.sample("ABCDEFGHJKL", len(S))
    letter = dict(zip(S, letters))
    series, dropped = {}, {}
    for t, g in mem.groupby("ticker"):
        g = g[(g.end.isna() | (g.end > "2018-12-31")) & (g.start < LAST)]
        if g.empty:
            continue
        a = max(g.start.min(), WARM)
        e = LAST if g.end.isna().any() else min(g.end.max(), LAST)
        e = min(e, CUT.get(t, e))
        idx = [d for d in days if a <= d <= e]
        s = None
        if t in st:
            dv = vol[(vol.ticker == t) & (vol.month >= a[:7]) & (vol.month <= e[:7])].median_dollar_volume
            if len(dv) and dv.median() > 1e7 and st.loc[idx, t].notna().mean() > .97:
                s = st[t]
        if s is None and miss.get(t):
            m = pd.Series({d: c for d, c, v in miss[t]}).reindex(days)
            dv = pd.Series({d: c * v for d, c, v in miss[t]})
            if m.loc[idx].notna().mean() > .95 and dv.median() > 1e7:
                s = m
        if s is None or t not in sec:
            dropped[t] = "no price series" if s is None else "no sector"
            continue
        last = [d for d in idx if pd.notna(s[d])][-1]
        series[t] = (s, days.index(idx[0]), days.index(last), "stock", "company share", letter[sec[t]])
    for t, (lab, sc) in FUNDS.items():
        series[t] = (fund[t], 0, len(days) - 1, "fund", lab, letter[sc] if sc else None)
    names = [t for t in series if series[t][3] == "stock"]
    rnd.shuffle(names)
    ids = {t: f"S{k + 1:03d}" for k, t in enumerate(names)}
    fs = [t for t in series if series[t][3] == "fund"]
    rnd.shuffle(fs)
    ids.update({t: f"F{k + 1:02d}" for k, t in enumerate(fs)})
    px, assets = {}, {}
    for t, (s, a, b, kind, lab, sc) in series.items():
        v = s.ffill().tolist()
        base = next(x for x in v if x == x)
        k = rnd.uniform(20, 300) / base
        px[ids[t]] = [None if x != x else x * k for x in v]
        assets[ids[t]] = {"kind": kind, "label": lab, "sector": sc, "from": a, "to": b if b < len(days) - 1 else 10 ** 6,
                          "payout": PAYOUT.get(t, 1.0)}
    order = sorted(px)
    first = days.index(FIRST) - 1                       # the first order can be given after this close, filled on day FIRST
    year = [max(0, int(d[:4]) - 2019) if d >= FIRST else -1 for d in days]
    year[first] = 0                                     # the starting evening counts as year 1 with $150,000
    wd = [pd.Timestamp(d).weekday() for d in days]
    daily = {"first": first, "year": year, "wd": wd, "px": {i: px[i] for i in order}, "assets": {i: assets[i] for i in order}}

    five = json.loads(gzip.open(folder / "bars5.json.gz", "rt").read())
    f3 = [s for s in five if s in ("SPY", "QQQ", "IWM")]
    s12 = [s for s in five if s not in f3]
    rnd.shuffle(s12), rnd.shuffle(f3)
    did = {**{s: f"FUND{k + 1}" for k, s in enumerate(f3)}, **{s: f"ST{k + 1:02d}" for k, s in enumerate(s12)}}
    by, times = {}, {}
    for s, rows in five.items():
        x = by[s] = {}
        for d, hm, o, h, l, c, v in rows:
            x.setdefault(d, {})[hm] = (o, h, l, c, v)
    grid = [f"{m // 60:02d}:{m % 60:02d}" for m in range(570, 960, 5)]
    dd, nb = [], []
    for d in days:
        have = [g for g in grid if g in by["SPY"].get(d, {})]
        # A half day still prints a few bars after 13:00; the session is over when volume stops.
        n = 42 if d in HALF else 78
        if len([g for g in grid[:n] if g in by["SPY"].get(d, {})]) < n - 3:
            print("day skipped, bars missing:", d, len(have))
            continue
        dd.append(d), nb.append(n)
    bars = {}
    filled = 0
    for s in five:
        kp, last, out_ = rnd.uniform(20, 300), None, []
        firstp = next(iter(by[s][dd[0]].values()))[0]
        kp, kv = kp / firstp, rnd.uniform(.2, 5)
        for d, n in zip(dd, nb):
            row = []
            for g in grid[:n]:
                b = by[s].get(d, {}).get(g)
                if b is None:
                    filled += 1
                    b = (last, last, last, last, 0) if last else (firstp,) * 4 + (0,)
                last = b[3]
                row.append([round(b[0] * kp, 5), round(b[1] * kp, 5), round(b[2] * kp, 5), round(b[3] * kp, 5), round(b[4] * kv)])
            out_.append(row)
        bars[did[s]] = out_
    day = {"first": next(k for k, d in enumerate(dd) if d >= FIRST), "year": [max(-1, int(d[:4]) - 2019) for d in dd],
           "wd": [pd.Timestamp(d).weekday() for d in dd], "nbars": nb, "bars": {i: bars[i] for i in sorted(bars)},
           "assets": {did[s]: {"kind": "fund" if s in f3 else "stock", "label": "broad stock index fund" if s in f3 else "very heavily traded large company"} for s in five}}
    out.write_bytes(pickle.dumps({"daily": daily, "day": day}))
    key.write_text(json.dumps({"daily": {i: t for t, i in ids.items()}, "day": {i: t for t, i in did.items()}, "sectors": {v: k for k, v in letter.items()},
                               "days": days, "day_days": dd, "dropped": dropped, "bars_filled": filled}))
    n19 = sum(1 for i, a in assets.items() if a["kind"] == "stock" and a["from"] <= first <= a["to"])
    print(f"{len(names)} stocks ({n19} on the first day), {len(fs)} funds, {len(days)} days, first {first}; day trader {len(dd)} days, "
          f"{len(five)} symbols, {filled} empty bars carried forward; dropped {len(dropped)}: {dropped}")


HALF = {"2018-07-03", "2018-11-23", "2018-12-24", "2019-07-03", "2019-11-29", "2019-12-24", "2020-11-27", "2020-12-24", "2021-11-26",
        "2022-11-25", "2023-07-03", "2023-11-24", "2024-07-03", "2024-11-29", "2024-12-24"}

if __name__ == "__main__":
    main(*map(Path, sys.argv[1:4]))
