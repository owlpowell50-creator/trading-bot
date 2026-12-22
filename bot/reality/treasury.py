"""
bot/reality/treasury.py - Financial Brain 57.0: US Treasury auctions in the catalyst calendar.

Source: TreasuryDirect's securities web service (https://www.treasurydirect.gov/TA_WS/securities/...), public data,
no key. Connected with the owner's written approval: GRANT-0001 of REQ-0001 (chat, 6 Dec 2026). `fetch()` refuses to
connect unless that grant (or a later one) is valid, so the approval is enforced in code, not only written down.

Reads (GitHub only; the sandbox cannot reach the site):
  announced  /announced?format=json&days=N   auctions Treasury has announced: auction date, competitive close (ET),
                                              offering amount, CUSIP, term
  auctioned  /auctioned?format=json&type=T&days=N   held auctions of each type with results (high yield or discount
             rate, bid-to-cover, bidder classes); at most 250 per type, newest first (bills: about the last 25 weeks)
  (the /search endpoint answered HTTP 500 to a dated query on 6 Dec 2026, so it is not used)

Statuses (as in bot/reality/events.py):
  confirmed   announced by Treasury for this date; the time is the competitive close from the announcement
  historical  held; the result fields are filled
  tentative   projected by the Brain for a coupon term from its last auctions (median gap); labelled a projection,
              never presented as Treasury's date. Treasury's own quarterly tentative schedule is not read.
Point in time: a result counts as known from the competitive close + RESULT_DELAY_MIN minutes (an assumption:
Treasury posts results minutes after the close; the publication time itself is not in the data).

Expectations: what the market expected from an auction is the when-issued yield at the close, which is market data
this system does not have, so a 'tail' (auction surprise) is NOT computed. What is computed is a stated model
baseline: bid-to-cover and the indirect bidders' share against the average of the previous six auctions of the same
original term, labelled 'model baseline' (it describes demand relative to recent auctions, not a market surprise).
Reaction: the bond funds the long-term bot can hold (IEF 7-10 years, TLT 20+ years, SGOV bills) from the last
1-minute bar before the close to 30 minutes after, measured in the run from Alpaca SIP bars (prices never saved).
Treasury data is a US government work (public domain): the auction records themselves are saved.
"""
from __future__ import annotations

import json
import re
import statistics
import urllib.parse
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from ..data import ROOT

HOST = "www.treasurydirect.gov"
BASE = f"https://{HOST}/TA_WS/securities"
NY = ZoneInfo("America/New_York")
OUT = ROOT / "state" / "reality"
FILE = OUT / "treasury_auctions.json"
RESULT_DELAY_MIN = 15
BASELINE_N = 6
KEEP = ("cusip", "issueDate", "securityType", "securityTerm", "originalSecurityTerm", "maturityDate", "announcementDate",
        "auctionDate", "closingTimeCompetitive", "closingTimeNoncompetitive", "offeringAmount", "reopening", "cashManagementBillCMB",
        "floatingRate", "tips", "highYield", "highDiscountRate", "highInvestmentRate", "highPrice", "highDiscountMargin",
        "interestRate", "bidToCoverRatio", "competitiveAccepted", "competitiveTendered", "indirectBidderAccepted",
        "directBidderAccepted", "primaryDealerAccepted", "totalAccepted", "totalTendered", "allocationPercentage",
        "somaAccepted", "updatedTimestamp", "pdfFilenameAnnouncement", "pdfFilenameCompetitiveResults")


class Refused(PermissionError):
    pass


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------------------------------------------- approval gate
def approved(path=None) -> dict | None:
    """The owner's grant that allows connecting to TreasuryDirect, or None."""
    from . import approvals as AP
    return AP.valid_grant("CONNECT_EXTERNAL_SERVICE", {"host": HOST}, path=path)


# ---------------------------------------------------------------------------------------------------- parsing
def num(v) -> float | None:
    try:
        return float(str(v).replace(",", "")) if v not in (None, "", "null") else None
    except ValueError:
        return None


TERM_RX = re.compile(r"(\d+)-(Year|Month|Week|Day)")


def term_years(term: str | None) -> float | None:
    """'10-Year' -> 10; '29-Year 10-Month' -> 29.83; '13-Week' -> 0.25; '42-Day' -> 0.115."""
    if not term:
        return None
    y = 0.0
    found = False
    for n, unit in TERM_RX.findall(term):
        found = True
        y += int(n) * {"Year": 1, "Month": 1 / 12, "Week": 7 / 365.25, "Day": 1 / 365.25}[unit]
    return round(y, 4) if found else None


def close_at(rec: dict, field: str = "closingTimeCompetitive") -> datetime | None:
    """Auction date + competitive close ('01:00 PM', New York time) -> aware UTC datetime."""
    d = (rec.get("auctionDate") or "")[:10]
    t = (rec.get(field) or "").strip().upper()
    if not d:
        return None
    m = re.match(r"(\d{1,2}):(\d{2})\s*(AM|PM)", t)
    if not m:
        return None
    h, mi = int(m.group(1)) % 12, int(m.group(2))
    if m.group(3) == "PM":
        h += 12
    return datetime.combine(date.fromisoformat(d), time(h, mi), NY).astimezone(timezone.utc)


def kind(rec: dict) -> str:
    st = (rec.get("securityType") or "").title()
    if str(rec.get("tips")).lower() in ("yes", "true") or st == "Tips":
        return "TIPS"
    if str(rec.get("floatingRate")).lower() in ("yes", "true") or st == "Frn":
        return "FRN"
    if str(rec.get("cashManagementBillCMB")).lower() in ("yes", "true") or st == "Cmb":
        return "CMB"
    return {"Bill": "Bill", "Note": "Note", "Bond": "Bond"}.get(st, st or "?")


def instruments_for(rec: dict) -> list[str]:
    """The bots' instruments whose holdings sit at this part of the curve (bot/config.py US_INSTRUMENTS)."""
    k, y = kind(rec), term_years(rec.get("originalSecurityTerm") or rec.get("securityTerm")) or 0
    if k in ("Bill", "CMB") and y <= 0.26:
        return ["SGOV"]                                   # iShares 0-3 Month Treasury Bond ETF
    if k in ("Note", "Bond") and 7 <= y <= 10.5:
        return ["IEF"]                                    # iShares 7-10 Year Treasury Bond ETF
    if k == "Bond" and y >= 19.5:
        return ["TLT"]                                    # iShares 20+ Year Treasury Bond ETF
    return []


def major(rec: dict) -> bool:
    """Coupon auctions of 10 years and longer move the long end (and, on a weak result, equities)."""
    return kind(rec) in ("Note", "Bond") and (term_years(rec.get("originalSecurityTerm") or rec.get("securityTerm")) or 0) >= 9.5


def auction_id(rec: dict) -> str:
    return f"UST-{(rec.get('auctionDate') or '')[:10]}-{rec.get('cusip')}"


def has_result(rec: dict) -> bool:
    return num(rec.get("bidToCoverRatio")) is not None and (num(rec.get("highYield")) is not None
                                                             or num(rec.get("highDiscountRate")) is not None
                                                             or num(rec.get("highDiscountMargin")) is not None)


def result(rec: dict) -> dict | None:
    if not has_result(rec):
        return None
    comp = num(rec.get("competitiveAccepted"))
    share = (lambda k: (num(rec.get(k)) / comp) if comp and num(rec.get(k)) is not None else None)
    return {"high_yield_pct": num(rec.get("highYield")), "high_discount_rate_pct": num(rec.get("highDiscountRate")),
            "high_discount_margin_pct": num(rec.get("highDiscountMargin")), "bid_to_cover": num(rec.get("bidToCoverRatio")),
            "indirect_share": share("indirectBidderAccepted"), "direct_share": share("directBidderAccepted"),
            "dealer_share": share("primaryDealerAccepted"), "allocation_pct": num(rec.get("allocationPercentage")),
            "offering_amount": num(rec.get("offeringAmount"))}


# The service's live field names (seen 6 Dec 2026) differ from its documentation's list; both are read.
LIVE_NAMES = {"auctionDate": "competitiveAuctionCloseDate", "closingTimeCompetitive": "competitiveAuctionCloseTime",
              "closingTimeNoncompetitive": "noncompetitiveAuctionCloseTime", "tips": "inflationProtected",
              "cashManagementBillCMB": "cashManagementBill", "indirectBidderAccepted": "indirectBiddersCompetitiveParAwarded",
              "directBidderAccepted": "directBiddersCompetitiveParAwarded", "primaryDealerAccepted": "primaryDealersCompetitiveParAwarded",
              "competitiveAccepted": "subtotalCompetitiveParAwardedInsideOfOfferingAmount", "totalAccepted": "grandTotalParAwarded",
              "totalTendered": "grandTotalParRecognized", "allocationPercentage": "allottedAtHighYieldPercentage",
              "pdfFilenameCompetitiveResults": "treasuryAuctionResultsPressReleaseFileName",
              "pdfFilenameAnnouncement": "treasuryOfferingAnnouncementPressReleaseFileName"}


def normalize(rec: dict) -> dict:
    """One record in the documented names, whichever names the service used."""
    r = dict(rec)
    for doc, live in LIVE_NAMES.items():
        if r.get(doc) in (None, "") and r.get(live) not in (None, ""):
            r[doc] = r[live]
    if r.get("highDiscountRate") in (None, "") and (r.get("securityType") or "").title() == "Bill" and r.get("highRate") not in (None, ""):
        r["highDiscountRate"] = r["highRate"]               # bills: the high rate is the discount rate
    return r


def slim(rec: dict) -> dict:
    r = normalize(rec)
    return {k: r.get(k) for k in KEEP if r.get(k) not in (None, "")}


# ---------------------------------------------------------------------------------------------------- the reads (GitHub)
def _get(path: str, params: dict, http=None, grant_path=None) -> list[dict]:
    if not approved(grant_path):
        raise Refused(f"{HOST} is a new external service: it needs the owner's CONNECT_EXTERNAL_SERVICE grant (REQ-0001)")
    url = f"{BASE}/{path}?{urllib.parse.urlencode(params)}"
    if http is not None:
        st, body = http(url)
    else:
        from ..news.sources import http_get
        st, body = http_get(url, "application/json")
    if st != 200:
        raise RuntimeError(f"TreasuryDirect {path}: HTTP {st}")
    d = json.loads(body or b"[]")
    return d if isinstance(d, list) else (d.get("securityList") or d.get("securities") or [])


TYPES = ("Bill", "Note", "Bond", "CMB", "TIPS", "FRN")


def fetch(days_back: int = 400, http=None, grant_path=None, today: date | None = None) -> dict:
    """Announced auctions plus every type's auctions of the last `days_back` days (each type at most 250, newest first)."""
    today = today or datetime.now(timezone.utc).date()
    try:
        ann = _get("announced", {"format": "json", "days": 14}, http, grant_path)
    except RuntimeError:
        ann = _get("announced", {"format": "json"}, http, grant_path)
    hist, errors, truncated = [], [], []
    for typ in TYPES:
        try:
            rows = _get("auctioned", {"format": "json", "type": typ, "days": days_back}, http, grant_path)
        except RuntimeError as e:
            errors.append(f"auctioned {typ}: {e}")
            continue
        hist += rows
        if len(rows) >= 250:
            truncated.append(typ)
    if errors and not hist:
        raise RuntimeError("; ".join(errors))
    by = {}
    for r in [normalize(x) for x in hist + ann]:         # the announcement wins only where history has no row
        k = auction_id(r)
        if k not in by or (has_result(r) and not has_result(by[k])):
            by[k] = r
    recs = sorted((slim(r) for r in by.values()), key=lambda r: (r.get("auctionDate") or "", r.get("cusip") or ""))
    return {"fetched_at": now(), "source": f"TreasuryDirect securities web service ({BASE}), public domain",
            "approval": (approved(grant_path) or {}).get("id"), "days_back": days_back, "announced": len(ann),
            "history_rows": len(hist), "truncated_at_250": truncated, "errors": errors, "auctions": recs}


# ---------------------------------------------------------------------------------------------------- analysis
def baseline(recs: list[dict], rec: dict, n: int = BASELINE_N) -> dict | None:
    """Model baseline for one auction: mean bid-to-cover and indirect share of the previous n auctions of the same
    original term and kind, as known before this auction's close. None when fewer than 3 exist."""
    term = rec.get("originalSecurityTerm") or rec.get("securityTerm")
    t0 = close_at(rec)
    if not t0:
        return None
    prev = [r for r in recs if (r.get("originalSecurityTerm") or r.get("securityTerm")) == term and kind(r) == kind(rec)
            and has_result(r) and close_at(r) and close_at(r) + timedelta(minutes=RESULT_DELAY_MIN) <= t0]
    prev = sorted(prev, key=lambda r: close_at(r))[-n:]
    if len(prev) < 3:
        return None
    btc = [result(r)["bid_to_cover"] for r in prev]
    ind = [result(r)["indirect_share"] for r in prev if result(r)["indirect_share"] is not None]
    return {"source_type": "model baseline", "model": f"mean of the previous {len(prev)} {term} {kind(rec)} auctions",
            "bid_to_cover": statistics.mean(btc), "indirect_share": statistics.mean(ind) if ind else None,
            "auctions": [auction_id(r) for r in prev], "as_of": (close_at(prev[-1]) + timedelta(minutes=RESULT_DELAY_MIN)).isoformat()}


def assess_auction(recs: list[dict], rec: dict, reaction: dict | None = None) -> dict | None:
    res = result(rec)
    if not res:
        return None
    base = baseline(recs, rec)
    out = {"auction": auction_id(rec), "term": rec.get("securityTerm"), "kind": kind(rec), "result": res,
           "expectation": base, "surprise": None, "reaction": reaction,
           "not_computed": "auction tail: needs the when-issued yield at the close (market data this system does not have)"}
    if base:
        out["surprise"] = {"against": "model baseline (recent auctions), not the market's expectation",
                           "bid_to_cover_vs_baseline": res["bid_to_cover"] - base["bid_to_cover"],
                           "indirect_share_vs_baseline": (res["indirect_share"] - base["indirect_share"])
                           if res["indirect_share"] is not None and base["indirect_share"] is not None else None,
                           "demand": "weaker than recent auctions" if res["bid_to_cover"] < base["bid_to_cover"] else "stronger than recent auctions"}
        if reaction and reaction.get("return") is not None:
            weak = res["bid_to_cover"] < base["bid_to_cover"]
            fell = reaction["return"] < 0
            out["reaction_note"] = ("the fund fell after weaker demand (same direction as the demand reading)" if weak and fell else
                                    "the fund rose after stronger demand (same direction as the demand reading)" if (not weak and not fell) else
                                    "the fund moved AGAINST the demand reading: demand relative to recent auctions does not set the price")
    return out


def projected(recs: list[dict], today: str, terms=("2-Year", "3-Year", "5-Year", "7-Year", "10-Year", "20-Year", "30-Year")) -> list[dict]:
    """Next auction of each regular coupon term, projected from the median gap of its last six auctions. Labelled
    'tentative': a projection by the Brain, not Treasury's date."""
    out = []
    for term in terms:
        rs = sorted([r for r in recs if (r.get("originalSecurityTerm") or r.get("securityTerm")) == term and kind(r) in ("Note", "Bond")
                     and r.get("auctionDate")], key=lambda r: r["auctionDate"])
        recs_dated = [r for r in recs if r.get("auctionDate")]
        if len(rs) < 4:
            continue
        ds = [date.fromisoformat(r["auctionDate"][:10]) for r in rs[-7:]]
        gap = statistics.median([(b - a).days for a, b in zip(ds, ds[1:])])
        nxt = ds[-1] + timedelta(days=round(gap))
        while nxt.isoformat() <= today:
            nxt += timedelta(days=round(gap))
        if any(r["auctionDate"][:10] > today and (r.get("originalSecurityTerm") or r.get("securityTerm")) == term
               and kind(r) in ("Note", "Bond") for r in recs_dated):
            continue                                       # announced already (the nominal note or bond itself): the confirmed date stands
        out.append({"term": term, "date": nxt.isoformat(), "basis": f"last {term} auction {ds[-1]} + median gap of the last "
                    f"{len(ds) - 1} ({gap:g} days); a projection, not Treasury's schedule", "tolerance_days": 4})
    return out


def calendar_events(d: dict | None = None, now_at: str | None = None, bots: dict | None = None) -> list[dict]:
    """Treasury auctions as catalyst-calendar events (bot/reality/events.catalyst_calendar adds them)."""
    if d is None:
        try:
            d = json.loads(FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
    now_at = now_at or now()
    bots = bots or {}
    recs = d.get("auctions") or []
    reactions = d.get("reactions") or {}
    ev = []
    for r in recs:
        at = close_at(r)
        if not at:
            continue
        held = has_result(r)
        status = "historical" if held else ("confirmed" if at.isoformat() > now_at else "historical")
        inst = instruments_for(r)
        b = sorted({x for s in inst for x in bots.get(s, [])} | ({"day trader (SPY/QQQ)"} if major(r) else set()))
        e = {"id": auction_id(r), "at": at.isoformat(), "name": f"Treasury {r.get('securityTerm')} {kind(r)} auction"
             + (" (reopening)" if str(r.get("reopening")).lower() == "yes" else ""), "publisher": "U.S. Department of the Treasury",
             "kind": "Treasury auction", "major": major(r), "status": status, "cusip": r.get("cusip"),
             "basis": "TreasuryDirect: auction date and competitive close from Treasury's announcement" +
                      ("; result published" if held else ("" if status == "confirmed" else "; result not in the data yet")),
             "result_known_from": (at + timedelta(minutes=RESULT_DELAY_MIN)).isoformat(),
             "links": {"instruments": inst, "bots": b, "notes": ["00 - Daily Market Intelligence"]},
             "url": (f"https://{HOST}/instit/annceresult/press/preanre/{r['auctionDate'][:4]}/{r['pdfFilenameCompetitiveResults']}"
                     if held and r.get("pdfFilenameCompetitiveResults") else
                     f"https://{HOST}/auctions/upcoming/" if status == "confirmed" else f"https://{HOST}/auctions/auction-query/")}
        if held:
            e["result"] = result(r)
            a = assess_auction(recs, r, reactions.get(auction_id(r)))
            if a and a.get("surprise"):
                e["vs_baseline"] = a["surprise"]
            if a and a.get("reaction"):
                e["reaction"] = a["reaction"]
                e["reaction_note"] = a.get("reaction_note")
        ev.append(e)
    today = now_at[:10]
    for p in projected(recs, today):
        if p["date"] <= today:
            continue
        ev.append({"id": f"UST-projected-{p['term']}-{p['date']}", "at": f"{p['date']}T18:00:00+00:00", "date_only": True,
                   "name": f"Treasury {p['term']} auction (projected)", "publisher": "U.S. Department of the Treasury",
                   "kind": "Treasury auction", "major": (term_years(p["term"]) or 0) >= 9.5, "status": "tentative",
                   "basis": p["basis"], "links": {"instruments": instruments_for({"securityType": "Note", "originalSecurityTerm": p["term"]})
                                                  or instruments_for({"securityType": "Bond", "originalSecurityTerm": p["term"]}),
                                                  "bots": []}})
    return ev


def reaction_windows(recs: list[dict], since: str) -> list[dict]:
    """Auctions whose bond-fund reaction can be measured: held, coupon, an instrument the bots can hold."""
    out = []
    for r in recs:
        at = close_at(r)
        if at and has_result(r) and r["auctionDate"][:10] >= since and instruments_for(r) and kind(r) in ("Note", "Bond"):
            out.append({"id": auction_id(r), "close": at, "symbols": instruments_for(r) + ["SPY"]})
    return out


def measure_reactions(api, recs: list[dict], since: str, fetch_bars) -> dict:
    """GitHub: 1-minute SIP bars around each close; return from the last bar that ended at or before the close to
    the bar ending 30 minutes after. Prices are used here and only returns and content hashes are kept."""
    out, hashes = {}, {}
    for w in reaction_windows(recs, since):
        a = (w["close"] - timedelta(minutes=10)).isoformat()
        b = (w["close"] + timedelta(minutes=35)).isoformat()
        rets = {}
        for s in w["symbols"]:
            bars, h = fetch_bars(api, s, a, b, timeframe="1Min", adjustment="raw", feed="sip")
            hashes[f"{w['id']} {s}"] = h
            before = [x for x in bars if datetime.fromisoformat(x["t"].replace("Z", "+00:00")) + timedelta(minutes=1) <= w["close"]]
            after = [x for x in bars if datetime.fromisoformat(x["t"].replace("Z", "+00:00")) + timedelta(minutes=1) <= w["close"] + timedelta(minutes=30)]
            if before and after and after[-1]["t"] > before[-1]["t"]:
                rets[s] = float(after[-1]["c"]) / float(before[-1]["c"]) - 1
        main = [s for s in w["symbols"] if s != "SPY" and s in rets]
        if main:
            out[w["id"]] = {"symbol": main[0], "return": rets[main[0]], "spy": rets.get("SPY"),
                            "window": "last 1-minute bar ending at or before the competitive close -> bar ending 30 minutes after"}
    return {"reactions": out, "bars_sha256": hashes}


def summary(d: dict, now_at: str | None = None) -> dict:
    now_at = now_at or now()
    recs = d.get("auctions") or []
    held = [r for r in recs if has_result(r)]
    upcoming = [r for r in recs if close_at(r) and close_at(r).isoformat() > now_at]
    assessed = [assess_auction(recs, r, (d.get("reactions") or {}).get(auction_id(r))) for r in held if major(r)]
    assessed = [a for a in assessed if a and a.get("surprise")]
    rx = [a for a in assessed if a.get("reaction")]
    same = sum(1 for a in rx if "same direction" in (a.get("reaction_note") or ""))
    return {"auctions": len(recs), "with_results": len(held), "upcoming_confirmed": len(upcoming),
            "next": [{"id": auction_id(r), "at": close_at(r).isoformat(), "term": r.get("securityTerm"), "kind": kind(r)}
                     for r in sorted(upcoming, key=lambda r: close_at(r))[:8]],
            "major_with_baseline": len(assessed), "major_with_reaction": len(rx),
            "reaction_same_direction_as_demand": same,
            "reading": (f"{same} of {len(rx)} long-end auctions moved the bond fund in the direction of the demand reading; "
                        "with this few events that is a description, not evidence of a rule") if rx else "no reactions measured yet"}
