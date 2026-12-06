"""
bot/reality/events.py - Financial Brain 57.0: catalysts, and expectations against what actually happened.

Builds on the news agent (FB43): its official calendars (BLS, BEA, FOMC), company dates and events are the raw
material; this module adds statuses, links, expectation checks and the bots' upcoming-catalyst notice.

Statuses (never mixed):
  historical  it happened; the time is the source's own (an EDGAR acceptance time, an agency release time)
  confirmed   announced for this date by the event's own publisher (an agency calendar, a company press release)
  tentative   projected by the Brain from the publisher's past pattern (labelled as a projection, never as a date)
  scheduled   on a recurring official schedule whose occurrence is not yet published with a time

Expectations: a surprise is computed only against an expectation that has a SOURCE, a SOURCE TYPE and a TIMESTAMP
before the event. Types: 'consensus' (analyst estimates, only from the connected feed: the Alpaca news API, whose items
are Fiscal.ai's (Benzinga's form is parsed too), see bot/reality/consensus.py; any other source is refused), 'company guidance' (the issuer's own outlook,
from its filing, with the filing's acceptance time), 'model baseline' (a stated naive model on point-in-time data,
labelled as such). One exception to 'before the event', for consensus only: a publisher's item that QUOTES
the pre-release estimate after the release is accepted to measure the surprise, flagged as not visible before the
event (never usable for a decision taken before it). A positive
surprise is never read as a positive return: the market reaction is measured separately, or reported as missing.
Nothing here places an order or changes a rule; the notice for the bots is information only.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from ..data import ROOT

STATUSES = ("historical", "confirmed", "tentative", "scheduled")
SOURCE_TYPES = ("consensus", "company guidance", "model baseline")
CONSENSUS_PROVIDERS: tuple = ("Alpaca news API (Fiscal.ai / Benzinga items)", "Fiscal.ai (Alpaca news API)")   # the owner's
# existing Alpaca data subscription (FB43's feed): estimates as its items state them, see bot/reality/consensus.py
OUT = ROOT / "state" / "reality"


class Rejected(ValueError):
    pass


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------------------------------------------- expectations
def check_expectation(exp: dict | None, event_at: str) -> dict:
    """Refuse an expectation that cannot be traced: no source, no timestamp, recorded after the event, or a consensus
    figure from a provider this system does not have."""
    if not exp:
        raise Rejected("no expectation recorded for this event: a surprise cannot be computed (and is not guessed)")
    for k in ("value", "source", "source_type", "as_of"):
        if exp.get(k) in (None, ""):
            raise Rejected(f"expectation without its {k}: refused (an expectation must be traceable)")
    if exp["source_type"] not in SOURCE_TYPES:
        raise Rejected(f"unknown expectation type {exp['source_type']!r}")
    if exp["source_type"] == "consensus" and exp["source"] not in CONSENSUS_PROVIDERS:
        raise Rejected(f"consensus figure from {exp['source']!r} refused: it is not the connected consensus provider "
                       f"({', '.join(CONSENSUS_PROVIDERS)}); analyst expectations are never typed in or guessed")
    if exp["as_of"] >= event_at:
        if exp["source_type"] == "consensus" and exp.get("quoted_pre_release_estimate"):
            return dict(exp, usable_before_event=False,
                        note="the provider quoted its pre-release estimate after the release: it measures the surprise, "
                             "but nobody could have used it from this system before the event")
        raise Rejected(f"expectation dated {exp['as_of']} is not before the event ({event_at}): hindsight, refused")
    return dict(exp, usable_before_event=True)


def assess(event: dict, actual: dict | None, expectation: dict | None, reaction: dict | None = None,
           same_time_news: list | None = None) -> dict:
    """Expected vs actual vs market reaction for one event. Each part is reported as found or as missing."""
    out = {"event": event.get("id"), "event_at": event.get("at"), "metric": (actual or {}).get("metric"),
           "actual": actual, "expectation": None, "surprise": None, "reaction": reaction,
           "same_time_news": same_time_news, "notes": []}
    try:
        exp = check_expectation(expectation, event["at"])
        out["expectation"] = exp
        if actual and actual.get("value") is not None:
            d = float(actual["value"]) - float(exp["value"])
            out["surprise"] = {"difference": d, "relative": d / abs(float(exp["value"])) if float(exp["value"]) else None,
                               "against": exp["source_type"],
                               "within_guided_range": (exp.get("low") is not None and exp["low"] <= float(actual["value"]) <= exp["high"])
                               if exp.get("low") is not None else None}
            if exp["source_type"] != "consensus":
                out["notes"].append(f"surprise measured against {exp['source_type']}, not against the market's expectation: "
                                    "it cannot explain the price reaction on its own")
    except Rejected as e:
        out["expectation_rejected"] = str(e)
    if reaction is None:
        out["notes"].append("market reaction not measured (no price data for this event in this run)")
    elif out["surprise"] is not None:
        same_sign = (out["surprise"]["difference"] > 0) == (reaction.get("abnormal", reaction.get("return", 0)) > 0)
        out["notes"].append("the reaction had the same sign as the surprise" if same_sign else
                            "the reaction went the OTHER way from the surprise: a beat is not a rise")
    if same_time_news is None:
        out["notes"].append("other news at the same time not checked (the news store keeps recent weeks only)")
    return out


def model_baseline(recs: list[dict], concept: str, period_start: str, period_end: str, event_at: str) -> dict | None:
    """Naive seasonal baseline from point-in-time records: the same fiscal period a year earlier, as known before the
    event. Labelled 'model baseline'; never presented as what the market expected."""
    from . import pit as P
    known = P.as_of(recs, event_at, concept)
    ps, pe = datetime.fromisoformat(period_start), datetime.fromisoformat(period_end)
    best = None
    for (_, c, unit, s, e), r in known.items():
        if not s:
            continue
        ds, de = datetime.fromisoformat(s), datetime.fromisoformat(e)
        if abs((ps - ds).days - 364) <= 10 and abs((pe - de).days - 364) <= 10:
            best = r
    if not best:
        return None
    return {"value": best["value"], "source": f"SEC {best['form']} {best['accession']} (same period a year earlier)",
            "source_type": "model baseline", "as_of": best["available_at"], "model": "seasonal naive: last year's same quarter",
            "period": f"{best['period_start']}..{best['period_end']}"}


# ---------------------------------------------------------------------------------------------------- press releases
GUIDE_RX = re.compile(r"[Rr]evenue is expected to be \$\s?([\d.,]+)\s*(billion|million),?\s*plus or minus\s*(\d+(?:\.\d+)?)\s*%")
ACTUAL_RX = re.compile(r"(?:reported (?:record )?revenue for the (?:first|second|third|fourth) quarter ended [A-Z][a-z]+ \d{1,2}, \d{4},? of "
                       r"|[Rr]ecord quarterly revenue of |[Qq]uarterly revenue (?:was|of) |[Rr]evenue (?:for the quarter )?was |[Rr]evenue of )"
                       r"(?:a record )?\$\s?([\d.,]+)\s*(billion|million)")


def _amount(num: str, scale: str) -> float:
    return float(num.replace(",", "")) * (1e9 if scale == "billion" else 1e6)


def parse_release(text: str) -> dict:
    """Revenue and next-quarter revenue guidance from an earnings press release written in the common US form
    ('Revenue was $X billion'; 'Revenue is expected to be $Y billion, plus or minus Z%'). Returns what it found,
    never a guess: a release in another form gives nothing."""
    t = re.sub(r"\s+", " ", text)
    out = {}
    m = ACTUAL_RX.search(t)
    if m:
        out["revenue"] = _amount(m.group(1), m.group(2))
    g = GUIDE_RX.search(t)
    if g:
        mid = _amount(g.group(1), g.group(2))
        pct = float(g.group(3)) / 100
        out["guidance"] = {"mid": mid, "low": mid * (1 - pct), "high": mid * (1 + pct), "plus_minus_pct": pct * 100}
    return out


# ---------------------------------------------------------------------------------------------------- calendar
def _bots_symbols() -> dict:
    from ..config import US_INSTRUMENTS
    out = {v["symbol"]: ["long-term (core@v1 shadow)"] for v in US_INSTRUMENTS.values()}
    for s in ("SPY", "QQQ"):
        out.setdefault(s, []).append("day trader (orb-pair@v1 shadow)")
    for s in ("COST", "V"):
        out.setdefault(s, []).append("day trader (skill-pack@v1 shadow)")
    return out


MACRO_WORDS = re.compile(r"^(Consumer Price Index|The Employment Situation|Employment Situation|Producer Price Index|"
                         r"Personal Income and Outlays|Gross Domestic Product|GDP|Job Openings and Labor Turnover)", re.I)
REGIONAL = re.compile(r"by State|State |Metropolitan|County|Regional|Territor", re.I)


ITEM_KINDS = {"1.01": "material agreement", "1.02": "material agreement ended", "2.01": "acquisition or disposition",
              "2.03": "debt financing (new direct obligation)", "2.04": "debt acceleration", "2.05": "restructuring",
              "2.06": "impairment", "3.01": "delisting notice", "3.02": "unregistered equity sale", "4.01": "auditor change",
              "4.02": "restatement (non-reliance)", "5.01": "change in control", "5.02": "director or officer change",
              "5.03": "charter or bylaw change", "5.07": "shareholder vote", "7.01": "Regulation FD disclosure (often an investor presentation)",
              "8.01": "other material event"}
MAJOR_ITEMS = {"1.03", "2.01", "2.03", "2.04", "2.06", "3.01", "4.02", "5.01"}


def _item_name(item: str) -> str:
    try:
        from ..news.sources import ITEM_NAMES
        return ITEM_NAMES.get(item) or ITEM_KINDS.get(item, "filing")
    except Exception:                                    # noqa: BLE001
        return ITEM_KINDS.get(item, "filing")


def catalyst_calendar(now_at: str | None = None, root: Path | None = None) -> dict:
    """One calendar from the news agent's official calendars and company dates plus the issuers' 8-K item 2.02
    history (point-in-time files), each event with a status and its links to companies, bots and notes."""
    root = root or ROOT
    now_at = now_at or now()
    try:
        cal = json.loads((root / "state" / "news" / "calendar.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cal = {}
    bots = _bots_symbols()
    ev = []
    for r in cal.get("bls", []) + cal.get("bea", []):
        major = bool(MACRO_WORDS.search(r["name"])) and not REGIONAL.search(r["name"])
        ev.append({"id": f"MACRO-{r['at'][:16]}-{hashlib.sha1(r['name'].encode()).hexdigest()[:6]}", "at": r["at"], "name": r["name"],
                   "publisher": r["publisher"], "kind": "economic release", "major": major,
                   "status": "historical" if r["at"] <= now_at else "confirmed", "basis": "official release calendar (iCalendar)",
                   "links": {"bots": ["day trader", "long-term"] if major else [], "notes": ["00 - Daily Market Intelligence"]}, "url": r.get("url")})
    for r in cal.get("fomc", []):
        at = r.get("statement_at") or f"{r['date']}T19:00:00+00:00"
        ev.append({"id": f"FOMC-{r['date']}", "at": at, "name": "FOMC statement" + (" and projections" if r.get("projections") else ""),
                   "publisher": r["publisher"], "kind": "central bank decision", "major": True,
                   "status": "historical" if at <= now_at else "confirmed", "basis": "Federal Reserve meeting calendar",
                   "links": {"bots": ["day trader", "long-term"], "notes": ["00 - Daily Market Intelligence"]}, "url": r.get("url")})
    for r in cal.get("company_dates", []):
        at = f"{r['date']}T12:00:00+00:00"
        ev.append({"id": f"CO-{r['symbol']}-{r['date']}", "at": at, "date_only": True, "name": f"{r['name']} results",
                   "publisher": r["name"], "kind": "earnings announcement", "major": r["symbol"] in bots, "symbol": r["symbol"],
                   "status": "historical" if r["date"] < now_at[:10] else "confirmed",
                   "basis": "the company's own press release giving the date (time of day not stated)",
                   "links": {"bots": bots.get(r["symbol"], []), "events": [r.get("event_id")]}, "url": r.get("url")})
    pit_dir = root / "state" / "reality" / "pit"
    for f in sorted(pit_dir.glob("CIK*.json")) if pit_dir.exists() else []:
        d = json.loads(f.read_text(encoding="utf-8"))
        sym = (d.get("tickers") or [None])[0]
        rel = sorted([(v["accepted_raw"], a) for a, v in d.get("filings", {}).items()
                      if v.get("form") in ("8-K", "8-K/A") and "2.02" in (v.get("items") or "")])
        for accn, v in d.get("filings", {}).items():         # other material filings: agreements, debt, presentations ...
            if v.get("form") not in ("8-K", "8-K/A") or not v.get("accepted_raw"):
                continue
            for item in [x.strip() for x in (v.get("items") or "").split(",") if x.strip() and x.strip() not in ("2.02", "9.01")]:
                label = ITEM_KINDS.get(item, "material company filing")
                ev.append({"id": f"8K-{sym}-{accn}-{item}", "at": v["accepted_raw"].replace(".000Z", "Z"),
                           "name": f"{d.get('entity')}: 8-K item {item} ({_item_name(item)})", "publisher": d.get("entity"),
                           "kind": label, "major": item in MAJOR_ITEMS and sym in bots, "symbol": sym, "status": "historical",
                           "basis": "EDGAR acceptance time of the 8-K and its item codes (what the filing says it is about)",
                           "links": {"bots": bots.get(sym, []), "accession": accn, "company": d.get("entity")}})
        for acc_raw, accn in rel:
            ev.append({"id": f"ER-{sym}-{accn}", "at": acc_raw.replace(".000Z", "Z"), "name": f"{d.get('entity')} earnings release (8-K item 2.02)",
                       "publisher": d.get("entity"), "kind": "earnings announcement", "major": sym in bots, "symbol": sym,
                       "status": "historical", "basis": "EDGAR acceptance time of the 8-K (clock verified UTC)",
                       "links": {"bots": bots.get(sym, []), "accession": accn, "company": d.get("entity")}})
        if len(rel) >= 4:
            ts = [datetime.fromisoformat(x[0].replace("Z", "+00:00").replace(".000", "")) for x in rel[-4:]]
            gap = sum((b - a).days for a, b in zip(ts, ts[1:])) / 3
            nxt = ts[-1] + timedelta(days=round(gap))
            if nxt.isoformat() > now_at:
                ev.append({"id": f"ER-{sym}-projected-{nxt.date()}", "at": nxt.isoformat(), "name": f"{d.get('entity')} next earnings release (projected)",
                           "publisher": d.get("entity"), "kind": "earnings announcement", "major": sym in bots, "symbol": sym,
                           "status": "tentative", "basis": f"projected: last release + the average gap of the last four ({gap:.0f} days); "
                                                           "not announced by the company", "links": {"bots": bots.get(sym, [])}})
    try:                                                   # Treasury auctions (TreasuryDirect, owner's GRANT-0001)
        from . import treasury as T
        tfile = root / "state" / "reality" / "treasury_auctions.json"
        if tfile.exists():
            ev += T.calendar_events(json.loads(tfile.read_text(encoding="utf-8")), now_at, bots)
    except Exception as e:                                 # noqa: BLE001 - a broken file is reported, the rest of the calendar stands
        ev.append({"id": "UST-error", "at": now_at, "name": f"Treasury auctions not loaded: {e}", "kind": "Treasury auction",
                   "status": "historical", "major": False, "links": {}})
    for sym in ("NVDA", "COST", "V"):                      # consensus surprises (derived numbers) on the release events
        cf = root / "state" / "reality" / f"consensus_{sym}.json"
        if not cf.exists():
            continue
        rows = {r["release"]: r for r in json.loads(cf.read_text(encoding="utf-8")).get("rows") or []}
        for e in ev:
            if e.get("symbol") == sym and e["id"].startswith("ER-") and e["at"] in rows:
                e["consensus"] = rows[e["at"]]["assessment"]
    ev.sort(key=lambda e: e["at"])
    counts = {s: sum(1 for e in ev if e["status"] == s) for s in STATUSES}
    return {"built": now_at, "events": ev, "counts": counts,
            "sources": ["BLS iCalendar", "BEA iCalendar", "Federal Reserve FOMC calendar", "company press releases (news agent)",
                        "SEC EDGAR 8-K item 2.02 acceptance times", "TreasuryDirect auctions (announced and held; owner's GRANT-0001)",
                        "Benzinga consensus via the Alpaca news API (derived surprises on release events)"],
            "not_covered": ["Treasury's own quarterly tentative auction schedule (a PDF on home.treasury.gov): coupon auctions beyond "
                            "Treasury's announcements are the Brain's projections, labelled tentative",
                            "auction tails: the when-issued yield at the close is market data this system does not have",
                            "analyst consensus for companies other than NVIDIA, Costco and Visa (the same code runs for any symbol)",
                            "investor presentations and debt refinancings only as 8-K item codes (7.01, 1.01, 2.03) for the companies with "
                            "point-in-time files: the documents' contents are not read",
                            "regulatory decisions outside companies' own filings: no structured source connected"]}


def bots_notice(cal: dict, now_at: str | None = None, days: int = 7) -> dict:
    """Upcoming major catalysts for the bots' instruments in the next `days` days. Information only: it changes no
    rule and starts no trade; adopting a restriction is the owner's decision."""
    now_at = now_at or now()
    end = (datetime.fromisoformat(now_at.replace("Z", "+00:00")) + timedelta(days=days)).isoformat()
    up = [e for e in cal["events"] if now_at < e["at"] <= end and e.get("major")]
    return {"built": now_at, "window_days": days, "upcoming": up,
            "note": "information for the bots' operators and the risk officer; not a trading rule or a restriction"}


REVENUE_CONCEPTS = ("us-gaap:Revenues", "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax")


def release_quarter(recs: list[dict], release_at: str) -> tuple[str, str] | None:
    """The fiscal quarter a results release reports: a ~3-month period that ENDED within the 70 days before it.
    None when the filings do not tag that quarter (fourth quarters are annual-only in a 10-K, and the newest 10-Q
    may not be filed yet): the quarter is then not guessed."""
    from datetime import date as D
    rd = D.fromisoformat(release_at[:10])
    qs = sorted({(x["period_start"], x["period_end"]) for x in recs if x["concept"] in REVENUE_CONCEPTS and x.get("period_start")
                 and 0 < (rd - D.fromisoformat(x["period_end"])).days <= 70
                 and 80 <= (D.fromisoformat(x["period_end"]) - D.fromisoformat(x["period_start"])).days <= 100})
    return qs[-1] if qs else None


def xbrl_revenue(recs: list[dict], q: tuple[str, str]) -> dict | None:
    """The quarter's revenue as first reported in XBRL (10-Q), to validate a number read from a press release."""
    for c in REVENUE_CONCEPTS:
        rs = sorted([x for x in recs if x["concept"] == c and x.get("period_start") == q[0] and x["period_end"] == q[1]],
                    key=lambda x: x["revision"])
        if rs:
            return rs[0]
    return None


def q4_from_annual(recs: list[dict], release_at: str) -> dict | None:
    """A fourth quarter is not tagged on its own: fiscal year (10-K) minus the year's three 10-Q quarters."""
    from datetime import date as D
    rd = D.fromisoformat(release_at[:10])
    for c in REVENUE_CONCEPTS:
        fy = sorted([x for x in recs if x["concept"] == c and x.get("period_start") and x["revision"] == 1
                     and 0 < (rd - D.fromisoformat(x["period_end"])).days <= 70
                     and 350 <= (D.fromisoformat(x["period_end"]) - D.fromisoformat(x["period_start"])).days <= 380],
                    key=lambda x: x["period_end"])
        if not fy:
            continue
        f = fy[-1]
        qs = {}
        for x in recs:
            if x["concept"] == c and x.get("period_start") and x["revision"] == 1 and x["period_start"] >= f["period_start"] \
                    and x["period_end"] < f["period_end"] and 80 <= (D.fromisoformat(x["period_end"]) - D.fromisoformat(x["period_start"])).days <= 100:
                qs[(x["period_start"], x["period_end"])] = float(x["value"])
        if len(qs) == 3:
            last_end = max(e for _, e in qs)
            start = (D.fromisoformat(last_end) + timedelta(days=1)).isoformat()
            return {"period": (start, f["period_end"]),
                    "value": float(f["value"]) - sum(qs.values()), "basis": f"fiscal year {f['accession']} minus the three 10-Q quarters"}
    return None


def expectation_checks(symbol: str, rows: list[dict], recs: list[dict], reactions: dict, tol: float = 0.02) -> list[dict]:
    """For each release: the quarter, the actual revenue (press release, validated against XBRL when the 10-Q
    exists), and three expectation checks: consensus (computed in the GitHub run from the licensed provider, see
    bot/reality/consensus.py; here only a pointer), the previous release's guidance, a seasonal baseline."""
    out = []
    for i, r in enumerate(rows):
        event = {"id": f"ER-{symbol}-{r['accession']}", "at": r["at"]}
        q = release_quarter(recs, r["at"])
        rev = r.get("revenue")
        ref, ref_basis = None, None
        if q:
            x = xbrl_revenue(recs, q)
            if x:
                ref, ref_basis = float(x["value"]), f"the 10-Q XBRL value ({x['accession']})"
        else:
            q4 = q4_from_annual(recs, r["at"])
            if q4:
                q, ref, ref_basis = q4["period"], q4["value"], q4["basis"]
        if rev and ref:
            diff = abs(rev - ref) / ref
            if diff <= tol:
                validation = f"matches {ref_basis} {ref:,.0f} within {diff:.2%}"
            else:
                validation = f"REJECTED: the number read from the release ({rev:,.0f}) is {diff:.0%} away from {ref_basis} {ref:,.0f}"
                rev = None
        elif rev:
            validation = "UNVALIDATED: no filed XBRL value for this quarter yet, so no surprise is computed from it"
            rev = None
        else:
            validation = "no revenue sentence found in the release"
        actual = {"metric": "quarterly revenue (press release)", "value": rev, "source": r.get("document"),
                  "period": f"{q[0]}..{q[1]}" if q else None, "validation": validation} if rev else None
        prev = rows[i - 1] if i else None
        guide = None
        if prev and prev.get("guidance"):
            g = prev["guidance"]
            guide = {"value": g["mid"], "low": g["low"], "high": g["high"], "source": prev.get("document"),
                     "source_type": "company guidance", "as_of": prev["at"]}
        base = None
        if q:
            for c in REVENUE_CONCEPTS:
                base = model_baseline(recs, c, q[0], q[1], r["at"])
                if base:
                    break
        react = reactions.get(r["at"])
        out.append({"release": r["at"], "accession": r["accession"], "quarter": f"{q[0]}..{q[1]}" if q else None,
                    "actual_validation": validation,
                    "vs_consensus": {"see": f"state/reality/consensus_{symbol}.json",
                                     "why": "the estimates are Benzinga's (licensed): the surprise is computed in the GitHub run and "
                                            "only derived numbers are saved there"},
                    "vs_company_guidance": assess(event, actual, guide, react),
                    "vs_model_baseline": assess(event, actual, base, react)})
    return out
