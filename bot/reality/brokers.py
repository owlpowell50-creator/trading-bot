"""
bot/reality/brokers.py - read-only access to the bots' Alpaca PAPER accounts, for accounting and verification.

This client can only read. It refuses any method but GET, any host but Alpaca's paper trading host and market-data
host, and any path outside a short allow-list (account, activities, positions, orders, calendar, clock, assets, bars,
quotes, trades, corporate actions, news). It has no method but GET, so the orders path can only be READ: it cannot
place, cancel or change an order.
Keys come from the environment (GitHub secrets) and are never written anywhere; account numbers are dropped from
everything this module returns.

Activities are mapped to ledger transactions (bot/reality/ledger.py) with the broker's activity id as the source id,
so fetching the same history twice adds nothing.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

PAPER = "https://paper-api.alpaca.markets"
DATA = "https://data.alpaca.markets"
ALLOWED = {PAPER: ("/v2/account", "/v2/positions", "/v2/calendar", "/v2/clock", "/v2/assets", "/v2/orders"),
           DATA: ("/v2/stocks/", "/v1/corporate-actions", "/v1beta1/corporate-actions", "/v1beta1/news")}
KEYS = {"long-term": ("APCA_API_KEY_ID", "APCA_API_SECRET_KEY"), "day-trader": ("APCA_DT_KEY_ID", "APCA_DT_SECRET_KEY")}
ACCOUNT_FIELDS = ("status", "currency", "cash", "equity", "last_equity", "portfolio_value", "long_market_value",
                  "short_market_value", "created_at")


# Alpaca account numbers look like two letters and seven letters/digits (fee descriptions end "... by <account>").
ACCOUNT_NO = re.compile(r"\b(?:by\s+)?P[A-Z][0-9A-Z]{7}\b")


def scrub(text: str | None) -> str:
    """Remove anything shaped like an account number from broker text before it is stored (the repo is public)."""
    t = re.sub(r"\s+by\s+[A-Z0-9]{6,12}\b", "", text or "")
    return ACCOUNT_NO.sub("[account]", t)


def find_account_numbers(text: str) -> list[str]:
    """For the safety check: account-number-shaped tokens that contain a digit (words like PARTIALLY do not)."""
    return [m.group(0) for m in re.finditer(r"\bP[A-Z][0-9A-Z]{7}\b", text) if any(ch.isdigit() for ch in m.group(0))]


class Refused(PermissionError):
    pass


class MissingKeys(RuntimeError):
    pass


class ReadOnlyAlpaca:
    def __init__(self, account: str, http=None, env=None):
        env = os.environ if env is None else env
        if account not in KEYS:
            raise Refused(f"unknown paper account {account!r}")
        k, s = KEYS[account]
        self.account, self._key, self._secret, self._http = account, env.get(k), env.get(s), http
        if not (self._key and self._secret) and http is None:
            raise MissingKeys(f"{k} / {s} are not set: this runs in GitHub, where the keys are secrets")

    def get(self, host: str, path: str, params: dict | None = None):
        if host not in ALLOWED:
            raise Refused(f"host {host} refused: only Alpaca's paper and market-data hosts are allowed")
        if not path.startswith(ALLOWED[host]):
            raise Refused(f"path {path} refused: not on the read-only allow-list")
        url = host + path + ("?" + urllib.parse.urlencode(params) if params else "")
        if self._http is not None:
            return self._http("GET", url)
        req = urllib.request.Request(url, method="GET", headers={"APCA-API-KEY-ID": self._key, "APCA-API-SECRET-KEY": self._secret})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    t = r.read().decode()
                    return json.loads(t) if t else {}
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 502, 503) and attempt < 2:
                    continue
                raise RuntimeError(f"GET {path}: HTTP {e.code} {e.read().decode()[:200]}") from None
        return {}

    # ---- the few reads accounting needs
    def account_summary(self) -> dict:
        a = self.get(PAPER, "/v2/account") or {}
        return {k: a.get(k) for k in ACCOUNT_FIELDS}          # no account number, ever

    def positions(self) -> dict:
        out = {}
        for p in self.get(PAPER, "/v2/positions") or []:
            out[p["symbol"]] = {"qty": float(p["qty"]) * (-1 if p.get("side") == "short" and float(p["qty"]) > 0 else 1),
                                "avg": float(p["avg_entry_price"]), "price": float(p.get("current_price") or 0) or None}
        return out

    def activities(self, after: str | None = None, page_size: int = 100, max_pages: int = 200) -> list[dict]:
        out, token = [], None
        for _ in range(max_pages):
            q = {"direction": "asc", "page_size": page_size}
            if after:
                q["after"] = after
            if token:
                q["page_token"] = token
            page = self.get(PAPER, "/v2/account/activities", q) or []
            if not page:
                break
            out += page
            if len(page) < page_size:
                break
            token = page[-1]["id"]
        return out


def market_data_client(http=None, env=None, prefer: str = "long-term") -> ReadOnlyAlpaca:
    """Bars, news, corporate actions and the exchange calendar are the same whichever paper account's key asks for
    them, so they are read with the first account whose keys are set (the preferred one first). One missing key then
    stops only that account's own records (its balance, positions and history never come from the other key)."""
    first = None
    for acct in [prefer] + [a for a in KEYS if a != prefer]:
        try:
            return ReadOnlyAlpaca(acct, http=http, env=env)
        except MissingKeys as e:
            first = first or e
    raise first


def _side(s: str) -> str:
    return "buy" if s in ("buy", "buy_to_cover") else "sell"


DIVIDEND_TYPES = {"DIV", "DIVCGL", "DIVCGS", "DIVFT", "DIVNRA", "DIVROC", "DIVTW", "DIVTXEX"}


def activity_to_tx(a: dict) -> tuple[dict | None, str | None]:
    """One broker activity -> (ledger transaction, None) or (None, reason it was not mapped)."""
    kind = a.get("activity_type")
    aid = a.get("id")
    if not aid:
        return None, "activity without an id"
    if kind == "FILL":
        return {"type": "FILL", "at": a["transaction_time"], "symbol": a["symbol"], "side": _side(a["side"]),
                "qty": float(a["qty"]), "price": float(a["price"]), "fee": 0.0, "source_id": aid, "broker_fill_id": aid,
                "meta": {"order_id": a.get("order_id"), "fill_type": a.get("type"), "broker_side": a.get("side")}}, None
    at = a.get("transaction_time") or (a.get("date") and f"{a['date'][:10]}T21:00:00Z")
    if not at:
        return None, f"{kind} without a date"
    amt = float(a.get("net_amount") or 0)
    base = {"at": at, "source_id": aid, "meta": {"activity_type": kind, "description": scrub(a.get("description"))[:120]}}
    if kind in DIVIDEND_TYPES:
        return {**base, "type": "DIVIDEND", "symbol": a.get("symbol"), "amount": amt, "broker_credited": True,
                "ca": {"rate": float(a["per_share_amount"]) if a.get("per_share_amount") else None}}, None
    if kind in ("FEE", "PTC", "CFEE", "DIVFEE"):
        return {**base, "type": "FEE", "symbol": a.get("symbol"), "amount": abs(amt)}, None
    if kind in ("PTR",):
        return {**base, "type": "INTEREST", "amount": amt}, None
    if kind in ("INT", "INTNRA", "INTTW"):
        return {**base, "type": "INTEREST", "amount": amt}, None
    if kind in ("CSD",) or (kind in ("JNLC", "TRANS") and amt > 0):
        return {**base, "type": "DEPOSIT", "amount": amt}, None
    if kind in ("CSW",) or (kind in ("JNLC", "TRANS") and amt < 0):
        return {**base, "type": "WITHDRAWAL", "amount": abs(amt)}, None
    return None, f"{kind} not mapped automatically (corporate actions need the security master): {scrub(a.get('description'))[:80]}"
