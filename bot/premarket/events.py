"""Today's events: economic releases, the Fed, earnings for what the bots trade, index rebalances and option expiries.

Economic calendar: state/news/calendar.json, refreshed twice each weekday by the market intelligence agent from the
official BLS and BEA iCalendars and the Federal Reserve's FOMC page (PLAYBOOK section 15). Earnings: the company dates
that agent found in issuers' own announcements. Index events: official dates in data/premarket/index_events.json
(with their source), otherwise the published rule, marked "estimated by rule".
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
NY = ZoneInfo("America/New_York")
NEWS_CAL = ROOT / "state" / "news" / "calendar.json"
CATALYSTS = ROOT / "state" / "news" / "catalysts.json"
INDEX_FILE = ROOT / "data" / "premarket" / "index_events.json"

# impact of a scheduled release on US index ETFs. Fixed list, not fitted: the releases that routinely move rates and
# equity futures (high), the second tier (medium); everything else is low.
HIGH = [r"^Consumer Price Index", r"^Employment Situation$", r"^FOMC", r"^Personal Income and Outlays",
        r"^Gross Domestic Product", r"^GDP"]
MEDIUM = [r"^Producer Price Index", r"^Job Openings and Labor Turnover Survey$", r"^Employment Cost Index",
          r"^U\.S\. International Trade", r"^Productivity and Costs$", r"^Real Earnings$", r"^Retail",
          r"^U\.S\. Import and Export Price"]


def impact(name: str) -> str:
    if any(re.search(p, name) for p in HIGH):
        return "HIGH"
    if any(re.search(p, name) for p in MEDIUM):
        return "MEDIUM"
    return "LOW"


def _load(p: Path):
    try:
        return json.loads(p.read_text())
    except Exception:  # noqa: BLE001
        return None


def ny_time(iso_ts: str) -> str:
    return datetime.fromisoformat(iso_ts.replace("Z", "+00:00")).astimezone(NY).strftime("%H:%M")


def economic(day: date, cal: dict | None = None) -> dict:
    """{'events': [...today], 'week': [...next 5 days], 'checked': when the calendar was last refreshed, 'ok'}."""
    cal = cal if cal is not None else _load(NEWS_CAL)
    if not cal:
        return {"ok": False, "why": "state/news/calendar.json missing or unreadable", "events": [], "week": []}
    items = []
    for src, key in (("BLS", "bls"), ("BEA", "bea")):
        for e in cal.get(key) or []:
            items.append({"at": e["at"], "name": e["name"], "source": src, "url": e.get("url")})
    for e in cal.get("fomc") or []:
        if e.get("statement_at"):
            items.append({"at": e["statement_at"], "name": "FOMC statement" + (" and projections, press conference"
                          if e.get("projections") else ", press conference"), "source": "Federal Reserve", "url": e.get("url")})
    end = day + timedelta(days=7)
    today, week = [], []
    for it in items:
        d = datetime.fromisoformat(it["at"].replace("Z", "+00:00")).astimezone(NY)
        row = {"date": d.date().isoformat(), "time_ny": d.strftime("%H:%M"), "name": it["name"], "source": it["source"],
               "impact": impact(it["name"]), "url": it["url"]}
        if d.date() == day:
            today.append(row)
        elif day < d.date() <= end and row["impact"] != "LOW":
            week.append(row)
    key = lambda r: (r["date"], r["time_ny"], r["name"])
    checked = min([c for c in (cal.get("bls_checked"), cal.get("bea_checked"), cal.get("fomc_checked")) if c] or [None])
    stale = None
    if checked:
        age = (datetime.combine(day, datetime.min.time(), NY) - datetime.fromisoformat(checked).astimezone(NY)).days
        stale = age > 4
    return {"ok": True, "events": sorted(today, key=key), "week": sorted(week, key=key), "checked": checked,
            "stale": stale}


def earnings(day: date, symbols: set, cat: dict | None = None, cal: dict | None = None) -> dict:
    """Announced earnings dates (from issuers' own releases) today and this week for the symbols the bots trade."""
    rows = []
    cat = cat if cat is not None else (_load(CATALYSTS) or {})
    cal = cal if cal is not None else (_load(NEWS_CAL) or {})
    seen = set()
    for e in (cat.get("company_dates") or []) + (cal.get("company_dates") or []):
        s, d = e.get("symbol"), e.get("date")
        if not s or not d or (s, d) in seen:
            continue
        seen.add((s, d))
        try:
            dd = date.fromisoformat(d)
        except ValueError:
            continue
        if day <= dd <= day + timedelta(days=7):
            rows.append({"date": d, "symbol": s, "name": e.get("name"), "traded": s in symbols,
                         "headline": e.get("headline"), "url": e.get("url"),
                         "impact": "HIGH" if s in symbols else "LOW"})
    rows.sort(key=lambda r: (r["date"], not r["traded"], r["symbol"]))
    return {"rows": rows, "traded_today": [r for r in rows if r["traded"] and r["date"] == day.isoformat()],
            "coverage": "only dates a company has announced and the news agent picked up; a traded stock with no row "
                        "may still report this week"}


# ------------------------------------------------------------------------------------------------ index events
def third_friday(y: int, m: int) -> date:
    d = date(y, m, 1)
    d += timedelta(days=(4 - d.weekday()) % 7)
    return d + timedelta(days=14)


def last_weekday(y: int, m: int) -> date:
    d = (date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1))
    while d.weekday() > 4:
        d -= timedelta(days=1)
    return d


def rule_events(y: int) -> list[dict]:
    """Recurring events from the providers' published rules (dates to be confirmed by the provider)."""
    out = []
    for m in range(1, 13):
        tf = third_friday(y, m).isoformat()
        if m in (3, 6, 9, 12):
            out.append({"date": tf, "name": "Quarterly options and futures expiry (quad witching)", "impact": "HIGH",
                        "time_ny": "close", "basis": "third Friday of Mar/Jun/Sep/Dec"})
            out.append({"date": tf, "name": "S&P 500 and Nasdaq-100 quarterly rebalance, effective after the close"
                        + (" (Nasdaq-100 annual reconstitution)" if m == 12 else ""), "impact": "HIGH",
                        "time_ny": "after close", "basis": "S&P DJI and Nasdaq methodology: third Friday of the quarter's last month"})
        else:
            out.append({"date": tf, "name": "Monthly options expiry", "impact": "MEDIUM", "time_ny": "close",
                        "basis": "third Friday of the month"})
        if m in (2, 5, 8, 11):
            out.append({"date": last_weekday(y, m).isoformat(), "name": "MSCI quarterly index review, effective after the close",
                        "impact": "MEDIUM", "time_ny": "after close", "basis": "MSCI: last business day of Feb/May/Aug/Nov"})
    for e in out:
        e["status"] = "estimated by rule"
    return out


def index_events(day: date, extra: list | None = None) -> dict:
    official = extra if extra is not None else ((_load(INDEX_FILE) or {}).get("events") or [])
    for e in official:
        e.setdefault("status", "official")
    rules = rule_events(day.year) + (rule_events(day.year + 1) if day.month == 12 else [])
    rows = rules + official
    end = day + timedelta(days=7)
    today = [e for e in rows if e["date"] == day.isoformat()]
    week = [e for e in rows if day.isoformat() < e["date"] <= end.isoformat()]
    srt = lambda r: (r["date"], r["name"])
    return {"today": sorted(today, key=srt), "week": sorted(week, key=srt)}
