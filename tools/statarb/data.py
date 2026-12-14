"""The stock data for the statistical-arbitrage research, read-only, as numpy arrays. No network here.

    load()  -> Panel: dates, tickers, P (adjusted closes, NaN where missing), member (point-in-time S&P 500 membership),
               adv (previous month's median daily dollar volume, known at the decision), px (previous month's last raw
               close), the ETFs' columns, and the survivorship report

Point in time: a stock is in the universe on day t only if the membership file says it was an S&P 500 member on t.
Membership and dollar volume are known in advance or lagged a month, so no decision uses a later fact.

Survivorship: the membership list is complete (every member since 2006), but Yahoo serves only tickers that still exist
in some form, so most companies that were acquired or went bankrupt have no prices. Those member-days are counted
(survivorship()) and stated in every result. A missing company makes the long side look better (bankruptcies are
missing) and the short side look worse; the net effect on a market-neutral book is not known, which is the honest answer.
A ticker that was reused by a different company later carries the later company's prices: a second known bias.
"""
from __future__ import annotations

import csv
import gzip
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "data" / "statarb"
CLOSES = DIR / "closes.csv.gz"
MONTHLY = DIR / "monthly.csv"
MEMBERS = DIR / "membership.csv"
GICS = DIR / "gics_current.csv"
REPORT = DIR / "fetch_report.json"

MARKET = "SPY"
CASH = "BIL"
SECTOR_ETFS = ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY")
ETFS = (MARKET, CASH) + SECTOR_ETFS
# GICS sector -> the original nine SPDRs (Communication Services and Real Estate have no SPDR before 2015/2018;
# mapped to where those companies sat before: telecoms/media were in XLK/XLY, REITs in XLF). Used only to check the
# statistical sector assignment, never to trade.
GICS_TO_ETF = {"Materials": "XLB", "Energy": "XLE", "Financials": "XLF", "Industrials": "XLI",
               "Information Technology": "XLK", "Consumer Staples": "XLP", "Utilities": "XLU", "Health Care": "XLV",
               "Consumer Discretionary": "XLY", "Real Estate": "XLF", "Communication Services": None}


@dataclass
class Panel:
    dates: List[str]
    tickers: List[str]                     # stocks only
    P: np.ndarray                          # (T, N) adjusted closes of stocks
    E: Dict[str, np.ndarray]               # ETF adjusted closes, each (T,)
    member: np.ndarray                     # (T, N) bool
    adv: np.ndarray                        # (T, N) previous month's median dollar volume (NaN unknown)
    px: np.ndarray                         # (T, N) previous month's last raw close (NaN unknown)
    meta: dict = field(default_factory=dict)


def _read_closes(path: Path):
    with gzip.open(path, "rt") as f:
        r = csv.reader(f)
        head = next(r)
        rows = list(r)
    dates = [x[0] for x in rows]
    M = np.full((len(rows), len(head) - 1), np.nan)
    for i, x in enumerate(rows):
        for j, v in enumerate(x[1:]):
            if v:
                M[i, j] = float(v)
    return dates, head[1:], M


def membership(tickers: List[str], dates: List[str], path: Path = MEMBERS) -> np.ndarray:
    col = {t: j for j, t in enumerate(tickers)}
    D = np.array(dates)
    out = np.zeros((len(dates), len(tickers)), dtype=bool)
    for r in csv.DictReader(path.open()):
        j = col.get(r["ticker"])
        if j is None:
            continue
        end = r["end"] or "9999-12-31"
        out[:, j] |= (D >= r["start"]) & (D <= end)
    return out


def monthly_lagged(tickers: List[str], dates: List[str], path: Path = MONTHLY):
    """Each day gets the PREVIOUS calendar month's median dollar volume and last raw close."""
    col = {t: j for j, t in enumerate(tickers)}
    vals: Dict[str, Dict[str, tuple]] = {}
    for r in csv.DictReader(path.open()):
        if r["ticker"] in col:
            vals.setdefault(r["month"], {})[r["ticker"]] = (float(r["median_dollar_volume"]), float(r["last_close"]))
    months = sorted({d[:7] for d in dates})
    prev = {m: (months[k - 1] if k else None) for k, m in enumerate(months)}
    adv = np.full((len(dates), len(tickers)), np.nan)
    px = np.full((len(dates), len(tickers)), np.nan)
    cache = {}
    for i, d in enumerate(dates):
        pm = prev[d[:7]]
        if pm not in cache:
            a = np.full(len(tickers), np.nan)
            p = np.full(len(tickers), np.nan)
            for t, (v, c) in vals.get(pm, {}).items():
                a[col[t]], p[col[t]] = v, c
            cache[pm] = (a, p)
        adv[i], px[i] = cache[pm]
    return adv, px


def survivorship(dates: List[str], have: set, start: str, end: str, path: Path = MEMBERS) -> dict:
    """Member-days in [start, end] whose ticker has no prices at all (a free data set's survivorship gap)."""
    from datetime import date
    tot = miss = 0
    missing = set()
    for r in csv.DictReader(path.open()):
        a, b = max(r["start"], start), min(r["end"] or "9999-12-31", end)
        if a > b:
            continue
        n = sum(1 for d in dates if a <= d <= b)
        tot += n
        if r["ticker"] not in have:
            miss += n
            missing.add(r["ticker"])
    return {"member_days": tot, "member_days_without_prices": miss, "share_missing": (miss / tot) if tot else None,
            "tickers_without_prices": len(missing), "examples": sorted(missing)[:25],
            "note": "companies acquired or bankrupt are mostly missing (Yahoo no longer serves them)"}


def load(path: Path = CLOSES, start: str = "2006-01-01", end: str = "2099-12-31") -> Panel:
    dates, cols, M = _read_closes(path)
    keep = [i for i, d in enumerate(dates) if start <= d <= end]
    dates = [dates[i] for i in keep]
    M = M[keep]
    for e in ETFS:
        if e not in cols:
            raise KeyError(f"{e} missing from {path}")
    E = {e: M[:, cols.index(e)] for e in ETFS}
    # the ETF calendar is the trading calendar: drop days SPY has no close (holidays seen only in one ticker)
    ok = ~np.isnan(E[MARKET])
    dates = [d for d, k in zip(dates, ok) if k]
    M = M[ok]
    E = {e: v[ok] for e, v in E.items()}
    stocks = [c for c in cols if c not in ETFS]
    idx = [cols.index(c) for c in stocks]
    P = M[:, idx]
    member = membership(stocks, dates)
    adv, px = monthly_lagged(stocks, dates) if MONTHLY.exists() else (np.full(P.shape, np.nan), np.full(P.shape, np.nan))
    meta = {"fetch_report": json.loads(REPORT.read_text()) if REPORT.exists() else None}
    return Panel(dates, stocks, P, E, member, adv, px, meta)


def gics_current(path: Path = GICS) -> Dict[str, str]:
    return {r["ticker"]: r["gics_sector"] for r in csv.DictReader(path.open())} if path.exists() else {}


def returns(P: np.ndarray) -> np.ndarray:
    """Simple daily returns, NaN where either close is missing; row 0 is NaN."""
    R = np.full(P.shape, np.nan)
    R[1:] = P[1:] / P[:-1] - 1.0
    return R
