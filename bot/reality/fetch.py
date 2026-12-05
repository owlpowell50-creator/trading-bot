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


VALIDATION_SYMBOLS = ["NVDA", "AAPL", "META", "FB", "GOOGL", "GOOG", "TWTR"]
VALIDATION_CIKS = {"NVDA": 1045810, "AAPL": 320193, "META": 1326801, "GOOGL": 1652044, "TWTR": 1418091}


def corporate_actions(env=None, http=None, symbols=None, start: str = "2024-01-01", end: str | None = None,
                      name: str = "corporate_actions.json") -> dict:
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
    _write(name, {"fetched_at": now(), "source": "Alpaca market data GET /v1/corporate-actions",
                                      "request": {"symbols": syms, "start": start, "end": end}, "actions": acts, "errors": errors})
    return {"status": "OK" if not errors else "PARTIAL", "kinds": {k: len(v) for k, v in acts.items()}, "errors": errors}


def sec_get(url: str) -> dict:
    """SEC EDGAR JSON with the news agent's contact User-Agent (bot/news/sources.http_get), politely paced."""
    from ..news.sources import http_get
    time.sleep(0.15)                                     # well under the SEC's 10 requests a second
    st, body = http_get(url, "application/json", timeout=60)
    if st != 200:
        raise RuntimeError(f"SEC {url}: HTTP {st}")
    return json.loads(body)


PIT_CONCEPTS = {"us-gaap:Revenues", "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax", "us-gaap:NetIncomeLoss",
                "us-gaap:EarningsPerShareDiluted", "us-gaap:EarningsPerShareBasic", "us-gaap:OperatingIncomeLoss",
                "us-gaap:Assets", "us-gaap:Liabilities", "us-gaap:StockholdersEquity",
                "us-gaap:NetCashProvidedByUsedInOperatingActivities", "us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding",
                "dei:EntityCommonStockSharesOutstanding"}


def edgar_clock(max_ciks: int = 6) -> dict:
    """Which clock EDGAR's acceptanceDateTime uses: compare it with the same filings' times in the EDGAR 8-K Atom
    feed (which carries an explicit UTC offset), as stored by the news agent in state/news/events.json."""
    from . import pit as P
    ev = json.loads((ROOT / "state" / "news" / "events.json").read_text(encoding="utf-8")).get("events") or []
    wanted = {}
    for e in ev if isinstance(ev, list) else ev.values():
        for a in e.get("articles", []):
            url = a.get("url") or ""
            if "/edgar/data/" in url and a.get("provider_id") and a.get("published_at"):
                cik = int(url.split("/edgar/data/")[1].split("/")[0])
                wanted.setdefault(cik, {})[a["provider_id"]] = a["published_at"]
    pairs, examples = [], []
    for cik in sorted(wanted)[:max_ciks]:
        try:
            sub = sec_get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
        except RuntimeError as e:
            examples.append({"cik": cik, "error": str(e)[:120]})
            continue
        acc = P.accession_times(sub)
        for accn, feed_t in wanted[cik].items():
            if accn in acc and acc[accn]["accepted_raw"]:
                pairs.append((acc[accn]["accepted_raw"], feed_t))
                examples.append({"cik": cik, "accession": accn, "acceptanceDateTime": acc[accn]["accepted_raw"], "atom_feed_time": feed_t})
    res = P.check_acceptance_clock(pairs)
    out = {"checked_at": now(), **res, "examples": examples[:12],
           "method": "EDGAR submissions acceptanceDateTime vs the EDGAR 8-K Atom feed's <updated> (explicit offset) for the same accession"}
    if res["clock"] != "unverified":
        _write("edgar_acceptance_clock.json", out)
    return out


def company_pit(cik: int, concepts=None) -> dict:
    """Point-in-time records for one company: companyfacts joined to each filing's acceptance time."""
    from . import pit as P
    sub = sec_get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
    pages = []
    for f in ((sub.get("filings") or {}).get("files") or []):
        try:
            pages.append(sec_get("https://data.sec.gov/submissions/" + f["name"]))
        except RuntimeError:
            pass
    acc = P.accession_times(sub, pages)
    cf = sec_get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")
    ing = now()
    recs = P.from_companyfacts(cf, acc, ing, P.Calendar(), P.acceptance_clock(), concepts or PIT_CONCEPTS)
    joined = sum(1 for r in recs if r.get("accepted_raw"))
    changed = [r for r in recs if r.get("changed_from_previous")]
    filings = {a: v for a, v in acc.items() if v.get("form") in ("10-K", "10-Q", "8-K", "10-K/A", "10-Q/A", "8-K/A", "20-F", "6-K")}
    obj = {"fetched_at": ing, "cik": cik, "entity": sub.get("name"), "tickers": sub.get("tickers"), "exchanges": sub.get("exchanges"),
           "sic": sub.get("sic"), "sicDescription": sub.get("sicDescription"), "formerNames": sub.get("formerNames"),
           "fiscalYearEnd": sub.get("fiscalYearEnd"), "acceptance_clock": P.acceptance_clock(),
           "records": recs, "filings": filings,
           "stats": {"records": len(recs), "with_acceptance_time": joined, "revisions_with_a_changed_value": len(changed),
                     "filings_known": len(acc)},
           "source": "SEC EDGAR submissions + companyfacts (public domain)"}
    (OUT / "pit").mkdir(parents=True, exist_ok=True)
    _write(f"pit/CIK{cik:010d}.json", obj)
    return {"cik": cik, "entity": obj["entity"], **obj["stats"]}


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


def issuers(ciks: dict) -> dict:
    """Issuer identity from SEC submissions: current name, former names with dates, tickers, share-class exchanges."""
    out = {}
    for sym, cik in ciks.items():
        try:
            s = sec_get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
        except RuntimeError as e:
            out[sym] = {"cik": cik, "error": str(e)[:120]}
            continue
        out[sym] = {"cik": cik, "name": s.get("name"), "formerNames": s.get("formerNames"), "tickers": s.get("tickers"),
                    "exchanges": s.get("exchanges"), "sic": s.get("sic"), "sicDescription": s.get("sicDescription"),
                    "entityType": s.get("entityType")}
    _write("issuers_validation.json", {"fetched_at": now(), "source": "SEC EDGAR submissions (public domain)", "issuers": out})
    return {k: v.get("name") or v.get("error") for k, v in out.items()}
