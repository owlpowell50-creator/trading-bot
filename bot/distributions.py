"""
distributions.py - fund payouts the paper broker never credits (REPORTING ONLY).

Alpaca's paper accounts do not simulate dividends: on the ex-date a fund's price drops by the payout, but no cash
arrives. A real account would get the cash, so the long-term bot's paper equity understates what its rule earns.
The biggest case so far: PDBC went ex on 3 Dec 2026 with a payout of about $4.30 a share, about $5,500 on the
bot's 1,281 shares (5.7% of the account), which the paper account will never pay.

This module keeps a ledger of those payouts in state/distributions.json and gives an adjusted equity: broker equity
plus every payout owed so far, held as cash (not reinvested, so it slightly understates a real account too).

It never feeds the kill switch, the combined limit, the drawdown halt, the rebalance or any order. Risk always uses
what the broker shows; the adjusted figure is only printed next to it in the notes and the scoreboard.

Payout amounts come from Alpaca's corporate-actions data (GET /v1/corporate-actions, the same keys); the shares
held on each ex-date are rebuilt from the account's own filled orders.
"""
from __future__ import annotations

import json
import urllib.parse
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from .data import ROOT

FILE = ROOT / "state" / "distributions.json"
NY = ZoneInfo("America/New_York")
START = "2026-11-12"                       # the long-term paper account's first day


def load(path=None) -> dict:
    p = path or FILE
    try:
        return json.loads(p.read_text())
    except Exception:  # noqa: BLE001
        return {"entries": [], "note": "Fund payouts the paper broker does not credit. Reporting only - never a risk input."}


def owed(upto: str | None = None, path=None, led: dict | None = None) -> float:
    """$ of payouts with an ex-date on or before `upto` (all of them if None)."""
    led = led if led is not None else load(path)
    return float(sum(e["amount"] for e in led.get("entries", []) if upto is None or e["ex_date"] <= upto))


def fetch_actions(data_call, symbols, start: str, end: str) -> list:
    """Cash payouts for these symbols whose processing date falls in [start, end]. Pages through the results."""
    out, token = [], None
    types = "cash_dividend,capital_gains_distribution"
    for _ in range(20):
        q = {"symbols": ",".join(sorted(symbols)), "types": types, "start": start, "end": end, "limit": 1000}
        if token:
            q["page_token"] = token
        try:
            r = data_call("GET", "/v1/corporate-actions?" + urllib.parse.urlencode(q))
        except RuntimeError as e:
            if "HTTP 4" in str(e) and "capital_gains" in types:        # an API without that type: ask for dividends only
                types = "cash_dividend"
                continue
            raise
        for kind, items in (r.get("corporate_actions") or {}).items():
            for it in items or []:
                if it.get("ex_date") and it.get("rate") is not None and it.get("symbol") in symbols:
                    out.append({"id": it.get("id"), "symbol": it["symbol"], "ex_date": it["ex_date"],
                                "payable_date": it.get("payable_date"), "rate": float(it["rate"]), "kind": kind,
                                "special": bool(it.get("special"))})
        token = r.get("next_page_token")
        if not token:
            break
    return out


def shares_on(orders, symbol: str, ex_date: str) -> float:
    """Shares of `symbol` held at the close before `ex_date`, from filled orders (New York dates)."""
    q = 0.0
    for o in orders:
        if o.get("symbol") != symbol or not o.get("filled_at"):
            continue
        t = datetime.fromisoformat(o["filled_at"].replace("Z", "+00:00")).astimezone(NY).date().isoformat()
        if t < ex_date:
            q += float(o.get("filled_qty") or 0) * (1 if o.get("side") == "buy" else -1)
    return max(q, 0.0)


def update(data_call, snap: dict, today: str, path=None, lookback_days: int = 45) -> list:
    """Add every payout with an ex-date in the last `lookback_days` (and on or before today) on shares the account
    held. Idempotent: an entry is never added twice. Returns the new entries."""
    p = path or FILE
    led = load(p)
    have = {(e["symbol"], e["ex_date"]) for e in led["entries"]}
    orders = snap.get("orders") or []
    syms = {o["symbol"] for o in orders if o.get("symbol")} | {x["symbol"] for x in snap.get("positions") or []}
    if not syms:
        return []
    start = max(START, (date.fromisoformat(today) - timedelta(days=lookback_days)).isoformat())
    end = (date.fromisoformat(today) + timedelta(days=60)).isoformat()   # processing can come after the ex-date
    new = []
    for a in fetch_actions(data_call, syms, start, end):
        if a["ex_date"] > today or a["ex_date"] < START or (a["symbol"], a["ex_date"]) in have:
            continue
        q = shares_on(orders, a["symbol"], a["ex_date"])
        if q <= 0:
            continue
        e = dict(a, shares=round(q, 6), amount=round(q * a["rate"], 2), added=today)
        led["entries"].append(e)
        have.add((a["symbol"], a["ex_date"]))
        new.append(e)
    led["entries"].sort(key=lambda e: (e["ex_date"], e["symbol"]))
    led["updated"] = today
    led["owed_total"] = round(owed(led=led), 2)
    p.write_text(json.dumps(led, indent=1))
    return new


def adjusted_series(rows, path=None):
    """[(date, equity)] -> [(date, equity + payouts owed by that date)]."""
    led = load(path)
    return [(d, e + owed(d, led=led)) for d, e in rows]
