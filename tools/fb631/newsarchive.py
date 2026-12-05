"""
newsarchive.py - a historical news archive for one decision, with provenance, and an honest coverage label
(Financial Brain 63.1). Free sources only.

Each entry: source, source_id, url, title, published_at (what the source says), event_at (when the event happened, if
the source says), retrieved_at (when this job fetched it), entity identities (CIK, ticker), relevance, provenance.

Sources (only hosts already on the approved services list, state/reality/services.json):
  SEC EDGAR 8-K       complete for company disclosures; published_at = EDGAR acceptance time; event_at = the 8-K's
                      period of report; items named; for results, Regulation FD and other-event 8-Ks the headline of the
                      attached press release (exhibit 99.1, the company's own words) is read from the filing
  Alpaca / Benzinga   headlines; the API returns nothing before May 2026 (verified in 63.0): recorded as a probe
  Federal Reserve     FOMC meeting dates from the Fed's calendar page (market-wide context)

Not used: independent news indexes such as GDELT (free, 2017 onward) are not on the approved services list; connecting
one needs the owner's CONNECT_EXTERNAL_SERVICE grant (python -m bot.reality approvals). Until then third-party news
coverage before May 2026 is missing and every case says so.

The CIO's news rule (8-K items) is unchanged: this archive is evidence and a coverage audit, not a classifier.
"""
from __future__ import annotations

import json
import re
import urllib.parse
from datetime import datetime, timedelta, timezone
from typing import Callable, List, Optional

VERSION = "fb631-news-1"
FOMC_URL = "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"
SUFFIX = re.compile(r"\b(INC|INCORPORATED|CORP|CORPORATION|CO|COMPANY|LTD|LIMITED|PLC|HOLDINGS?|GROUP|N\.?V|S\.?A|LLC|L\.?P|THE)\b\.?", re.I)
ITEM = {"1.01": "material agreement", "1.03": "bankruptcy", "2.01": "acquisition or disposal", "2.02": "results", "2.03": "new debt",
        "2.04": "debt acceleration", "2.05": "restructuring costs", "2.06": "impairment", "3.01": "delisting notice",
        "3.02": "unregistered equity sale", "4.01": "auditor change", "4.02": "non-reliance on past statements", "5.02": "officer change",
        "5.06": "shell status change", "5.07": "shareholder vote", "7.01": "Regulation FD", "8.01": "other events", "9.01": "exhibits"}


def short_name(name: str) -> str:
    s = SUFFIX.sub(" ", name or "").replace(",", " ")
    return re.sub(r"\s+", " ", s).strip()


def sec_entries(filings: list, cik: int, sym: str, retrieved_at: str, start: datetime, end: datetime) -> List[dict]:
    out = []
    for f in filings:
        if not str(f.get("form", "")).startswith("8-K") or not f.get("acceptanceDateTime"):
            continue
        t = datetime.fromisoformat(f["acceptanceDateTime"].replace("Z", "+00:00"))
        if not (start <= t < end):
            continue
        items = [i.strip() for i in str(f.get("items") or "").split(",") if i.strip()]
        acc = f["accessionNumber"]
        out.append({"source": "SEC EDGAR", "source_id": acc, "url": f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/",
                    "title": f"{f['form']}: " + ", ".join(f"{i} {ITEM.get(i, '')}".strip() for i in items), "published_at": f["acceptanceDateTime"],
                    "event_at": f.get("reportDate"), "retrieved_at": retrieved_at, "entities": {"cik": cik, "ticker": sym},
                    "relevance": "company disclosure (the company's own filing)", "provenance": "EDGAR submissions API, acceptance time"})
    return out


def press_release_title(html: bytes) -> str:
    """The first meaningful line of an 8-K exhibit 99.1 (the company's press release headline), at most 200 characters."""
    t = html.decode("utf-8", "replace")
    t = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", t)
    t = re.sub(r"(?s)<[^>]+>", "\n", t)
    t = re.sub(r"&nbsp;|&#160;", " ", t)
    t = re.sub(r"&amp;", "&", t)
    for line in (x.strip() for x in t.splitlines()):
        if len(line) >= 25 and not re.match(r"(?i)^(exhibit|ex-?99|for immediate release|news release|press release)\b", line):
            return line[:200]
    return ""


def add_press_releases(entries: list, cik: int, fetch_json: Callable[[str], dict], fetch_bytes: Callable[[str], tuple]) -> int:
    """For results (2.02), Regulation FD (7.01) and other-event (8.01) 8-Ks, read the exhibit 99.1 headline."""
    n = 0
    for e in entries:
        if not any(i in e["title"] for i in ("2.02", "7.01", "8.01")):
            continue
        try:
            idx = fetch_json(e["url"] + "index.json")
            items = (idx.get("directory") or {}).get("item") or []
            ex = [i["name"] for i in items if re.search(r"(?i)ex-?99[._-]?1|ex991|exhibit991|ex99", i.get("name", "")) and i["name"].lower().endswith((".htm", ".html", ".txt"))]
            if not ex:
                continue
            st, body = fetch_bytes(e["url"] + ex[0])
            if st == 200:
                e["press_release_headline"] = press_release_title(body)
                e["press_release_url"] = e["url"] + ex[0]
                n += 1
        except Exception as x:  # noqa: BLE001
            e["press_release_error"] = f"{type(x).__name__}: {str(x)[:100]}"
    return n


def fomc_dates(html: str) -> List[dict]:
    """FOMC meetings from the Fed's calendar page: [{year, month, days, statement_date}]."""
    out = []
    for ym in re.finditer(r"(\d{4}) FOMC Meetings(.*?)(?=\d{4} FOMC Meetings|$)", html, re.S):
        year, body = int(ym.group(1)), ym.group(2)
        for m in re.finditer(r'fomc-meeting__month[^>]*>\s*<strong>([A-Za-z/]+)</strong>.*?fomc-meeting__date[^>]*>\s*([0-9]{1,2}(?:-[0-9]{1,2})?)', body, re.S):
            mon, days = m.group(1).split("/")[-1], m.group(2)
            try:
                mi = datetime.strptime(mon[:3], "%b").month
            except ValueError:
                continue
            last = int(days.split("-")[-1])
            if "/" in m.group(1) and "-" in days and int(days.split("-")[0]) > last:
                pass                                                     # a meeting across two months: the last day is in the second
            try:
                sd = datetime(year, mi, last).date().isoformat()
            except ValueError:
                continue
            out.append({"year": year, "month": mon, "days": days, "statement_date": sd})
    return sorted(out, key=lambda x: x["statement_date"])


def coverage(sec: list, alpaca_n: Optional[int], fomc: Optional[list]) -> dict:
    lab = [f"SEC 8-K: {len(sec)} filings (complete for company disclosures; "
           f"{sum(1 for e in sec if e.get('press_release_headline'))} press-release headlines read)",
           f"Alpaca/Benzinga: {alpaca_n} stories" if alpaca_n is not None else "Alpaca/Benzinga: not probed",
           f"FOMC calendar: {'available' if fomc else 'unavailable'}",
           "independent news index (GDELT or similar): not connected (needs the owner's CONNECT_EXTERNAL_SERVICE grant)"]
    complete_news = (alpaca_n or 0) > 0
    return {"label": "COMPLETE" if complete_news else "INCOMPLETE",
            "why": "company disclosures are complete; third-party news stories are " + ("present (Alpaca/Benzinga)" if complete_news else
                   "missing: the licensed newswire archive has nothing before May 2026 and no independent news index is connected"),
            "sources": lab}
