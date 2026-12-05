"""
events.py - when is the next quarterly report? Confirmed dates versus estimates (Financial Brain 63.1).

Every date carries its status:

  CONFIRMED   the company had announced the date before the decision (none of the free historical sources carries
              announcement dates, so a historical decision never sees CONFIRMED: this is stated, not assumed)
  ESTIMATED   projected from the company's own record before the decision (methods below)
  DEADLINE    the SEC's latest filing date for the quarter (10-Q: 40 days after quarter end for large accelerated and
              accelerated filers, 45 for others; 10-K: 60 / 75 / 90 days). Filer status is not in the free record, so
              the later deadline is used (an upper bound)
  ACTUAL      the date the results became public (8-K item 2.02, else the 10-Q / 10-K acceptance). Known only after the
              fact: used to MEASURE the estimates on development data, never in a decision

Estimate methods, in order (the first that has the history wins):
  same quarter last year  the release that followed the one a year before the latest release, plus 364 days
  filing rhythm           63.0's method: the median gap between the last six periodic filings, after the last one

63.0's challenge ("next quarterly report within the first 30 days", MEDIUM, never a veto) is unchanged in 63.1; the
windows 7/14/30/45/60 are evaluated on 2017-2021 development data by tools/fb631/backtest.py and reported.
"""
from __future__ import annotations

import statistics as st
from datetime import date, datetime, timedelta
from typing import List, Optional

VERSION = "fb631-events-1"
WINDOWS = (7, 14, 30, 45, 60)
PERIODIC = ("10-Q", "10-K", "10-Q/A", "10-K/A", "10-KT")


def _d(s: str) -> date:
    return date.fromisoformat(s[:10])


def results_dates(filings: list) -> List[dict]:
    """The dates results became public, from filings already restricted to the time of interest: 8-K item 2.02
    (earnings release) when the company files one, else the original 10-Q / 10-K acceptance. One per quarter."""
    rel = sorted({f["acceptanceDateTime"][:10] for f in filings if str(f.get("form", "")).startswith("8-K")
                  and "2.02" in [i.strip() for i in str(f.get("items") or "").split(",")] and f.get("acceptanceDateTime")})
    per = sorted({f["acceptanceDateTime"][:10] for f in filings if f.get("form") in ("10-Q", "10-K", "10-KT") and f.get("acceptanceDateTime")})
    src = "8-K item 2.02" if len(rel) >= 4 else "10-Q / 10-K acceptance"
    days = rel if len(rel) >= 4 else per
    out = []
    for x in days:                       # merge releases within 20 days (an amended release, a second 8-K)
        if out and (_d(x) - _d(out[-1]["date"])).days <= 20:
            continue
        out.append({"date": x, "source": src})
    return out


def next_report(filings: list, d: date) -> dict:
    """The next results date after d, from filings accepted before the decision only."""
    rd = [r for r in results_dates(filings) if r["date"] <= d.isoformat()]
    per = [f for f in filings if f.get("form") in PERIODIC and f.get("acceptanceDateTime")]
    base = {"version": VERSION, "status": "ESTIMATED", "confirmed_available": False,
            "confirmed_note": "no free historical source records announced report dates: a historical decision sees estimates only"}
    if len(rd) < 2:
        return {**base, "available": False, "why": "fewer than two past results dates"}
    last = _d(rd[-1]["date"])
    est, method = None, None
    year_ago = [r for r in rd if abs((_d(r["date"]) - (last - timedelta(days=364))).days) <= 30]
    if year_ago:
        a = _d(year_ago[-1]["date"])
        after = [r for r in rd if _d(r["date"]) > a + timedelta(days=20)]
        if after:
            est, method = _d(after[0]["date"]) + timedelta(days=364), "same quarter last year (+364 days)"
    if est is None or est <= last:
        gaps = [(_d(b["date"]) - _d(a["date"])).days for a, b in zip(rd[-7:], rd[-6:])]
        est, method = last + timedelta(days=int(st.median(gaps))), "filing rhythm (median gap of the last six)"
    overdue = est <= d
    if overdue:
        est = d + timedelta(days=1)
    q = [f for f in per if f["acceptanceDateTime"][:10] <= d.isoformat() and f.get("reportDate")]
    deadline = None
    if q:
        pe = _d(max(f["reportDate"] for f in q))
        nxt_q = _quarter_after(pe)
        deadline = {"quarter_end": nxt_q.isoformat(), "latest_10q": (nxt_q + timedelta(days=45)).isoformat(),
                    "latest_10k": (nxt_q + timedelta(days=90)).isoformat(),
                    "rule": "SEC deadlines; filer status unknown, so the later (non-accelerated) ones"}
    return {**base, "available": True, "expected_around": est.isoformat(), "days_after_decision": (est - d).days,
            "method": method, "last_results": rd[-1], "overdue_at_decision": overdue, "deadline": deadline,
            "source": rd[-1]["source"]}


def _quarter_after(pe: date) -> date:
    m = pe.month + 3
    y = pe.year + (m - 1) // 12
    m = (m - 1) % 12 + 1
    nxt = date(y + (m == 12), 1 if m == 12 else m + 1, 1)
    return nxt - timedelta(days=1)


def actual_after(filings_all: list, at: datetime) -> Optional[dict]:
    """ACTUAL: the first results date after the decision time (hindsight; evaluation only)."""
    s = at.isoformat()
    later = [f for f in filings_all if f.get("acceptanceDateTime") and f["acceptanceDateTime"].replace("Z", "+00:00") > s and
             ((str(f.get("form", "")).startswith("8-K") and "2.02" in [i.strip() for i in str(f.get("items") or "").split(",")])
              or f.get("form") in ("10-Q", "10-K", "10-KT"))]
    if not later:
        return None
    f = min(later, key=lambda x: x["acceptanceDateTime"])
    return {"accepted": f["acceptanceDateTime"], "form": f["form"], "items": f.get("items")}
