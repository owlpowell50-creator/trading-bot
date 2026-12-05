"""
bot/reality/fetch.py - the GitHub-side reads PROJECT REALITY needs (keys exist only as GitHub secrets).

Every read goes through bot/reality/brokers.ReadOnlyAlpaca (GET only, paper and market-data hosts only) or SEC EDGAR.
What is saved: the accounts' activity histories mapped to ledger transactions (no account numbers), the market
calendar, corporate actions for the bots' instruments, and SEC filing metadata. Market prices are NOT saved
(licensing): jobs that need bars use them inside the run and keep only derived results and content hashes.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from ..config import US_INSTRUMENTS
from ..data import ROOT
from . import brokers as BR

OUT = ROOT / "state" / "reality"
DT_SYMBOLS = ["SPY", "QQQ", "COST", "V"]


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _write(name: str, obj) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / name
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    tmp.replace(p)
    return p


def accounts(env=None, http=None) -> dict:
    """Both paper accounts: summary (no account number), positions, full activity history mapped to transactions."""
    out = {}
    for acct in BR.KEYS:
        try:
            api = BR.ReadOnlyAlpaca(acct, http=http, env=env)
        except BR.MissingKeys as e:
            out[acct] = {"status": "BLOCKED", "why": str(e)}
            continue
        summ = api.account_summary()
        start = (datetime.fromisoformat(summ["created_at"].replace("Z", "+00:00")) - timedelta(days=1)).date().isoformat() \
            if summ.get("created_at") else "2026-11-01"
        acts = api.activities(after=start)
        txs, unmapped, counts = [], [], {}
        for a in acts:
            counts[a.get("activity_type")] = counts.get(a.get("activity_type"), 0) + 1
            tx, why = BR.activity_to_tx(a)
            if tx:
                txs.append(tx)
            else:
                unmapped.append(why)
        if summ.get("created_at"):
            # the opening balance of a paper account is not an activity: it is the account's starting equity
            first_cash = [t for t in txs if t["type"] == "DEPOSIT"]
            if not first_cash:
                txs.insert(0, {"type": "DEPOSIT", "at": summ["created_at"], "amount": 100_000.0, "source_id": "paper-opening-balance",
                               "meta": {"evidence": "Alpaca paper accounts open with 100,000 (no deposit activity); time = created_at"}})
        h = {"fetched_at": now(), "account": summ, "positions": api.positions(), "transactions": txs,
             "unmapped": unmapped, "activity_counts": counts, "activities": len(acts),
             "source": "Alpaca paper API, read-only (GET /v2/account, /v2/positions, /v2/account/activities)"}
        _write(f"broker_{acct}.json", h)
        out[acct] = {"status": "OK", "activities": len(acts), "counts": counts, "unmapped": len(unmapped)}
    return out


def calendar(env=None, http=None, start: str = "2015-01-01", end: str = "2027-12-31") -> dict:
    try:
        api = BR.ReadOnlyAlpaca("long-term", http=http, env=env)
    except BR.MissingKeys as e:
        return {"status": "BLOCKED", "why": str(e)}
    rows = api.get(BR.PAPER, "/v2/calendar", {"start": start, "end": end}) or []
    sessions = [{"date": r["date"], "open": r["open"], "close": r["close"]} for r in rows]
    _write("calendar.json", {"fetched_at": now(), "source": "Alpaca /v2/calendar (NYSE sessions, New York times)",
                             "start": start, "end": end, "sessions": sessions})
    return {"status": "OK", "sessions": len(sessions)}


def corporate_actions(env=None, http=None, symbols=None, start: str = "2024-01-01", end: str | None = None) -> dict:
    """All corporate-action types Alpaca reports for these symbols, a year at a time, with the request kept."""
    try:
        api = BR.ReadOnlyAlpaca("long-term", http=http, env=env)
    except BR.MissingKeys as e:
        return {"status": "BLOCKED", "why": str(e)}
    syms = sorted(set(symbols or ([v["symbol"] for v in US_INSTRUMENTS.values()] + DT_SYMBOLS)))
    end = end or date.today().isoformat()
    acts, errors, a = {}, [], date.fromisoformat(start)
    stop = date.fromisoformat(end)
    while a <= stop:
        b = min(stop, date(a.year, 12, 31))
        token = None
        for _ in range(50):
            q = {"symbols": ",".join(syms), "start": a.isoformat(), "end": b.isoformat(), "limit": 1000}
            if token:
                q["page_token"] = token
            try:
                r = api.get(BR.DATA, "/v1/corporate-actions", q) or {}
            except RuntimeError as e:
                errors.append(f"{a}..{b}: {str(e)[:160]}")
                break
            for kind, items in (r.get("corporate_actions") or {}).items():
                for it in items or []:
                    acts.setdefault(kind, []).append(it)
            token = r.get("next_page_token")
            if not token:
                break
        a = b + timedelta(days=1)
    _write("corporate_actions.json", {"fetched_at": now(), "source": "Alpaca market data GET /v1/corporate-actions",
                                      "request": {"symbols": syms, "start": start, "end": end}, "actions": acts, "errors": errors})
    return {"status": "OK" if not errors else "PARTIAL", "kinds": {k: len(v) for k, v in acts.items()}, "errors": errors}


def sec_get(url: str) -> dict:
    ua = os.environ.get("SEC_USER_AGENT") or "Financial Brain research bot (contact via GitHub repository owner)"
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept-Encoding": "identity"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode())
        except Exception:                                # noqa: BLE001 - retried, then raised
            if attempt == 3:
                raise
            time.sleep(1.5 * (attempt + 1))
    return {}


def bars(api: BR.ReadOnlyAlpaca, symbol: str, start: str, end: str, timeframe: str = "5Min", adjustment: str = "raw",
         feed: str = "sip") -> tuple[list[dict], str]:
    """Bars for one symbol (used inside the run, never saved) and the SHA-256 of their content, so a later run can
    prove it replayed the same data."""
    out, token = [], None
    for _ in range(100):
        q = {"timeframe": timeframe, "start": start, "end": end, "adjustment": adjustment, "feed": feed, "limit": 10000}
        if token:
            q["page_token"] = token
        r = api.get(BR.DATA, f"/v2/stocks/{symbol}/bars", q) or {}
        out += r.get("bars") or []
        token = r.get("next_page_token")
        if not token:
            break
    h = hashlib.sha256(json.dumps(out, sort_keys=True).encode()).hexdigest()
    return out, h
