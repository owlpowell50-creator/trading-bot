"""
bot/reality/pit.py - Financial Brain 55.0: what was known, and when.

Every piece of evidence carries separate timestamps, never merged into one "date":

  event_at       when the economic event happened (a quarter ended, a rate decision was taken)
  period_end     the fiscal period a reported value belongs to
  filed          the SEC filing DATE (a date only: it says nothing about the hour)
  accepted_at    EDGAR's acceptance time of the filing (the moment it became public on EDGAR)
  available_at   the conservative moment the Brain may treat it as known (derived below, with its basis)
  provider_at    when a data provider published it (a news wire's timestamp)
  ingested_at    when the Brain fetched it
  decided_at     when a decision that used it was taken

Availability rules (conservative, PROJECT REALITY 55.0):
  - a filing with an acceptance time: available one minute after acceptance (dissemination); one accepted after
    17:30 New York carries the next business day's filing date, and is treated as available from 06:00 New York
    that day (the next EDGAR business day) - it never matters to a decision taken in market hours;
  - a value known only by its filing DATE: available at the open of the next NYSE session after that date, because
    the filing could have been accepted as late as 22:00 New York on that date; the hour is never guessed;
  - EDGAR writes acceptanceDateTime with a 'Z' suffix. Until a run has checked which clock that is (against the
    EDGAR feed's own offsets, `check_acceptance_clock`), BOTH readings are computed and the LATER one is used, so a
    clock mistake can only make information arrive late, never early;
  - a market bar is available at its end; a news item at its provider timestamp; anything with no timestamp is
    never available to a historical decision.
A record is never edited: a later filing that reports the same value again (or restates it) is a new revision of the
same key, with the original value kept.
"""
from __future__ import annotations

import json
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from ..data import ROOT

NY = ZoneInfo("America/New_York")
UTC = timezone.utc
DISSEMINATION_LAG = timedelta(minutes=1)
CLOCK_FILE = ROOT / "state" / "reality" / "edgar_acceptance_clock.json"
CAL_FILE = ROOT / "state" / "reality" / "calendar.json"


def iso(dt: datetime | None) -> str | None:
    return None if dt is None else dt.astimezone(UTC).isoformat().replace("+00:00", "Z")


def ts(s: str | None) -> datetime | None:
    if not s:
        return None
    d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=UTC)


# ---------------------------------------------------------------------------------------------------- calendar
class Calendar:
    """NYSE sessions. From state/reality/calendar.json (Alpaca's /v2/calendar, fetched in GitHub) when present;
    otherwise weekdays minus the 2026 holidays in tools/fb46/dataq.py, flagged as unverified outside 2026."""

    def __init__(self, path: Path | None = None, sessions: list | None = None):
        self.source, self.sessions = "weekdays (unverified)", {}
        rows = sessions
        if rows is None:
            try:
                rows = json.loads((path or CAL_FILE).read_text(encoding="utf-8"))["sessions"]
                self.source = "Alpaca /v2/calendar"
            except (OSError, ValueError, KeyError):
                rows = None
        else:
            self.source = "given"
        if rows:
            for r in rows:
                self.sessions[r["date"]] = (r["open"], r["close"])
        self.lo, self.hi = (min(self.sessions), max(self.sessions)) if self.sessions else (None, None)
        try:
            from tools.fb46.dataq import NYSE_EARLY_CLOSE_2026, NYSE_HOLIDAYS_2026
            self.holidays, self.early = set(NYSE_HOLIDAYS_2026), set(NYSE_EARLY_CLOSE_2026)
        except Exception:                                # noqa: BLE001
            self.holidays, self.early = set(), set()

    def covered(self, d: date) -> bool:
        return bool(self.sessions) and self.lo <= d.isoformat() <= self.hi

    def is_session(self, d: date) -> bool:
        if self.covered(d):
            return d.isoformat() in self.sessions
        return d.weekday() < 5 and d.isoformat() not in self.holidays

    def bounds(self, d: date) -> tuple[datetime, datetime] | None:
        if not self.is_session(d):
            return None
        if self.covered(d):
            o, c = self.sessions[d.isoformat()]
            return (datetime.combine(d, time.fromisoformat(o), NY).astimezone(UTC),
                    datetime.combine(d, time.fromisoformat(c), NY).astimezone(UTC))
        close = time(13, 0) if d.isoformat() in self.early else time(16, 0)
        return (datetime.combine(d, time(9, 30), NY).astimezone(UTC), datetime.combine(d, close, NY).astimezone(UTC))

    def next_session(self, d: date) -> date:
        x = d + timedelta(days=1)
        for _ in range(15):
            if self.is_session(x):
                return x
            x += timedelta(days=1)
        raise ValueError(f"no session within 15 days after {d}")

    def holidays_between(self, a: date, b: date) -> tuple[set, set]:
        """(holidays, early closes) as ISO dates, for the execution simulator."""
        hol, early = set(), set()
        x = a
        while x <= b:
            if x.weekday() < 5 and not self.is_session(x):
                hol.add(x.isoformat())
            bb = self.bounds(x)
            if bb and bb[1].astimezone(NY).time() < time(16, 0):
                early.add(x.isoformat())
            x += timedelta(days=1)
        return hol, early


# ---------------------------------------------------------------------------------------------------- EDGAR clock
def acceptance_clock(path: Path | None = None) -> str:
    """'utc', 'new_york' (verified by check_acceptance_clock) or 'unverified'."""
    try:
        return json.loads((path or CLOCK_FILE).read_text(encoding="utf-8"))["clock"]
    except (OSError, ValueError, KeyError):
        return "unverified"


def parse_acceptance(raw: str, clock: str | None = None) -> tuple[datetime, str]:
    """EDGAR acceptanceDateTime -> (UTC time, basis). With an unverified clock, the later of the two readings."""
    naive = datetime.fromisoformat(raw.replace("Z", "").split(".")[0])
    as_utc = naive.replace(tzinfo=UTC)
    as_ny = naive.replace(tzinfo=NY).astimezone(UTC)
    clock = clock or acceptance_clock()
    if clock == "utc":
        return as_utc, "EDGAR acceptance time (clock verified: UTC)"
    if clock == "new_york":
        return as_ny, "EDGAR acceptance time (clock verified: New York time despite the Z)"
    return max(as_utc, as_ny), "EDGAR acceptance time, clock unverified: the later of the UTC and New York readings"


def check_acceptance_clock(pairs: list[tuple[str, str]]) -> dict:
    """pairs = (acceptanceDateTime from the submissions API, the same filing's time in the EDGAR Atom feed WITH its
    offset). Decides which clock acceptanceDateTime uses; needs every pair to agree with one reading."""
    votes = {"utc": 0, "new_york": 0, "neither": 0}
    for raw, feed in pairs:
        true = ts(feed)
        a_utc, _ = parse_acceptance(raw, "utc")
        a_ny, _ = parse_acceptance(raw, "new_york")
        if abs((a_utc - true).total_seconds()) <= 120:
            votes["utc"] += 1
        elif abs((a_ny - true).total_seconds()) <= 120:
            votes["new_york"] += 1
        else:
            votes["neither"] += 1
    n = len(pairs)
    clock = "utc" if n and votes["utc"] == n else "new_york" if n and votes["new_york"] == n else "unverified"
    return {"clock": clock, "pairs": n, "votes": votes}


# ---------------------------------------------------------------------------------------------------- availability
def _after_hours_floor(t: datetime, cal: Calendar | None) -> tuple[datetime, str]:
    ny = t.astimezone(NY)
    if ny.time() < time(17, 30):
        return t, ""
    cal = cal or Calendar()
    d = ny.date()
    nd = d + timedelta(days=1)
    for _ in range(10):                                  # the next business day (a weekday that is not a holiday)
        if cal.is_session(nd) or (nd.weekday() < 5 and nd.isoformat() not in cal.holidays):
            break
        nd += timedelta(days=1)
    return max(t, datetime.combine(nd, time(6, 0), NY).astimezone(UTC)), "; accepted after 17:30 New York: from 06:00 the next business day"


def available_at(rec: dict, cal: Calendar | None = None, clock: str | None = None) -> tuple[str | None, str]:
    """(available_at, basis) for one record. Never earlier than the evidence allows."""
    if rec.get("accepted_raw"):
        t, basis = parse_acceptance(rec["accepted_raw"], clock)
        t2, extra = _after_hours_floor(t + DISSEMINATION_LAG, cal)
        return iso(t2), basis + " + 1 minute" + extra
    if rec.get("accepted_at"):
        return iso(ts(rec["accepted_at"]) + DISSEMINATION_LAG), "acceptance time + 1 minute"
    if rec.get("filed"):
        cal = cal or Calendar()
        nd = cal.next_session(date.fromisoformat(rec["filed"][:10]))
        return iso(cal.bounds(nd)[0]), "filing DATE only: the open of the next session after it (hour unknown)"
    if rec.get("provider_at"):
        return rec["provider_at"], "provider timestamp"
    if rec.get("bar_end"):
        return rec["bar_end"], "end of the bar"
    return None, "no availability evidence: never used by a historical decision"


def accession_times(sub: dict, extra_pages: list | None = None) -> dict:
    """{accession: {accepted_raw, form, filed, report_date}} from an EDGAR submissions document (and older pages)."""
    out = {}
    for block in [((sub.get("filings") or {}).get("recent") or {})] + list(extra_pages or []):
        keys = ("accessionNumber", "acceptanceDateTime", "form", "filingDate", "reportDate")
        cols = [block.get(k) or [] for k in keys]
        items = block.get("items") or [""] * len(cols[0])
        docs = block.get("primaryDocument") or [""] * len(cols[0])
        for (acc, acc_dt, form, filed, rep), it, doc in zip(zip(*cols), items, docs):
            out[acc] = {"accepted_raw": acc_dt, "form": form, "filed": filed, "report_date": rep, "items": it, "primary_document": doc}
    return out


def from_companyfacts(cf: dict, acc: dict, ingested_at: str, cal: Calendar | None = None, clock: str | None = None,
                      concepts: set | None = None) -> list[dict]:
    """SEC companyfacts -> point-in-time records, one per (fact, filing), with revisions numbered per key."""
    cik = int(cf.get("cik") or 0)
    recs = []
    for tax, block in (cf.get("facts") or {}).items():
        for concept, body in block.items():
            name = f"{tax}:{concept}"
            if concepts and name not in concepts and concept not in concepts:
                continue
            for unit, rows in (body.get("units") or {}).items():
                for r in rows:
                    a = acc.get(r.get("accn"), {})
                    rec = {"entity": f"CIK{cik:010d}", "concept": name, "unit": unit, "period_start": r.get("start"),
                           "period_end": r.get("end"), "fy": r.get("fy"), "fp": r.get("fp"), "form": r.get("form"),
                           "frame": r.get("frame"), "value": r.get("val"), "accession": r.get("accn"), "filed": r.get("filed"),
                           "accepted_raw": a.get("accepted_raw"), "ingested_at": ingested_at,
                           "source": "SEC EDGAR companyfacts + submissions", "source_id": f"{r.get('accn')}|{name}|{unit}|{r.get('start')}|{r.get('end')}"}
                    rec["available_at"], rec["availability_basis"] = available_at(rec, cal, clock)
                    recs.append(rec)
    return number_revisions(recs)


def key(rec: dict) -> tuple:
    return (rec["entity"], rec["concept"], rec["unit"], rec.get("period_start"), rec["period_end"])


def number_revisions(recs: list[dict]) -> list[dict]:
    groups = {}
    for r in recs:
        groups.setdefault(key(r), []).append(r)
    for rs in groups.values():
        rs.sort(key=lambda r: (r["available_at"] or "9999", r.get("accession") or ""))
        prev = None
        for i, r in enumerate(rs, 1):
            r["revision"] = i
            r["original_value"] = rs[0]["value"]
            r["supersedes"] = prev["accession"] if prev else None
            r["changed_from_previous"] = bool(prev is not None and prev["value"] != r["value"])
            prev = r
    return recs


# ---------------------------------------------------------------------------------------------------- queries
def known_at(recs: list[dict], t: str) -> list[dict]:
    """Every record available at time t (UTC ISO). Records with no availability are never included."""
    return [r for r in recs if r.get("available_at") and r["available_at"] <= t]


def as_of(recs: list[dict], t: str, concept: str | None = None) -> dict:
    """{key: the latest revision available at t}: what the Brain could have known then, revisions included."""
    out = {}
    for r in known_at(recs, t):
        if concept and r["concept"] != concept and not r["concept"].endswith(":" + concept):
            continue
        k = key(r)
        if k not in out or r["available_at"] > out[k]["available_at"]:
            out[k] = r
    return out


def latest(recs: list[dict], concept: str | None = None) -> dict:
    return as_of(recs, "9999-12-31T23:59:59Z", concept)


def first_reported(recs: list[dict], concept: str | None = None) -> dict:
    out = {}
    for r in recs:
        if concept and r["concept"] != concept and not r["concept"].endswith(":" + concept):
            continue
        if r.get("revision") == 1:
            out[key(r)] = r
    return out


def filings_by(recs_or_acc, t: str, cal: Calendar | None = None, clock: str | None = None) -> list[dict]:
    """The filings that had been made public by time t (from an accession map)."""
    out = []
    for accn, a in recs_or_acc.items():
        av, basis = available_at({"accepted_raw": a.get("accepted_raw"), "filed": a.get("filed")}, cal, clock)
        if av and av <= t:
            out.append({"accession": accn, "form": a.get("form"), "filed": a.get("filed"), "available_at": av, "basis": basis})
    return sorted(out, key=lambda x: x["available_at"])


def leak_check(decided_at: str, used: list[dict]) -> dict:
    """Every piece of evidence a decision used must have been available before it. Returns the violations."""
    bad = [{"source_id": u.get("source_id") or u.get("accession") or u.get("id"), "available_at": u.get("available_at"),
            "decided_at": decided_at} for u in used if not u.get("available_at") or u["available_at"] > decided_at]
    return {"ok": not bad, "violations": bad, "checked": len(used)}


def revision_effect(recs: list[dict], t: str, concept: str | None = None) -> list[dict]:
    """Keys whose value as known at t differs from today's value: a backtest that used today's numbers for a
    decision at t used revised information."""
    then, now = as_of(recs, t, concept), latest(recs, concept)
    out = []
    for k, r in then.items():
        n = now.get(k)
        if n and n["value"] != r["value"]:
            out.append({"concept": r["concept"], "period_end": r["period_end"], "value_then": r["value"], "accession_then": r["accession"],
                        "value_now": n["value"], "accession_now": n["accession"], "revised_available_at": n["available_at"]})
    return out


def bar_records(symbol: str, bars: list[dict], minutes: int, source: str) -> list[dict]:
    """Market observations as point-in-time records: a bar is known at its end."""
    out = []
    for b in bars:
        start = ts(b["t"])
        end = start + timedelta(minutes=minutes)
        out.append({"entity": symbol, "concept": f"bar:{minutes}m", "period_end": iso(end), "value": b.get("c"),
                    "bar": b, "bar_end": iso(end), "available_at": iso(end), "availability_basis": "end of the bar",
                    "source": source, "source_id": f"{symbol}|{minutes}m|{b['t']}"})
    return out


def entity_at(former_names: list | None, current: str, when: str) -> str:
    """The registrant's name at a date, from EDGAR's formerNames ({name, from, to}); the current name otherwise."""
    for f in former_names or []:
        if (f.get("from") or "")[:10] <= when[:10] <= (f.get("to") or "9999")[:10]:
            return f["name"]
    return current


def entity_breaks(recs: list[dict], former_names: list | None, current: str, tol: float = 0.25) -> list[dict]:
    """Revisions where the registrant itself changed between two filings (a SPAC that became an operating company, a
    reorganization) and the value moved by more than `tol`: the first-filed number describes a different business.
    as_of() uses the latest revision known at the time, so it avoids this trap; first_reported() does not.
    (claude-3 found the case in FB63: NuScale's CIK first filed Spring Valley Acquisition Corp.'s 2021 results.)"""
    groups = {}
    for r in recs:
        groups.setdefault(key(r), []).append(r)
    out = []
    for k, rs in groups.items():
        rs = sorted(rs, key=lambda r: r["revision"])
        first = rs[0]
        e0 = entity_at(former_names, current, first.get("filed") or "")
        for later in rs[1:]:
            e1 = entity_at(former_names, current, later.get("filed") or "")
            a, b = float(first["value"]), float(later["value"])
            big = abs(b - a) > tol * max(abs(a), abs(b), 1e-9)
            if e0 != e1 and big:
                out.append({"concept": first["concept"], "period": f"{first.get('period_start') or ''}..{first['period_end']}",
                            "first": a, "first_filed": first["filed"], "first_entity": e0, "later": b, "later_filed": later["filed"],
                            "later_entity": e1, "kind": "entity change: the first filing describes another business"})
                break
    return out
