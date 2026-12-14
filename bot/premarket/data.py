"""Market data for the briefing. GET-only and path-allowlisted: this client cannot place, change or cancel an order.

Live (GitHub Actions, the day trader's read-only market-data keys APCA_DT_*, already used by the news agent):
  daily bars        data.alpaca.markets /v2/stocks/bars (SIP, split- and dividend-adjusted)
  pre-market quote  data.alpaca.markets /v2/stocks/snapshots (IEX, free)
  options           data.alpaca.markets /v1beta1/options/snapshots (free indicative feed: greeks, implied vol)
                    paper-api.alpaca.markets /v2/options/contracts (open interest; a GET on contract metadata)
  market calendar   paper-api.alpaca.markets /v2/calendar (holidays and early closes)
Offline fallback: data/loop/prices.csv (the research loop's daily OHLC for 63 ETFs, VIX and VIX3M), then
data/history.csv (closes only). Every result says where it came from.
"""
from __future__ import annotations

import csv
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_HOST = "https://data.alpaca.markets"
PAPER_HOST = "https://paper-api.alpaca.markets"
ALLOWED = ("/v2/stocks/bars", "/v2/stocks/snapshots", "/v1beta1/options/snapshots/", "/v2/options/contracts",
           "/v2/calendar")
LOOP_PRICES = ROOT / "data" / "loop" / "prices.csv"
HISTORY = ROOT / "data" / "history.csv"


class NotAllowed(PermissionError):
    pass


class ReadOnly:
    """GET on an allowlisted path, nothing else. `http` is a fake for tests: fn(url) -> dict."""

    def __init__(self, key=None, secret=None, http=None):
        self.key = key if key is not None else os.environ.get("APCA_DT_KEY_ID", "")
        self.secret = secret if secret is not None else os.environ.get("APCA_DT_SECRET_KEY", "")
        self._fake = http

    @property
    def usable(self) -> bool:
        return bool(self._fake) or bool(self.key and self.secret)

    def get(self, host: str, path: str, query: dict | None = None) -> dict:
        if host not in (DATA_HOST, PAPER_HOST):
            raise NotAllowed(f"host {host} is not one the briefing reads")
        if not path.startswith(ALLOWED) or "/orders" in path or "/positions" in path:
            raise NotAllowed(f"path {path} is not on the briefing's read-only list")
        url = host + path + ("?" + urllib.parse.urlencode(query) if query else "")
        if self._fake:
            return self._fake(url)
        if not self.usable:
            raise NotAllowed("no market-data keys in this environment")
        req = urllib.request.Request(url, method="GET", headers={"APCA-API-KEY-ID": self.key,
                                                                 "APCA-API-SECRET-KEY": self.secret})
        for k in range(3):
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    t = r.read().decode()
                    return json.loads(t) if t else {}
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 502, 503, 504) and k < 2:
                    time.sleep(3 * (k + 1)); continue
                raise RuntimeError(f"Alpaca GET {path}: HTTP {e.code}") from e
            except urllib.error.URLError:
                if k < 2:
                    time.sleep(3 * (k + 1)); continue
                raise
        return {}


# ------------------------------------------------------------------------------------------------ daily bars
def bars_alpaca(api: ReadOnly, symbols: list[str], start: str, end: str) -> dict:
    """{symbol: [{date, o, h, l, c, v}]} oldest first, bars dated before `end` only (no part of today)."""
    out: dict[str, list] = {}
    for i in range(0, len(symbols), 50):
        q = {"symbols": ",".join(symbols[i:i + 50]), "timeframe": "1Day", "adjustment": "all", "feed": "sip",
             "start": f"{start}T00:00:00Z", "end": f"{end}T00:00:00Z", "limit": 10000, "sort": "asc"}
        token = None
        while True:
            if token:
                q["page_token"] = token
            r = api.get(DATA_HOST, "/v2/stocks/bars", q) or {}
            for s, bars in (r.get("bars") or {}).items():
                out.setdefault(s, []).extend({"date": b["t"][:10], "o": float(b["o"]), "h": float(b["h"]),
                                              "l": float(b["l"]), "c": float(b["c"]), "v": float(b.get("v") or 0)}
                                             for b in bars)
            token = r.get("next_page_token")
            if not token:
                break
    return {s: [b for b in v if b["date"] < end] for s, v in out.items()}


def bars_files(symbols: list[str], end: str) -> tuple[dict, dict]:
    """Offline fallback. Returns (bars, source per symbol). No volume in these files."""
    out: dict[str, list] = {}
    src: dict[str, str] = {}
    want = set(symbols)
    if LOOP_PRICES.exists():
        with LOOP_PRICES.open() as f:
            for r in csv.DictReader(f):
                s = r["symbol"]
                if s in want and r["date"] < end:
                    try:
                        out.setdefault(s, []).append({"date": r["date"], "o": float(r["open"]), "h": float(r["high"]),
                                                      "l": float(r["low"]), "c": float(r["close"]),
                                                      "v": None})
                        src[s] = "data/loop/prices.csv"
                    except (ValueError, KeyError):
                        continue
    if HISTORY.exists():
        with HISTORY.open() as f:
            for r in csv.DictReader(f):
                s = r["symbol"]
                if s in want and s not in src and r["date"] < end:
                    try:
                        c = float(r["adjclose"] or r["close"])
                    except (ValueError, KeyError):
                        continue
                    out.setdefault(s + "#h", []).append({"date": r["date"], "o": c, "h": c, "l": c, "c": c, "v": None})
        for k in [k for k in out if k.endswith("#h")]:
            s = k[:-2]
            out[s] = out.pop(k)
            src[s] = "data/history.csv (closes only)"
    for s in out:
        out[s].sort(key=lambda b: b["date"])
    return out, src


def series(symbol: str, end: str) -> list[tuple[str, float]]:
    """(date, close) of one series in data/loop/prices.csv before `end`, e.g. ^VIX and ^VIX3M."""
    if not LOOP_PRICES.exists():
        return []
    with LOOP_PRICES.open() as f:
        rows = [(r["date"], float(r["close"])) for r in csv.DictReader(f)
                if r["symbol"] == symbol and r["date"] < end and r["close"]]
    return sorted(rows)


# ------------------------------------------------------------------------------------------------ quotes, calendar
def premarket(api: ReadOnly, symbols: list[str]) -> dict:
    """{symbol: {price, at}} latest IEX trade (includes pre-market trades from 08:00 New York)."""
    out = {}
    for i in range(0, len(symbols), 100):
        r = api.get(DATA_HOST, "/v2/stocks/snapshots", {"symbols": ",".join(symbols[i:i + 100]), "feed": "iex"}) or {}
        for s, snap in r.items():
            t = (snap or {}).get("latestTrade") or {}
            if t.get("p"):
                out[s] = {"price": float(t["p"]), "at": t.get("t")}
    return out


def calendar(api: ReadOnly, start: str, end: str) -> list[dict]:
    """[{date, open, close}] trading sessions (New York times) from the broker's market calendar."""
    r = api.get(PAPER_HOST, "/v2/calendar", {"start": start, "end": end})
    return [{"date": d["date"], "open": d["open"], "close": d["close"]} for d in (r or [])] if isinstance(r, list) else []


# ------------------------------------------------------------------------------------------------ options
def option_chain(api: ReadOnly, underlying: str, spot: float, day: str, horizon_end: str, band: float = 0.12) -> list[dict]:
    """Contracts expiring from `day` to `horizon_end` with strikes within +-band of spot:
    [{symbol, type, strike, expiry, oi, oi_date, iv, gamma, delta}]."""
    lo, hi = round(spot * (1 - band), 2), round(spot * (1 + band), 2)
    contracts: dict[str, dict] = {}
    q = {"underlying_symbols": underlying, "expiration_date_gte": day, "expiration_date_lte": horizon_end,
         "strike_price_gte": lo, "strike_price_lte": hi, "limit": 10000}
    token = None
    for _ in range(20):
        if token:
            q["page_token"] = token
        r = api.get(PAPER_HOST, "/v2/options/contracts", q) or {}
        for c in r.get("option_contracts") or []:
            try:
                contracts[c["symbol"]] = {"symbol": c["symbol"], "type": c["type"], "strike": float(c["strike_price"]),
                                          "expiry": c["expiration_date"],
                                          "oi": float(c["open_interest"]) if c.get("open_interest") not in (None, "") else None,
                                          "oi_date": c.get("open_interest_date"), "iv": None, "gamma": None, "delta": None}
            except (KeyError, ValueError, TypeError):
                continue
        token = r.get("next_page_token")
        if not token:
            break
    q = {"feed": "indicative", "expiration_date_gte": day, "expiration_date_lte": horizon_end,
         "strike_price_gte": lo, "strike_price_lte": hi, "limit": 1000}
    token = None
    for _ in range(30):
        if token:
            q["page_token"] = token
        r = api.get(DATA_HOST, f"/v1beta1/options/snapshots/{underlying}", q) or {}
        for sym, snap in (r.get("snapshots") or {}).items():
            c = contracts.get(sym)
            if not c:
                continue
            g = (snap or {}).get("greeks") or {}
            c["iv"] = snap.get("impliedVolatility")
            c["gamma"] = g.get("gamma")
            c["delta"] = g.get("delta")
        token = r.get("next_page_token")
        if not token:
            break
    return list(contracts.values())
