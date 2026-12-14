"""Option chains and the paper accounts' options level from Alpaca. GET-only and path-allowlisted: this client
cannot place, change or cancel an order, and it never returns an account number.

Runs in GitHub Actions with the read-only market-data keys already used by the news agent and the pre-market
briefing (APCA_DT_KEY_ID / APCA_DT_SECRET_KEY; the long-term account's APCA_API_KEY_ID when it is set). Hosts already in
use by the repository: data.alpaca.markets and paper-api.alpaca.markets. No new service.

  contracts     paper-api /v2/options/contracts       strikes, expiries, open interest (metadata)
  snapshots     data      /v1beta1/options/snapshots  latest bid/ask (free "indicative" feed: delayed, modified),
                                                      Alpaca's own implied vol and greeks (used only as a cross-check)
  spot          data      /v2/stocks/snapshots        last trade of the underlying
  account       paper-api /v2/account                 ONLY the options fields are kept (see options_level)

Nothing from the feed is committed: the surface files hold derived numbers (implied vols, forwards, fit
summaries), never bids, asks or trades.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

DATA_HOST = "https://data.alpaca.markets"
PAPER_HOST = "https://paper-api.alpaca.markets"
ALLOWED = ("/v2/options/contracts", "/v1beta1/options/snapshots/", "/v2/stocks/snapshots", "/v2/account")
ACCOUNT_FIELDS = ("options_approved_level", "options_trading_level", "options_buying_power", "status",
                  "trading_blocked", "shorting_enabled", "multiplier")


class NotAllowed(PermissionError):
    pass


class ReadOnly:
    """GET on an allowlisted path, nothing else. `http` is a fake for tests: fn(url) -> dict."""

    def __init__(self, key=None, secret=None, http=None, env=("APCA_DT_KEY_ID", "APCA_DT_SECRET_KEY")):
        self.key = key if key is not None else os.environ.get(env[0], "")
        self.secret = secret if secret is not None else os.environ.get(env[1], "")
        self._fake = http

    @property
    def usable(self) -> bool:
        return bool(self._fake) or bool(self.key and self.secret)

    def get(self, host: str, path: str, query: dict | None = None) -> dict:
        if host not in (DATA_HOST, PAPER_HOST):
            raise NotAllowed(f"host {host} is not one this tool reads")
        if path != "/v2/account" and not path.startswith(ALLOWED[:3]):
            raise NotAllowed(f"path {path} is not on the read-only list")
        if any(x in path for x in ("/orders", "/positions", "/activities", "/exercise")):
            raise NotAllowed(f"path {path} is not on the read-only list")
        url = host + path + ("?" + urllib.parse.urlencode(query) if query else "")
        if self._fake:
            return self._fake(url)
        if not self.usable:
            raise NotAllowed("no Alpaca keys in this environment")
        req = urllib.request.Request(url, method="GET", headers={"APCA-API-KEY-ID": self.key,
                                                                 "APCA-API-SECRET-KEY": self.secret})
        for k in range(3):
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    t = r.read().decode()
                    return json.loads(t) if t else {}
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 502, 503, 504) and k < 2:
                    time.sleep(3 * (k + 1))
                    continue
                raise RuntimeError(f"Alpaca GET {path}: HTTP {e.code}") from e
            except urllib.error.URLError:
                if k < 2:
                    time.sleep(3 * (k + 1))
                    continue
                raise
        return {}


def spot(api: ReadOnly, symbol: str) -> float | None:
    r = api.get(DATA_HOST, "/v2/stocks/snapshots", {"symbols": symbol, "feed": "iex"}) or {}
    s = r.get(symbol) or {}
    for k, f in (("latestTrade", "p"), ("dailyBar", "c"), ("prevDailyBar", "c")):
        v = (s.get(k) or {}).get(f)
        if v:
            return float(v)
    return None


def option_chain(api: ReadOnly, underlying: str, s0: float, day: str, last_expiry: str, band: float = 0.30,
                 max_pages: int = 60) -> list[dict]:
    """[{symbol, type, strike, expiry, oi, bid, ask, alpaca_iv}] for expiries day..last_expiry and strikes within
    +-band of s0. bid/ask stay in memory only."""
    lo, hi = round(s0 * (1 - band), 2), round(s0 * (1 + band), 2)
    out: dict[str, dict] = {}
    q = {"underlying_symbols": underlying, "expiration_date_gte": day, "expiration_date_lte": last_expiry,
         "strike_price_gte": lo, "strike_price_lte": hi, "limit": 10000}
    token = None
    for _ in range(max_pages):
        if token:
            q["page_token"] = token
        r = api.get(PAPER_HOST, "/v2/options/contracts", q) or {}
        for c in r.get("option_contracts") or []:
            try:
                out[c["symbol"]] = {"symbol": c["symbol"], "type": c["type"], "strike": float(c["strike_price"]),
                                    "expiry": c["expiration_date"],
                                    "oi": float(c["open_interest"]) if c.get("open_interest") not in (None, "") else None,
                                    "bid": None, "ask": None, "alpaca_iv": None}
            except (KeyError, TypeError, ValueError):
                continue
        token = r.get("next_page_token")
        if not token:
            break
    q = {"feed": "indicative", "expiration_date_gte": day, "expiration_date_lte": last_expiry,
         "strike_price_gte": lo, "strike_price_lte": hi, "limit": 1000}
    token = None
    for _ in range(max_pages):
        if token:
            q["page_token"] = token
        r = api.get(DATA_HOST, f"/v1beta1/options/snapshots/{underlying}", q) or {}
        for sym, snap in (r.get("snapshots") or {}).items():
            c = out.get(sym)
            if not c:
                continue
            lq = (snap or {}).get("latestQuote") or {}
            c["bid"], c["ask"] = lq.get("bp"), lq.get("ap")
            c["alpaca_iv"] = (snap or {}).get("impliedVolatility")
        token = r.get("next_page_token")
        if not token:
            break
    return list(out.values())


def options_level(api: ReadOnly) -> dict:
    """The account's options fields and nothing else (no account number, no balances beyond options buying power)."""
    r = api.get(PAPER_HOST, "/v2/account") or {}
    return {k: r.get(k) for k in ACCOUNT_FIELDS}


LEVELS = {0: "options disabled", 1: "covered calls and cash-secured puts",
          2: "level 1 plus buying calls and puts (long options)",
          3: "level 2 plus spreads (multi-leg, defined risk)"}
