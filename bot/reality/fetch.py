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
import re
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
    """Both paper accounts: summary (no account number), positions, full activity history mapped to transactions.

    One account that cannot be read (keys missing, keys refused with HTTP 401, the broker down) is BLOCKED with the
    reason and the other is still read: from 14 to 18 Dec 2026 a refused long-term key stopped the whole daily run
    here, five sessions in a row. Nothing is written for an unread account; its older file stays on disk, and the
    accounting history does not count it for the session (fresh.accounting_history)."""
    out = {}
    for acct in BR.KEYS:
        try:
            api = BR.ReadOnlyAlpaca(acct, http=http, env=env)
        except BR.MissingKeys as e:
            out[acct] = {"status": "BLOCKED", "why": str(e)}
            continue
        try:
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
        except Exception as e:                            # noqa: BLE001 - reported; the other account is still read
            out[acct] = {"status": "BLOCKED", "why": BR.scrub(f"{type(e).__name__}: {e}")[:240]}
    return out


def unread(accounts_result: dict) -> list[str]:
    """The paper accounts the run could not read. The daily run finishes its other steps, saves them, and then ends
    failed when this is not empty, so a missing or refused key is seen the same day."""
    return [a for a, v in accounts_result.items() if isinstance(v, dict) and v.get("status") != "OK"]


def calendar(env=None, http=None, start: str = "2015-01-01", end: str = "2027-12-31") -> dict:
    try:
        api = BR.market_data_client(http=http, env=env)     # the exchange calendar is the same from either paper key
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
        api = BR.market_data_client(http=http, env=env)     # market data: either paper key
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


def _strip_html(b: bytes) -> str:
    import html as H
    t = b.decode("utf-8", "replace")
    t = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", H.unescape(t))


def release_numbers(cik: int, accn: str) -> dict:
    """Revenue and revenue guidance from an 8-K's press-release exhibit (EX-99.1). Only numbers and the document's
    address are kept, never the text."""
    from ..news.sources import http_get
    from .events import parse_release
    base = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn.replace('-', '')}/"
    st, body = http_get(base + "index.json", "application/json")
    if st != 200:
        return {"error": f"filing index HTTP {st}"}
    items = (json.loads(body).get("directory") or {}).get("item") or []
    names = [i["name"] for i in items if i["name"].lower().endswith((".htm", ".html", ".txt"))]
    ex = [n for n in names if re.search(r"ex-?99|exhibit99|ex99|press|pr\.htm|q\dfy\d\dpr", n.lower())] or names
    for n in ex[:3]:
        time.sleep(0.15)
        st, doc = http_get(base + n, "text/html")
        if st != 200:
            continue
        found = parse_release(_strip_html(doc))
        if found:
            return {"document": base + n, **found}
    return {"document": base + (ex[0] if ex else ""), "note": "no revenue or guidance sentence in the common form"}


def capped_end(end: str, at: datetime | None = None) -> str:
    """Alpaca's free plan refuses SIP data of the last 15 minutes ("subscription does not permit querying recent SIP
    data"), also when a request merely ENDS in that window or in the future. An end later than 20 minutes ago becomes
    20 minutes ago; an earlier end is returned as it was given."""
    at = at or datetime.now(timezone.utc)
    lim = at - timedelta(minutes=20)
    e = datetime.fromisoformat(end.replace("Z", "+00:00"))
    if e.tzinfo is None:
        e = e.replace(tzinfo=timezone.utc)
    return end if e <= lim else lim.strftime("%Y-%m-%dT%H:%M:%SZ")


def reactions(api, symbol: str, times: list[str], at: datetime | None = None) -> dict:
    """Close-to-close reaction to each release time, the symbol and SPY (split- and dividend-adjusted daily bars,
    used inside the run and never saved): last close at or before the release -> close of the first session after it.
    For a release of the last few days the request stops 20 minutes ago (see capped_end), and a session that has not
    closed yet (before 16:20 New York on its day) is not used as a close."""
    from datetime import datetime as DT
    from zoneinfo import ZoneInfo
    ny = ZoneInfo("America/New_York")
    if not times:
        return {}
    at = at or datetime.now(timezone.utc)
    a = (min(times)[:10])
    b = max(times)[:10]
    start = (DT.fromisoformat(a) - timedelta(days=10)).date().isoformat()
    end = capped_end((DT.fromisoformat(b) + timedelta(days=10)).date().isoformat(), at)
    now_ny = at.astimezone(ny)
    closed = now_ny.date() if (now_ny.hour, now_ny.minute) >= (16, 20) else now_ny.date() - timedelta(days=1)
    closes = {}
    hashes = {}
    for s in (symbol, "SPY"):
        bars_, h = bars(api, s, start, end, timeframe="1Day", adjustment="all")
        hashes[s] = h
        days = [(DT.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(ny).date(), float(x["c"])) for x in bars_]
        closes[s] = [(d.isoformat(), c) for d, c in days if d <= closed]
    out = {}
    for t in times:
        tt = DT.fromisoformat(t.replace("Z", "+00:00")).astimezone(ny)
        cut = tt.date().isoformat() if tt.hour >= 16 else (tt.date() - timedelta(days=1)).isoformat()
        intraday = 9 * 60 + 30 <= tt.hour * 60 + tt.minute < 16 * 60
        r = {}
        for s in (symbol, "SPY"):
            before = [c for d, c in closes[s] if d <= cut]
            after = [c for d, c in closes[s] if d > cut]
            if before and after:
                r[s] = after[0] / before[-1] - 1
        if symbol in r and "SPY" in r:
            out[t] = {"return": r[symbol], "spy": r["SPY"], "abnormal": r[symbol] - r["SPY"],
                      "window": "last close at or before the release -> close of the next session",
                      "released_in_market_hours": intraday}
    return {"reactions": out, "bars_sha256": hashes, "adjustment": "all (splits and dividends)"}


def earnings(cik: int, symbol: str, n: int = 8) -> dict:
    """The last n earnings releases (8-K item 2.02) of one company: numbers from the press release, reactions, and
    each quarter's expectation check (guidance from the previous release; a seasonal model baseline; consensus refused)."""
    from . import events as E
    pit_file = OUT / "pit" / f"CIK{cik:010d}.json"
    d = json.loads(pit_file.read_text(encoding="utf-8"))
    rel = sorted([(v["accepted_raw"], a) for a, v in d["filings"].items() if v.get("form") == "8-K" and "2.02" in (v.get("items") or "")])[-n:]
    rows = []
    for acc_raw, accn in rel:
        nums = release_numbers(cik, accn)
        rows.append({"accession": accn, "at": acc_raw.replace(".000Z", "Z"), **nums})
    try:
        api = BR.market_data_client()                       # daily bars: either paper key
        rx = reactions(api, symbol, [r["at"] for r in rows])
    except (BR.MissingKeys, RuntimeError) as e:
        rx = {"reactions": {}, "error": str(e)[:160]}
    from .events import expectation_checks
    checks = expectation_checks(symbol, rows, d["records"], rx.get("reactions") or {})
    obj = {"fetched_at": now(), "cik": cik, "symbol": symbol, "releases": rows, "reaction_data": {k: v for k, v in rx.items() if k != "reactions"},
           "reactions": rx.get("reactions"), "checks": checks,
           "source": "SEC EDGAR 8-K item 2.02 exhibits (numbers only) + Alpaca daily bars (returns only, prices not saved)"}
    _write(f"earnings_{symbol}.json", obj)
    return {"symbol": symbol, "releases": len(rows), "with_revenue": sum(1 for r in rows if r.get("revenue")),
            "with_guidance": sum(1 for r in rows if r.get("guidance")), "reactions": len(rx.get("reactions") or {})}
