"""Data quality checks on the repo's price files, and the dataset availability report. Standard library only.

A finding is a reason to investigate, not proof of an error: a 30% fall on 16 Mar 2020 is real.
"""
from __future__ import annotations

import csv
import json
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, List

from .common import ROOT, STATE

FILES = {"history.csv": "Yahoo Finance daily (bot/data.py, daily.yml)", "universe.csv": "Yahoo Finance daily (tools/fetch_universe.py)",
         "indexes.csv": "Yahoo Finance daily index levels (tools/benchmarks.py)", "risk42_extra.csv": "Yahoo Finance daily (tools/risk42/fetch_extra.py)"}
JUMP = {"index": 0.15, "fund": 0.15, "vix": 1.0, "future": 0.30, "fx": 0.08, "rate": 10.0}   # one-day move that triggers a look
KNOWN_CLOSURES = {("2001-09-10", "2001-09-17"), ("2012-10-26", "2012-10-31")}             # markets shut: not data gaps

# NYSE full-day holidays and early closes for 2026 (the exchange's published calendar; check again each year).
NYSE_HOLIDAYS_2026 = ["2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03",
                      "2026-09-07", "2026-11-26", "2026-12-25"]
NYSE_EARLY_CLOSE_2026 = ["2026-11-27", "2026-12-24"]


def kind_of(sym: str) -> str:
    if sym == "^VIX":
        return "vix"
    if sym in ("^IRX", "^TNX"):
        return "rate"
    if sym.endswith("=F"):
        return "future"
    if sym.endswith("=X") or sym == "DX-Y.NYB":
        return "fx"
    if sym.startswith("^"):
        return "index"
    return "fund"


def currency_of(sym: str) -> str:
    k = kind_of(sym)
    if k == "fx":
        return {"JPY=X": "JPY per USD", "DX-Y.NYB": "index (USD vs basket)"}.get(sym, "USD per unit of foreign currency")
    if k == "rate":
        return "percent yield"
    if k in ("vix", "index"):
        return "index points"
    return "USD"


def last_market_day(today: date) -> date:
    d = today
    hol = set(NYSE_HOLIDAYS_2026)
    while d.weekday() >= 5 or d.isoformat() in hol:
        d -= timedelta(days=1)
    return d


def market_days_between(a: date, b: date) -> int:
    hol = set(NYSE_HOLIDAYS_2026)
    n, d = 0, a
    while d < b:
        d += timedelta(days=1)
        if d.weekday() < 5 and d.isoformat() not in hol:
            n += 1
    return n


def check_file(name: str, today: date) -> List[dict]:
    path = ROOT / "data" / name
    if not path.exists():
        return [{"file": name, "symbol": "*", "status": "FAIL", "issues": ["file missing"]}]
    rows: Dict[str, List[tuple]] = {}
    with path.open() as f:
        for i, r in enumerate(csv.DictReader(f)):
            rows.setdefault(r["symbol"], []).append((i, r))
    out = []
    ref = last_market_day(today)
    for sym, rs in rows.items():
        issues, warns, jumps = [], [], []
        dates = [r["date"] for _, r in rs]
        if len(set(dates)) != len(dates):
            issues.append(f"{len(dates) - len(set(dates))} duplicate dates")
        if dates != sorted(dates):
            issues.append("dates out of order in the file")
        bad = [r["date"] for _, r in rs if not _pos(r.get("close")) or ("adjclose" in r and not _pos(r.get("adjclose")))]
        if bad and kind_of(sym) != "rate":
            (warns if kind_of(sym) == "future" else issues).append(f"{len(bad)} non-positive or missing prices (first {bad[0]})")
        if "open" in rs[0][1] and kind_of(sym) != "rate":
            badopen = [r["date"] for _, r in rs if not _pos(r.get("open"))]
            if badopen:
                issues.append(f"{len(badopen)} invalid open prices")
        gaps = []
        for (_, a), (_, b) in zip(rs, rs[1:]):
            da, db = date.fromisoformat(a["date"]), date.fromisoformat(b["date"])
            if (db - da).days > 5 and (a["date"], b["date"]) not in KNOWN_CLOSURES and not any(
                    x <= a["date"] and b["date"] <= y for x, y in KNOWN_CLOSURES):
                gaps.append(f"{a['date']} to {b['date']}")
        if gaps:
            warns.append(f"{len(gaps)} gaps longer than 5 days (latest {gaps[-1]})")
        last = date.fromisoformat(dates[-1])
        lag = market_days_between(last, ref)
        stale = lag > 3
        if stale:
            warns.append(f"stale: last bar {dates[-1]}, {lag} market days behind {ref}")
        col = "adjclose" if "adjclose" in rs[0][1] else "close"
        prev = None
        fac_prev = None
        adj_err = 0
        for _, r in rs:
            p = _f(r.get(col))
            if p is None or p <= 0:
                prev = None
                continue
            if prev:
                mv = p / prev - 1 if kind_of(sym) != "rate" else p - prev
                if abs(mv) > JUMP[kind_of(sym)]:
                    jumps.append(f"{r['date']} {mv:+.1%}" if kind_of(sym) != "rate" else f"{r['date']} {mv:+.2f} pts")
            prev = p
            if col == "adjclose" and _pos(r.get("close")):
                fac = float(r["adjclose"]) / float(r["close"])
                if fac_prev and fac < fac_prev * 0.995 and kind_of(sym) == "fund":
                    adj_err += 1
                fac_prev = fac
        if jumps:
            warns.append(f"{len(jumps)} one-day moves above {JUMP[kind_of(sym)]:.0%} to investigate (latest {jumps[-1]})"
                         if kind_of(sym) != "rate" else f"{len(jumps)} one-day yield moves above 10 points")
        if adj_err:
            warns.append(f"{adj_err} days where the dividend adjustment factor fell (possible corporate-action error)")
        out.append({"file": name, "symbol": sym, "bars": len(rs), "first": dates[0], "last": dates[-1], "currency": currency_of(sym),
                    "frequency": "daily", "adjustment": "splits + dividends (adjclose)" if col == "adjclose" else "none (levels)",
                    "status": "FAIL" if issues else ("WARN" if warns else "OK"), "issues": issues + warns, "stale": stale,
                    "source": FILES.get(name)})
    return out


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _pos(x) -> bool:
    v = _f(x)
    return v is not None and v > 0


PROXY_PAIRS = {"PDBC": "DBC", "SGOV": "BIL", "VOO": "SPY", "IEFA": "EFA"}


def proxy_divergence(threshold: float = 0.10) -> List[dict]:
    """Days where a fund's return differs from its tracking proxy by more than `threshold`: usually a distribution
    that the data provider has not yet put into the adjusted price (a corporate-action error)."""
    px: Dict[str, Dict[str, float]] = {}
    for name in FILES:
        path = ROOT / "data" / name
        if not path.exists():
            continue
        with path.open() as f:
            for r in csv.DictReader(f):
                v = _f(r.get("adjclose") or r.get("close"))
                if v and v > 0:
                    px.setdefault(r["symbol"], {})[r["date"]] = v
    out = []
    for a, b in PROXY_PAIRS.items():
        if a not in px or b not in px:
            continue
        common = sorted(set(px[a]) & set(px[b]))
        for d0, d1 in zip(common, common[1:]):
            ra, rb = px[a][d1] / px[a][d0] - 1, px[b][d1] / px[b][d0] - 1
            if abs(ra - rb) > threshold:
                out.append({"fund": a, "proxy": b, "date": d1, "fund_return": ra, "proxy_return": rb,
                            "likely": "unadjusted distribution or split in the fund's adjusted price"})
    return out


def run(today: date | None = None) -> dict:
    today = today or date.today()
    res = []
    for name in FILES:
        res += check_file(name, today)
    fresher = {}
    for r in res:
        if r["symbol"] != "*" and (r["symbol"] not in fresher or r["last"] > fresher[r["symbol"]]):
            fresher[r["symbol"]] = r["last"]
    for r in res:                                     # a stale copy is harmless when a fresher file has the same symbol
        if r.get("stale") and fresher.get(r["symbol"], "") > r["last"]:
            r["issues"] = [i for i in r["issues"] if not i.startswith("stale")] + [f"stale copy; fresher in another file ({fresher[r['symbol']]})"]
    div = proxy_divergence()
    for d in div:
        for r in res:
            if r["symbol"] == d["fund"]:
                r["status"] = "FAIL"
                r["issues"].insert(0, f"{d['date']}: {d['fund_return']:+.1%} vs {d['proxy_return']:+.1%} for {d['proxy']}: {d['likely']}")
    counts = {s: sum(1 for r in res if r["status"] == s) for s in ("OK", "WARN", "FAIL")}
    return {"checked": today.isoformat(), "reference_market_day": last_market_day(today).isoformat(), "series": res,
            "counts": counts, "proxy_divergence": div, "stale_symbols": sorted({r["symbol"] for r in res if r.get("stale") and fresher.get(r["symbol"]) == r["last"]})}


def availability() -> List[dict]:
    """Every major dataset, classified from evidence in the repo. Nothing is marked LIVE without a recorded live use."""
    news = _load(STATE / "news" / "status.json").get("probe", {})
    macro = _load(STATE / "macro.json")
    cal = _load(STATE / "news" / "calendar.json")
    probe = lambda k: news.get(k, {})
    pr = lambda k: (f"probe ok {probe(k).get('newest', '')[:16]}" if probe(k).get("ok") else f"probe failed: {probe(k).get('error', 'not run')}")
    return [
        {"dataset": "US ETF and fund daily prices", "provider": "Yahoo Finance (repo price files)", "class": "DELAYED VERIFIED",
         "freshness": "end of day, refreshed by the daily run", "pit": "returns yes; adjusted price levels are revised by later dividends"},
        {"dataset": "US stock daily bars", "provider": "Alpaca SIP, split + dividend adjusted (GitHub keys only)", "class": "DELAYED VERIFIED",
         "freshness": pr("alpaca_bars"), "pit": "returns yes"},
        {"dataset": "Intraday 5-minute bars", "provider": "Alpaca IEX / SIP (GitHub keys only)", "class": "DELAYED VERIFIED",
         "freshness": "used by the day trader each session; history 2016+", "pit": "yes (bar timestamps)"},
        {"dataset": "Real-time quotes", "provider": "Alpaca paper (during the bots' sessions only)", "class": "UNAVAILABLE",
         "freshness": "no standing real-time feed in the Financial Brain", "pit": "n/a"},
        {"dataset": "Equity index levels", "provider": "Yahoo Finance (data/indexes.csv)", "class": "HISTORICAL VERIFIED",
         "freshness": "stale: see the data-quality table", "pit": "yes"},
        {"dataset": "Treasury yields and rates", "provider": "Yahoo ^IRX, ^TNX; FRED T10Y3M", "class": "DELAYED VERIFIED",
         "freshness": f"FRED file {macro.get('generated', '?')[:10]}", "pit": "FRED values can be revised; yields are not"},
        {"dataset": "Foreign exchange", "provider": "Yahoo daily FX (universe.csv)", "class": "DELAYED VERIFIED", "freshness": "end of day", "pit": "yes"},
        {"dataset": "Commodities", "provider": "DBC, GLD, PDBC (funds); GC=F, CL=F continuous futures (Yahoo)", "class": "DELAYED VERIFIED",
         "freshness": "end of day", "pit": "continuous futures splice contracts; CL=F has a negative print (20 Apr 2020)"},
        {"dataset": "Fixed income (bond level)", "provider": "none: bond funds only (IEF, TLT, VBMFX, VWEHX, VIPSX)", "class": "UNAVAILABLE",
         "freshness": "—", "pit": "—"},
        {"dataset": "Derivatives (option quotes, implied volatility surface, futures margin)", "provider": "none; VIX index only",
         "class": "UNAVAILABLE", "freshness": "—", "pit": "—"},
        {"dataset": "Corporate actions", "provider": "implied by adjusted prices (Yahoo adjclose, Alpaca adjustment=all)", "class": "HISTORICAL VERIFIED",
         "freshness": "with prices", "pit": "no explicit event feed"},
        {"dataset": "Trading calendar", "provider": "NYSE 2026 holidays hard-coded in tools/fb46/dataq.py", "class": "HISTORICAL VERIFIED",
         "freshness": "static: re-check each year", "pit": "yes"},
        {"dataset": "Company earnings dates", "provider": "FB43 calendar (state/news/calendar.json)",
         "class": "DELAYED VERIFIED" if cal else "UNAVAILABLE", "freshness": str(cal.get("generated", ""))[:16] if cal else "—", "pit": "yes if dated when seen"},
        {"dataset": "SEC filings (8-K feed, submissions)", "provider": "SEC EDGAR (FB43, GitHub)", "class": "DELAYED VERIFIED",
         "freshness": pr("sec_8k"), "pit": "yes (filing timestamps)"},
        {"dataset": "Financial statements", "provider": "SEC companyfacts: first-filed values (tools/factor_data.py)", "class": "HISTORICAL VERIFIED",
         "freshness": "bulk file built in GitHub on demand", "pit": "yes: first filing wins. The sec-data branch holds restated values: NOT point in time (F-004)"},
        {"dataset": "Economic releases", "provider": "FRED (macro.json), BLS and Fed press (FB43 probe)", "class": "DELAYED VERIFIED",
         "freshness": f"FRED {macro.get('generated', '?')[:10]}; BLS {pr('bls')}", "pit": "first releases are not stored separately from revisions"},
        {"dataset": "Market news", "provider": "Alpaca/Benzinga, Federal Reserve RSS, SEC 8-K (FB43)", "class": "DELAYED VERIFIED",
         "freshness": pr("alpaca_news"), "pit": "yes (published_at)"},
        {"dataset": "Synthetic test data", "provider": "tests/, risk42 demo portfolios, factor_data selftest", "class": "SYNTHETIC TEST DATA",
         "freshness": "—", "pit": "labelled; never used as market data"},
    ]


def _load(p: Path) -> dict:
    try:
        return json.loads(p.read_text())
    except Exception:  # noqa: BLE001
        return {}


def crosscheck(alpaca: Dict[str, list], tolerance: float = 0.005) -> List[dict]:
    """Source discrepancy audit: daily returns from the repo's Yahoo files against Alpaca SIP adjusted bars."""
    px: Dict[str, Dict[str, float]] = {}
    for name in FILES:
        path = ROOT / "data" / name
        if path.exists():
            with path.open() as f:
                for r in csv.DictReader(f):
                    if r["symbol"] in alpaca:
                        v = _f(r.get("adjclose") or r.get("close"))
                        if v:
                            px.setdefault(r["symbol"], {})[r["date"]] = v
    out = []
    for sym, rows in alpaca.items():
        a = {x[0]: x[1] for x in rows}
        y = px.get(sym, {})
        common = sorted(set(a) & set(y))[-61:]
        diffs = []
        for d0, d1 in zip(common, common[1:]):
            diffs.append((d1, (a[d1] / a[d0] - 1) - (y[d1] / y[d0] - 1)))
        bad = [(d, x) for d, x in diffs if abs(x) > tolerance]
        out.append({"symbol": sym, "days_compared": len(diffs), "max_abs_return_gap": max((abs(x) for _, x in diffs), default=None),
                    "days_over_tolerance": [f"{d} {x:+.2%}" for d, x in bad], "status": "OK" if diffs and not bad else ("FAIL" if bad else "NO OVERLAP")})
    return out
