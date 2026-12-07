"""data.py - GitHub only (keys and network live there). Fetches the cross-market inputs and keeps them OUT of the repo
(data/fb70/, Actions cache): FRED series are public, but sector ETF bars are licensed exchange data; only the test
statistics computed from them are committed.

  FRED (fredgraph CSV, no key)              DFII10, DGS10, BAA, BAA10Y, DCOILWTICO, DTWEXBGS, CPIAUCSL, UNRATE -> month-end values
  Alpaca daily bars (SIP, adjusted 'all')   the ETFs of FB70-PROTOCOL-1 from 2016 -> monthly returns, daily returns
  TreasuryDirect (bot/reality/treasury)    10-year notes and 30-year bonds: auction date, bid-to-cover
Every failure is recorded in data/fb70/series.json['errors'] and never filled with a guess.
"""
from __future__ import annotations

import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from tools.fb70 import protocol as PR

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "data" / "fb70"
SERIES = DIR / "series.json"
UA = "trading-bot research (github.com/owlpowell50-creator/trading-bot)"


def _get(url: str, tries: int = 3, accept: str = "*/*") -> bytes:
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(3 + 5 * i)
    raise RuntimeError(f"{url}: {last}")


def fred(sid: str, start: str = "1990-01-01") -> dict:
    """{YYYY-MM: last valid value of the month} (monthly series: the month's value)."""
    rows = _get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={start}", accept="text/csv").decode().strip().splitlines()[1:]
    out = {}
    for line in rows:
        d, v = line.split(",")[:2]
        if v in (".", ""):
            continue
        out[d[:7]] = float(v)          # rows are in date order: the last of the month wins
    return out


def etf_bars(symbols: list, start: str = "2016-01-01") -> dict:
    from bot.opportunity.marketdata import AlpacaData
    prov = AlpacaData()
    return prov.daily_bars(symbols, start, datetime.now(timezone.utc))


def monthly_returns(bars: list) -> dict:
    last = {}
    for b in bars:
        last[b["d"][:7]] = b["c"]
    ms = sorted(last)
    return {ms[i]: last[ms[i]] / last[ms[i - 1]] - 1 for i in range(1, len(ms))}


def daily_returns(bars: list) -> dict:
    return {bars[i]["d"]: bars[i]["c"] / bars[i - 1]["c"] - 1 for i in range(1, len(bars)) if bars[i - 1]["c"]}


def auctions(days_back: int = 3650) -> list:
    """10-year notes and 30-year bonds from TreasuryDirect's securities web service, through PROJECT REALITY's reader
    (the approved host www.treasurydirect.gov; at most 250 auctions per security type, newest first)."""
    from bot.reality import treasury as TR
    doc = TR.fetch(days_back=days_back)
    out = []
    for r in doc.get("auctions") or []:
        term = (r.get("originalSecurityTerm") or r.get("securityTerm") or "").lower()
        if (term.startswith("10-year") or term.startswith("30-year")) and r.get("tips") != "Yes" and r.get("floatingRate") != "Yes":
            try:
                btc = float(r["bidToCoverRatio"])
            except (KeyError, TypeError, ValueError):
                continue
            out.append({"date": (r.get("auctionDate") or "")[:10], "term": "10-year" if term.startswith("10") else "30-year",
                        "btc": btc, "high_yield": r.get("highYield"), "cusip": r.get("cusip"), "reopening": r.get("reopening")})
    return out, doc.get("truncated_at_250") or []


def fetch(log=print) -> dict:
    DIR.mkdir(parents=True, exist_ok=True)
    res = {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "fred": {}, "monthly": {}, "daily": {},
           "auctions": [], "errors": [], "sources": {"fred": "fred.stlouisfed.org fredgraph CSV",
                                                      "etf": "Alpaca SIP daily bars, adjustment=all (licensed: not committed)",
                                                      "auctions": "TreasuryDirect securities web service (bot/reality/treasury.py, approved host)"}}
    for sid in PR.FRED:
        try:
            res["fred"][sid] = fred(sid)
            log(f"FRED {sid}: {len(res['fred'][sid])} months", flush=True)
        except Exception as e:  # noqa: BLE001
            res["errors"].append(f"FRED {sid}: {e}")
    event_syms = sorted(json.loads(p.read_text()).get("symbol") for p in (ROOT / "state" / "reality").glob("earnings_*.json"))
    try:
        bars = etf_bars(PR.ETFS + [s for s in event_syms if s not in PR.ETFS])
        for s in PR.ETFS + event_syms:
            b = bars.get(s) or []
            if not b:
                res["errors"].append(f"Alpaca {s}: no bars")
                continue
            res["monthly"][s] = monthly_returns(b)
            res["daily"][s] = daily_returns(b)
            log(f"ETF {s}: {len(b)} sessions from {b[0]['d']}", flush=True)
    except Exception as e:  # noqa: BLE001
        res["errors"].append(f"Alpaca ETF bars: {e}")
    try:
        res["auctions"], trunc = auctions()
        res["auctions_truncated_types"] = trunc
        log(f"Treasury auctions (10y, 30y): {len(res['auctions'])} (types cut at 250 rows: {trunc})", flush=True)
    except Exception as e:  # noqa: BLE001
        res["errors"].append(f"Treasury auctions: {e}")
    SERIES.write_text(json.dumps(res))
    return res


def load() -> dict:
    return json.loads(SERIES.read_text()) if SERIES.exists() else {}
