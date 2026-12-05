"""
bot/news/sources.py - the news and market-data sources of the market intelligence agent (Financial Brain 43.0).

Only authorized, verifiable sources; nothing is scraped from behind a paywall:
  alpaca_news   Alpaca market-data news API (Benzinga wire, licensed through the owner's Alpaca data subscription;
                the day trader's skill pack already uses it). Keys: APCA_DT_KEY_ID / APCA_DT_SECRET_KEY (GitHub secrets).
  fed_press     Federal Reserve press releases, official RSS feed.
  sec_8k        SEC EDGAR "current filings" feed of 8-K reports (official; needs a contact User-Agent: SEC_USER_AGENT).
  sec_company   SEC EDGAR submissions and the official ticker file (company identity, SIC code, past 8-K item 2.02 dates).
  bls_calendar  Bureau of Labor Statistics release calendar (official iCalendar).
  fomc_calendar FOMC meeting calendar (official page of the Federal Reserve Board).
  alpaca_bars   Alpaca daily bars (SIP, split- and dividend-adjusted) for prices, volatility and event studies.

Network access happens in GitHub Actions, where the keys live; this module never prints a key. Every item keeps its
original URL, the publisher, the publication time with its time zone, and the time it was retrieved.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
UTC = timezone.utc
FED_RSS = "https://www.federalreserve.gov/feeds/press_all.xml"
SEC_8K = ("https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type=8-K&company=&dateb=&owner=include"
          "&start=0&count=100&output=atom")
SEC_TICKERS = "https://www.sec.gov/files/company_tickers_exchange.json"
SEC_SUBMISSIONS = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
BLS_ICS = "https://www.bls.gov/schedule/news_release/bls.ics"
BEA_ICS = "https://www.bea.gov/news/schedule/ics/online-calendar-subscription.ics"
FOMC_PAGE = "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"
ATOM = "{http://www.w3.org/2005/Atom}"


def now_utc() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


def iso(dt: datetime | None) -> str | None:
    """ISO 8601 with the offset always written out."""
    return dt.astimezone(UTC).isoformat() if dt else None


def parse_ts(s: str | None) -> datetime | None:
    """ISO 8601 (Z or offset) or RFC 822 -> aware UTC datetime; None when it cannot be read or has no time zone."""
    if not s:
        return None
    s = s.strip()
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        try:
            dt = parsedate_to_datetime(s)
        except (TypeError, ValueError):
            return None
    if dt.tzinfo is None:
        return None
    return dt.astimezone(UTC)


def _ua() -> str:
    return os.environ.get("SEC_USER_AGENT") or "TradingBotResearch admin@tradingbot-research.example"


def http_get(url: str, accept: str = "*/*", timeout: int = 40, tries: int = 3) -> tuple[int, bytes]:
    """GET with a contact User-Agent (SEC and BLS require one). Returns (status, body); body empty on failure."""
    req = urllib.request.Request(url, headers={"User-Agent": _ua(), "Accept": accept, "Accept-Encoding": "gzip"})
    last = 0
    for k in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
                return r.status, body
        except urllib.error.HTTPError as e:
            last = e.code
            if e.code in (429, 500, 502, 503, 504) and k < tries - 1:
                time.sleep(3 * (k + 1))
                continue
            return e.code, b""
        except Exception:  # noqa: BLE001 - network down, DNS, TLS: reported as status 0
            last = 0
            if k < tries - 1:
                time.sleep(3 * (k + 1))
                continue
    return last, b""


# ------------------------------------------------------------------------------------------------ Alpaca
def alpaca():
    from ..daytrade_live import Alpaca
    return Alpaca()


def alpaca_news(api, start: datetime, end: datetime | None = None, symbols=None, limit_pages: int = 20) -> list[dict]:
    """Benzinga stories through Alpaca, newest first. Each item: id, headline, summary, url, author, created_at,
    updated_at, symbols (the provider's tags, verified later), source."""
    q = {"start": iso(start).replace("+00:00", "Z"), "limit": 50, "sort": "desc", "include_content": "false"}
    if end:
        q["end"] = iso(end).replace("+00:00", "Z")
    if symbols:
        q["symbols"] = ",".join(symbols)
    out, token = [], None
    for _ in range(limit_pages):
        if token:
            q["page_token"] = token
        r = api.call("GET", "/v1beta1/news?" + urllib.parse.urlencode(q), data=True) or {}
        out += r.get("news") or []
        token = r.get("next_page_token")
        if not token:
            break
    retrieved = iso(now_utc())
    return [{"source": "alpaca", "publisher": (it.get("source") or "benzinga").title(), "provider_id": str(it.get("id")),
             "headline": (it.get("headline") or "").strip(), "summary": (it.get("summary") or "").strip(),
             "url": it.get("url"), "author": it.get("author"), "published_at": iso(parse_ts(it.get("created_at"))),
             "updated_at": iso(parse_ts(it.get("updated_at"))), "symbols": list(it.get("symbols") or []),
             "retrieved_at": retrieved, "kind": "news"} for it in out if it.get("headline")]


def alpaca_bars(api, symbols, start: str, end: str | None = None) -> dict:
    """{symbol: [(date, close, volume)]} daily bars, SIP, adjusted for splits and dividends."""
    out = {}
    for i in range(0, len(symbols), 50):
        q = {"symbols": ",".join(symbols[i:i + 50]), "timeframe": "1Day", "adjustment": "all", "feed": "sip",
             "start": f"{start}T00:00:00Z", "limit": 10000, "sort": "asc"}
        if end:
            q["end"] = f"{end}T23:59:59Z"
        token = None
        while True:
            if token:
                q["page_token"] = token
            r = api.call("GET", "/v2/stocks/bars?" + urllib.parse.urlencode(q), data=True) or {}
            for s, bars in (r.get("bars") or {}).items():
                out.setdefault(s, []).extend((b["t"][:10], float(b["c"]), float(b.get("v") or 0), b["t"]) for b in bars)
            token = r.get("next_page_token")
            if not token:
                break
    return out


# ------------------------------------------------------------------------------------------------ official sources
def fed_press(xml_bytes: bytes | None = None) -> list[dict]:
    """Federal Reserve press releases (official RSS)."""
    if xml_bytes is None:
        st, xml_bytes = http_get(FED_RSS, "application/rss+xml")
        if st != 200:
            raise RuntimeError(f"Federal Reserve RSS: HTTP {st}")
    root = ET.fromstring(xml_bytes)
    retrieved = iso(now_utc())
    out = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        pub = parse_ts(it.findtext("pubDate"))
        if not title or pub is None:
            continue
        out.append({"source": "fed", "publisher": "Board of Governors of the Federal Reserve System",
                    "provider_id": (it.findtext("link") or title).strip(), "headline": title,
                    "summary": re.sub(r"<[^>]+>", " ", it.findtext("description") or "").strip()[:600],
                    "url": (it.findtext("link") or "").strip(), "author": None, "published_at": iso(pub),
                    "updated_at": None, "symbols": [], "retrieved_at": retrieved, "kind": "official",
                    "category_hint": (it.findtext("category") or "").strip()})
    return out


ITEM_NAMES = {"1.01": "material agreement", "1.02": "termination of a material agreement", "1.03": "bankruptcy or receivership",
              "2.01": "completed acquisition or disposition", "2.02": "results of operations (earnings)",
              "2.03": "new direct financial obligation", "2.04": "accelerated obligation", "2.05": "exit or restructuring costs",
              "2.06": "material impairment", "3.01": "delisting notice", "4.01": "auditor change",
              "4.02": "non-reliance on past financial statements (restatement)", "5.01": "change in control",
              "5.02": "director or officer change", "7.01": "Regulation FD disclosure", "8.01": "other events",
              "9.01": "financial statements and exhibits"}


def sec_8k(xml_bytes: bytes | None = None) -> list[dict]:
    """The latest 8-K reports on EDGAR (official). The filing time is the publication time; the 8-K items say what
    kind of event it is."""
    if xml_bytes is None:
        st, xml_bytes = http_get(SEC_8K, "application/atom+xml")
        if st != 200:
            raise RuntimeError(f"SEC current 8-K feed: HTTP {st}")
    root = ET.fromstring(xml_bytes)
    retrieved = iso(now_utc())
    out = []
    for e in root.iter(f"{ATOM}entry"):
        title = (e.findtext(f"{ATOM}title") or "").strip()
        m = re.match(r"(8-K(?:/A)?)\s+-\s+(.+?)\s+\((\d{10})\)", title)
        if not m:
            continue
        link = e.find(f"{ATOM}link")
        href = link.get("href") if link is not None else None
        summ = re.sub(r"<[^>]+>", " ", e.findtext(f"{ATOM}summary") or "")
        items = sorted(set(re.findall(r"Item\s+(\d\.\d\d)", summ)))
        acc = re.search(r"AccNo:\s*([\d-]+)", summ)
        pub = parse_ts(e.findtext(f"{ATOM}updated"))
        if pub is None:
            continue
        out.append({"source": "sec", "publisher": "U.S. Securities and Exchange Commission (EDGAR)",
                    "provider_id": acc.group(1) if acc else (href or title), "headline": f"{m.group(2)}: 8-K "
                    + ("; ".join(f"Item {i} {ITEM_NAMES.get(i, '')}".strip() for i in items if i != "9.01") or "filing"),
                    "summary": summ.strip()[:600], "url": href, "author": None, "published_at": iso(pub), "updated_at": None,
                    "symbols": [], "cik": int(m.group(3)), "company": m.group(2), "form": m.group(1), "items": items,
                    "retrieved_at": retrieved, "kind": "filing"})
    return out


def sec_tickers() -> dict:
    """{TICKER: {cik, name, exchange}} from the SEC's official ticker file."""
    st, body = http_get(SEC_TICKERS, "application/json")
    if st != 200:
        raise RuntimeError(f"SEC ticker file: HTTP {st}")
    j = json.loads(body)
    f = j["fields"]
    out = {}
    for row in j["data"]:
        r = dict(zip(f, row))
        if r.get("ticker"):
            out[str(r["ticker"]).upper().replace("-", ".")] = {"cik": int(r["cik"]), "name": r.get("name"),
                                                                "exchange": r.get("exchange")}
    return out


def sec_submissions(cik: int) -> dict:
    st, body = http_get(SEC_SUBMISSIONS.format(cik=cik), "application/json")
    if st != 200:
        raise RuntimeError(f"SEC submissions {cik}: HTTP {st}")
    return json.loads(body)


def earnings_dates(sub: dict, limit: int = 16) -> list[str]:
    """Past earnings announcements = 8-K filings with item 2.02, as the first trading session that could react:
    a filing after 16:00 New York counts for the next day, one before 09:30 or during the session for that day."""
    rec = (sub.get("filings") or {}).get("recent") or {}
    out = []
    for form, items, acc_dt in zip(rec.get("form", []), rec.get("items", []), rec.get("acceptanceDateTime", [])):
        if form not in ("8-K", "8-K/A") or "2.02" not in (items or ""):
            continue
        t = parse_ts(acc_dt)
        if t is None:
            continue
        ny = t.astimezone(NY)
        d = ny.date() + (timedelta(days=1) if ny.hour >= 16 else timedelta(0))
        out.append(d.isoformat())
    return sorted(set(out))[-limit:]


def ics_calendar(url: str, publisher: str, page: str, ics: bytes | None = None, default_time: str = "083000") -> list[dict]:
    """Scheduled releases from an official iCalendar file: [{name, at (UTC ISO), at_ny, publisher, url}]."""
    if ics is None:
        st, ics = http_get(url, "text/calendar")
        if st != 200:
            raise RuntimeError(f"{publisher} release calendar: HTTP {st}")
    text = ics.decode("utf-8", "replace").replace("\r\n ", "").replace("\n ", "")
    out = []
    for ev in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", text, re.S):
        summ = re.search(r"^SUMMARY[^:]*:(.+)$", ev, re.M)
        start = re.search(r"^DTSTART(?:;TZID=([^:;]+))?(?:;VALUE=DATE)?:(\d{8})(?:T(\d{4,6}))?(Z?)\s*$", ev, re.M)
        if not (summ and start):
            continue
        tzid = (start.group(1) or "").strip()
        alias = {"US-Eastern": "America/New_York", "US/Eastern": "America/New_York", "Eastern": "America/New_York",
                 "Eastern Standard Time": "America/New_York"}
        try:
            tz = ZoneInfo(alias.get(tzid, tzid)) if tzid else (UTC if start.group(4) else NY)
        except Exception:  # noqa: BLE001 - an unknown zone name: both agencies publish Eastern time
            tz = NY
        hm = (start.group(3) or default_time).ljust(6, "0")
        dt = datetime.strptime(start.group(2) + hm, "%Y%m%d%H%M%S").replace(tzinfo=tz)
        name = summ.group(1).strip().replace("\\,", ",").replace("\\;", ";").replace("\\n", " ")
        out.append({"name": name, "at": iso(dt), "at_ny": dt.astimezone(NY).isoformat(), "publisher": publisher, "url": page})
    return sorted(out, key=lambda x: x["at"])


def bls_calendar(ics: bytes | None = None) -> list[dict]:
    """Scheduled BLS releases (official iCalendar)."""
    return ics_calendar(BLS_ICS, "U.S. Bureau of Labor Statistics", "https://www.bls.gov/schedule/", ics)


def bea_calendar(ics: bytes | None = None) -> list[dict]:
    """Scheduled BEA releases (official iCalendar): GDP, personal income and outlays (PCE inflation), trade, and more."""
    return ics_calendar(BEA_ICS, "U.S. Bureau of Economic Analysis", "https://www.bea.gov/news/schedule", ics)


MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                      "September", "October", "November", "December"], 1)}


def fomc_calendar(html: bytes | None = None) -> list[dict]:
    """FOMC meetings from the Board's calendar page: [{date (decision day), statement_at (14:00 New York, UTC ISO),
    projections (bool)}]. Decision day = the last day of the meeting."""
    if html is None:
        st, html = http_get(FOMC_PAGE, "text/html")
        if st != 200:
            raise RuntimeError(f"FOMC calendar: HTTP {st}")
    text = html.decode("utf-8", "replace")
    out = []
    for block in re.split(r"(?=<h4[^>]*>\s*(?:<a[^>]*>)?\s*\d{4} FOMC Meetings)", text):
        y = re.search(r"(\d{4}) FOMC Meetings", block)
        if not y:
            continue
        year = int(y.group(1))
        months = re.findall(r'fomc-meeting__month[^>]*>\s*(?:<strong>)?\s*([A-Za-z/]+)', block)
        days = re.findall(r'fomc-meeting__date[^>]*>\s*([0-9][0-9\-–*]*\*?)', block)
        for mo, dy in zip(months, days):
            mo_last = mo.split("/")[-1].strip()
            if mo_last not in MONTHS:
                continue
            last_day = re.findall(r"\d+", dy)
            if not last_day:
                continue
            m_idx = MONTHS[mo_last]
            d = int(last_day[-1])
            try:
                dd = date(year, m_idx, d)
            except ValueError:
                continue
            at = datetime(dd.year, dd.month, dd.day, 14, 0, tzinfo=NY)
            out.append({"date": dd.isoformat(), "statement_at": iso(at), "projections": "*" in dy,
                        "publisher": "Board of Governors of the Federal Reserve System", "url": FOMC_PAGE})
    return sorted({o["date"]: o for o in out}.values(), key=lambda x: x["date"])


# ------------------------------------------------------------------------------------------------ probe
def probe(api=None) -> dict:
    """Which sources work right now (HTTP status, items, newest timestamp). Nothing is assumed."""
    res = {"checked_at": iso(now_utc())}

    def rec(name, fn):
        t0 = time.time()
        try:
            items = fn()
            ts = sorted([x.get("published_at") or x.get("at") or x.get("date") or "" for x in items])
            res[name] = {"ok": True, "items": len(items), "newest": ts[-1] if ts else None, "seconds": round(time.time() - t0, 1)}
        except Exception as e:  # noqa: BLE001
            res[name] = {"ok": False, "error": str(e)[:200], "seconds": round(time.time() - t0, 1)}

    if api is None:
        try:
            api = alpaca()
        except Exception as e:  # noqa: BLE001
            res["alpaca_news"] = res["alpaca_bars"] = {"ok": False, "error": f"no Alpaca keys here ({type(e).__name__})"}
    if api is not None:
        rec("alpaca_news", lambda: alpaca_news(api, now_utc() - timedelta(days=2), limit_pages=2))
        rec("alpaca_bars", lambda: [{"date": b[0]} for b in alpaca_bars(api, ["SPY"], (date.today() - timedelta(days=10)).isoformat()).get("SPY", [])])
    rec("fed_press", fed_press)
    rec("sec_8k", sec_8k)
    rec("sec_tickers", lambda: [{"x": 1}] * len(sec_tickers()))
    rec("bls_calendar", bls_calendar)
    rec("bea_calendar", bea_calendar)
    rec("fomc_calendar", fomc_calendar)
    return res
