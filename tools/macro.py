"""
tools/macro.py - recession watch for the home page: five lights, saved to state/macro.json.

The vault's home page reads this file from the repo, so the lights show even when the computer running Obsidian cannot
reach the sources. Run by .github/workflows/macro.yml every weekday.

  10Y-3M curve (T10Y3M)            light on when inverted (below 0)              U.S. Treasury, daily par yield curve feed
  Sahm rule (SAHM)                 on at 0.5 pp or more                          Bureau of Labor Statistics public API, LNS14000000
  Initial jobless claims (ICSA)    on when 20% or more above a year earlier      PAUSED
  High-yield spread (BAMLH0A0HYM2) on above 6 percentage points                  PAUSED
  Chicago Fed NFCI (NFCI)          on above 0 (tighter than average)             PAUSED

Until 18 Dec 2026 all five came from the CSV links of FRED's website, which refused every request that evening (HTTP 403).
FRED's terms rule out robots and scraping, so this job no longer asks that site. The curve and the Sahm rule come from the
agencies that publish the figures, U.S. government data, no key, through the feeds they offer to programs. On 21 Dec 2026
both matched every value saved from FRED (1,406 weeks and 322 months). The other three have no such source: see PAUSED.
The series ids stay FRED's names because the home page, Titan and the learning journal look them up by those names.

A source that fails keeps its last good values, is listed under "errors", and turns the run red. A source that says no
(HTTP 4xx) is asked once, not again.
"""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "state" / "macro.json"
UA = "macro-data-job/2.0 (one weekday download of public statistics; Python-urllib)"

TREASURY_URL = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml"
                "?data=daily_treasury_yield_curve&field_tdr_date_value={year}")
BLS_URL = "https://api.bls.gov/publicAPI/v1/timeseries/data/"            # version 1: no registration, 25 requests a day, 10 years each
BLS_UNEMPLOYMENT = "LNS14000000"                                        # unemployment rate, seasonally adjusted

SOURCES = {
    "T10Y3M": "U.S. Department of the Treasury, Daily Treasury Par Yield Curve Rates (10-year minus 3-month)",
    "SAHM": "U.S. Bureau of Labor Statistics, unemployment rate LNS14000000 (Sahm rule computed here)",
}
SOURCE_LINE = ("U.S. Treasury and Bureau of Labor Statistics. BLS.gov cannot vouch for the data or analyses "
               "derived from these data after the data have been retrieved from BLS.gov.")
NAMES = {"T10Y3M": ("10Y-3M curve", "pp"), "SAHM": ("Sahm rule", "pp")}
MAX_AGE = {"T10Y3M": 10, "SAHM": 100}     # days: an older last value means the source stopped moving (SAHM is dated the 1st of its month)
# Lights with no source that allows an automatic download and a public copy. Their last values stay, dated, and never count as a light.
PAUSED = {
    "ICSA": "the Department of Labor's site refused this job on 21 Dec 2026 (HTTP 403) and its file ran a month behind",
    "BAMLH0A0HYM2": "ICE owns this index and FRED is its only free outlet; FRED's website does not allow automatic downloads",
    "NFCI": "the Chicago Fed asks for written permission before its index is republished, and this repo is public",
}
REFRESH = "not refreshed: the source failed"


class Refused(RuntimeError):
    """The site said no (HTTP 4xx). Asking again would not change that, so nobody does."""


def today_utc() -> date:
    return datetime.now(timezone.utc).date()


def http(url: str, data: bytes = None, content_type: str = None) -> bytes:
    head = {"User-Agent": UA, "Accept": "*/*"}
    if content_type:
        head["Content-Type"] = content_type
    last = None
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=head), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if 400 <= e.code < 500:
                raise Refused(f"HTTP {e.code} {e.reason}") from e
            last = e
        except Exception as e:  # noqa: BLE001
            last = e
        if i < 2:
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"3 attempts failed: {last}")


def _num(text):
    """A published figure as a number; None for a blank or a dash (a week still to come, a month never published)."""
    try:
        return float((text or "").replace(",", "").strip())
    except ValueError:
        return None


# ------------------------------------------------------------------------------------------------ the two publishers
def curve(first_year: int, last_year: int):
    """[(date, 10-year minus 3-month, percentage points)], one request per calendar year."""
    out = {}
    for year in range(first_year, last_year + 1):
        root = ET.fromstring(http(TREASURY_URL.format(year=year)))
        for p in root.iter("{http://schemas.microsoft.com/ado/2007/08/dataservices/metadata}properties"):
            v = {c.tag.rsplit("}", 1)[-1]: c.text for c in p}
            a, b = _num(v.get("BC_10YEAR")), _num(v.get("BC_3MONTH"))
            if a is not None and b is not None:
                out[v["NEW_DATE"][:10]] = round(a - b, 4)
    return sorted(out.items())


def unemployment(first_year: int, last_year: int):
    """[(first of the month, unemployment rate)], one request per ten years."""
    out = {}
    for y in range(first_year, last_year + 1, 10):
        body = json.dumps({"seriesid": [BLS_UNEMPLOYMENT], "startyear": str(y), "endyear": str(min(y + 9, last_year))}).encode()
        r = json.loads(http(BLS_URL, body, "application/json"))
        if r.get("status") != "REQUEST_SUCCEEDED":                       # the daily limit answers with HTTP 200 and this status
            raise RuntimeError(f"BLS answered {r.get('status')}: {'; '.join(r.get('message') or []) or 'no reason given'}")
        for s in r["Results"]["series"]:
            for x in s["data"]:
                v = _num(x["value"])
                if v is not None and "M01" <= x["period"] <= "M12":
                    out[f"{x['year']}-{x['period'][1:]}-01"] = v
    return sorted(out.items())


# ------------------------------------------------------------------------------------------------ the lights
def weekly(rows):
    """Last observation of each ISO week (daily series are too long to ship)."""
    out = {}
    for d, v in rows:
        y, w, _ = date.fromisoformat(d).isocalendar()
        out[(y, w)] = (d, v)
    return [out[k] for k in sorted(out)]


def sahm(u):
    """Three-month average unemployment rate minus its lowest value of the previous 12 months."""
    m3 = [None, None] + [(u[i][1] + u[i - 1][1] + u[i - 2][1]) / 3 for i in range(2, len(u))]
    out = []
    for i in range(len(u)):
        prior = [x for x in m3[max(0, i - 12):i] if x is not None]
        if m3[i] is not None and len(prior) >= 12:
            out.append((u[i][0], m3[i] - min(prior)))
    return out


def stored(prev: dict, sid: str):
    """The saved history, only when it came from the source used now: two publishers' figures are never spliced together."""
    s = (prev.get("series") or {}).get(sid) or {}
    return list(zip(s["dates"], s["values"])) if s.get("source") == SOURCES[sid] and s.get("dates") else []


def fresh(sid: str, prev: dict, today: date):
    """(rows since 2000, note, light on) for one series: the recent years from the source, older ones from the saved file."""
    old, y = stored(prev, sid), today.year
    if sid == "T10Y3M":
        new = curve(y - 1 if old else 2000, y)
        rows = weekly([x for x in old if x[0] < f"{y - 1}-01-01"] + new)
        return rows, "inverted" if rows[-1][1] < 0 else "positive", rows[-1][1] < 0
    if sid == "SAHM":
        u = unemployment(y - 9 if old else 1998, y)
        new = [x for x in sahm(u) if x[0] >= "2000-01-01"]
        return [x for x in old if x[0] < new[0][0]] + new, f"unemployment {u[-1][1]:.1f}%", new[-1][1] >= 0.5
    raise KeyError(sid)


def build(prev: dict = None, today: date = None):
    prev, today = prev or {}, today or today_utc()
    series, errors, paused, got = {}, {}, {}, 0
    for sid in SOURCES:
        try:
            rows, note, warn = fresh(sid, prev, today)
            was = stored(prev, sid)
            if len(rows) < len(was):
                raise RuntimeError(f"the source returned less history than is saved ({len(rows)} points, {len(was)} saved)")
            name, unit = NAMES[sid]
            series[sid] = {"name": name, "unit": unit, "source": SOURCES[sid], "dates": [d for d, _ in rows], "values": [round(v, 4) for _, v in rows],
                           "latest": rows[-1][1], "latest_date": rows[-1][0], "warn": bool(warn), "note": note}
            got += 1
            age = (today - date.fromisoformat(rows[-1][0])).days
            if age > MAX_AGE[sid]:
                errors[sid] = f"the last published value is {age} days old ({rows[-1][0]})"
        except Exception as e:  # noqa: BLE001
            errors[sid] = f"{type(e).__name__}: {e}"
            s = (prev.get("series") or {}).get(sid)
            if s:
                series[sid] = dict(s, note=s["note"] if REFRESH in s["note"] else f"{s['note']} · {REFRESH}")
    for sid, why in PAUSED.items():
        s = (prev.get("series") or {}).get(sid)
        if s:
            paused[sid] = why
            series[sid] = dict(s, warn=False, paused=why, note=f"paused, last data {s['latest_date']}")
    live = [s for k, s in series.items() if k not in PAUSED]
    return {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "source": SOURCE_LINE,
            "lights_on": sum(1 for s in live if s["warn"]), "lights": len(live), "series": series, "errors": errors, "paused": paused,
            "refreshed": got}


def main():
    prev = json.loads(OUT.read_text()) if OUT.exists() else {}
    d = build(prev, today_utc())
    if not d["refreshed"]:
        print("no series could be downloaded:", d["errors"]); return 1
    OUT.write_text(json.dumps(d, separators=(",", ":")))
    print(f"{d['lights_on']} of {d['lights']} recession lights on; " + ", ".join(
        f"{k} {v['latest']:.2f} ({v['latest_date']})" for k, v in d["series"].items() if k not in PAUSED)
        + (f"; paused: {', '.join(d['paused'])}" if d["paused"] else ""))
    if d["errors"]:
        print("::error title=Macro data::could not refresh:", d["errors"])
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
