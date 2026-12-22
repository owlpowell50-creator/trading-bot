"""
bot/reality/forward_checks.py - Financial Brain 62.0: what has to be confirmed on FRESH data, registered before the
data exists, and evaluated by the daily Reality job as the data arrives.

Each check is a record in a hash-chained log (state/reality/forward_checks.jsonl): what will be checked, the pass
criteria, the data it needs, the earliest date it can be judged and the deadline. It is registered BEFORE the first
data it is judged on exists (registration time is in the record; the chain makes a later edit visible). Evaluations
are appended as new records only when the result or its evidence changes. Results:
  PENDING     the data is not there yet (or not all of it)
  PASS        every criterion met on data that did not exist when the check was registered
  FAIL        a criterion failed (the failure is kept; a check is never re-registered to make it pass)
  INCOMPLETE  the deadline passed without enough data to judge
A PASS is what lets a capability be called PROSPECTIVELY VALIDATED, for that check's scope only. Nothing here starts
the owner's separate 30-day experiment or places an order: the bots stay in the mode the owner set (no-trade).
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from ..data import ROOT
from ..learn.core import Log

FILE = ROOT / "state" / "reality" / "forward_checks.jsonl"
START = "2026-12-07"
FINAL = ("PASS", "FAIL", "INCOMPLETE")


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load(p: Path, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _jsonl(p: Path) -> list[dict]:
    try:
        return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    except (OSError, ValueError):
        return []


def sessions(root: Path, start: str, n: int) -> list[str]:
    cal = _load(root / "state" / "reality" / "calendar.json", {}) or {}
    days = sorted(s["date"] if isinstance(s, dict) else s for s in cal.get("sessions") or [])
    return [d for d in days if d >= start][:n]


# ---------------------------------------------------------------------------------------------------- the checks
BASE_CHECKS = [
    {"id": "FC-01", "capability": "portfolio accounting (59.0)",
     "statement": "Both paper ledgers, rebuilt from the bots' records and from the broker's own history, reconcile with the "
                  "broker after each of the first 10 NYSE sessions from 7 Dec 2026.",
     "criteria": {"sessions": 10, "min_observed": 9, "all_observed_ok": True},
     "data": "state/reality/accounting_history.jsonl (one line per daily Reality run)", "earliest": "2026-12-07", "deadline": "2026-12-23"},
    {"id": "FC-02", "capability": "shadow research mode (62.0)",
     "statement": "Every shadow decision the day trader journals from 7 Dec 2026 becomes a prediction stamped at its decision "
                  "time (not later) and is resolved after its 15:55 New York horizon, for 10 sessions.",
     "criteria": {"sessions": 10, "every_decision_registered": True, "every_due_prediction_resolved_within_days": 2},
     "data": "state/learn/journal.jsonl + state/reality/predictions.jsonl", "earliest": "2026-12-07", "deadline": "2026-12-23"},
    {"id": "FC-05", "capability": "consensus + point in time + expectations engine (55.0, 57.0)",
     "statement": "Costco's next results release (projected around 10 Dec 2026): its 8-K item 2.02 enters the point-in-time "
                  "file with available_at no earlier than its EDGAR acceptance + 1 minute (06:00 the next business day when "
                  "accepted after 17:30 New York); a Benzinga consensus item for the release is found (a "
                  "preview before it or a scorecard within 24 hours after it); the EPS surprise and the next session's "
                  "abnormal return against SPY are recorded within 2 sessions of the release.",
     "criteria": {"symbol": "COST", "cik": 909832, "pit_rule": "acceptance + 1 minute", "consensus_within_hours": 24,
                  "recorded_within_sessions": 2},
     "data": "state/reality/pit/CIK0000909832.json, earnings_COST.json, consensus_COST.json", "earliest": "2026-12-07", "deadline": "2026-12-31"},
    {"id": "FC-06", "capability": "level 4 execution (58.0)",
     "statement": "Any paper order either bot places from 7 Dec 2026: level 4 meets the same pre-registered criteria as the "
                  "historical check (market orders median |error| <= 2 bps vs the paper fill and not worse than level 3; "
                  "first bracket leg agreement >= 90%). The bots are in the owner's no-trade mode, so this stays PENDING "
                  "until the owner lets them trade; the shadow brackets get a level-4 resolution alongside level 3 "
                  "(information, not a pass).",
     "criteria": {"market_median_abs_bps_max": 2.0, "level4_not_worse_than_level3": True, "bracket_first_leg_agreement_min": 0.9,
                  "min_orders": 5},
     "data": "state/reality/level4_forward.json", "earliest": "2026-12-07", "deadline": "2027-03-31"},
    {"id": "FC-07", "capability": "catalyst calendar (57.0)",
     "statement": "The FOMC statement of 9 Dec 2026 is published at the calendar's time (19:00 UTC, within 15 minutes) "
                  "according to the Federal Reserve's own press-release feed, and the Consumer Price Index of 10 Dec 2026 "
                  "at 13:30 UTC according to BLS's release page.",
     "criteria": {"FOMC": {"at": "2026-12-09T19:00:00+00:00", "tolerance_min": 15},
                  "CPI": {"at": "2026-12-10T13:30:00+00:00", "tolerance_min": 5}},
     "data": "state/reality/official_times.json", "earliest": "2026-12-09", "deadline": "2026-12-14"},
    {"id": "FC-08", "capability": "security master: share-class changes and reorganizations (56.0)",
     "statement": "Every stock merger, stock-and-cash merger and unit split Alpaca reports for any US symbol with an "
                  "effective date from 7 Dec 2026 to 31 Jan 2027 becomes exactly one ledger conversion per holding: a "
                  "100-share holding at cost 100 ends with 100 x ratio new shares (per leg), the cost carried over less "
                  "any cash, applied once even when fed twice; mergers between classes of one issuer (same CUSIP issuer "
                  "number) are typed share-class changes; unit splits without the issuer's cost split are refused, not guessed.",
     "criteria": {"min_events": 1, "invariants": ["shares = 100 x ratio per leg", "cost carried = 100 x 100 - cash", "applied once",
                                                  "same issuer number -> share_class_change", "multi-leg without cost fractions refused"]},
     "data": "state/reality/ca_forward.json", "earliest": "2026-12-07", "deadline": "2027-02-05"},
]


def register(checks: list[dict] | None = None, path: Path | None = None, at: str | None = None) -> list[str]:
    """Register checks not yet in the log. A registered check is never re-registered or edited."""
    L = Log(path or FILE)
    added = []
    for c in checks or BASE_CHECKS:
        if L.get(c["id"]):
            continue
        L.append("check", c["id"], {**c, "registered_at": at or now(),
                                    "registered_before_data": True}, "bot/reality/forward_checks.py")
        added.append(c["id"])
    return added


def amend(check_id: str, note: str, by: str, path: Path | None = None, at: str | None = None) -> str:
    """A dated correction of a registered check's wording, kept next to it (the registration is never edited). Only
    allowed before the check's earliest date, i.e. before any data it is judged on exists."""
    L = Log(path or FILE)
    reg = L.get(check_id)
    if not reg:
        raise ValueError(f"no check {check_id}")
    at = at or now()
    if at[:10] >= reg["data"]["earliest"]:
        raise ValueError(f"{check_id} is judged from {reg['data']['earliest']}: its wording can no longer be amended")
    n = sum(1 for r in L.load() if r["kind"] == "amendment" and r.get("ref") == check_id) + 1
    rid = f"AMEND-{check_id}-{n}"
    L.append("amendment", rid, {"note": note, "by": by, "at": at, "criteria_changed": False}, "bot/reality/forward_checks.py", ref=check_id)
    return rid


def finding(check_id: str, note: str, by: str, path: Path | None = None, at: str | None = None) -> str:
    """A dated note kept next to a registered check while it runs: a defect found in its evidence or in the code that
    produces it, and what was done. It never changes the statement or the criteria (the registration is not edited
    and the check is not re-registered); it is there so a later result is read with what happened on the way."""
    L = Log(path or FILE)
    if not L.get(check_id):
        raise ValueError(f"no check {check_id}")
    n = sum(1 for r in L.load() if r["kind"] == "finding" and r.get("ref") == check_id) + 1
    rid = f"FIND-{check_id}-{n}"
    L.append("finding", rid, {"note": note, "by": by, "at": at or now(), "criteria_changed": False}, "bot/reality/forward_checks.py", ref=check_id)
    return rid


def treasury_checks(d: dict, today: str) -> list[dict]:
    """FC-03 / FC-04, built from the first Treasury fetch (before 7 Dec): the announced auctions of 7-11 Dec and the
    projected coupon auctions of the next six weeks, listed by id so they cannot be chosen after the fact."""
    from . import treasury as T
    recs = d.get("auctions") or []
    week = [T.auction_id(r) for r in recs if "2026-12-07" <= (r.get("auctionDate") or "")[:10] <= "2026-12-11"]
    proj = [p for p in T.projected(recs, today) if p["date"] <= "2027-01-22"]
    out = []
    if week:
        out.append({"id": "FC-03", "capability": "Treasury auctions in the catalyst calendar (57.0)",
                    "statement": f"The {len(week)} Treasury auctions announced for 7-11 Dec 2026 are held on their announced "
                                 "dates and their results (high yield or rate, bid-to-cover) appear in TreasuryDirect's data "
                                 "within 1 day of the close; each was 'confirmed' in the calendar before its close.",
                    "criteria": {"auctions": week, "result_within_days": 1},
                    "data": "state/reality/treasury_auctions.json", "earliest": "2026-12-07", "deadline": "2026-12-14"})
    if proj:
        out.append({"id": "FC-04", "capability": "Treasury auction projections (tentative) (57.0)",
                    "statement": "Each coupon auction the Brain projected (status 'tentative') for 7 Dec 2026 - 22 Jan 2027 is "
                                 "announced by Treasury within 4 days of the projected date.",
                    "criteria": {"projections": [{"term": p["term"], "date": p["date"]} for p in proj], "tolerance_days": 4},
                    "data": "state/reality/treasury_auctions.json", "earliest": "2026-12-07", "deadline": "2027-01-29"})
    return out


# ---------------------------------------------------------------------------------------------------- evaluators
FC01_LEDGERS = ("long-term (broker history)", "day-trader (broker history)")


def _fc01(c, root, today):
    """A session is observed only when BOTH ledgers were reconciled against the broker's own history that day (the
    statement says 'both paper ledgers'). The daily line leaves out a ledger whose broker was not read after the
    session closed (bot/reality/fresh.py), and the last line written for a session is the one judged, so a later
    correction replaces a first line that counted too much. Fewer than the registered minimum of observed sessions
    is INCOMPLETE, never a PASS; a break on any observed ledger is a FAIL."""
    days = sessions(root, START, c["criteria"]["sessions"])
    hist = [r["data"] for r in Log(root / "state" / "reality" / "accounting_history.jsonl").load() if r.get("kind") == "accounting"]
    seen = {}
    for h in hist:
        if h.get("session") in days:
            seen[h["session"]] = h
    bad = [(d, a) for d, h in seen.items() for a, v in (h.get("accounts") or {}).items() if "broker history" in a and not v.get("ok")]
    observed = sorted(d for d, h in seen.items() if all(a in (h.get("accounts") or {}) for a in FC01_LEDGERS))
    missing = {d: (h.get("not_observed") or {a: "no reconciliation in the day's line" for a in FC01_LEDGERS if a not in (h.get("accounts") or {})})
               for d, h in sorted(seen.items()) if d not in observed}
    ev = {"sessions": days, "observed": observed, "breaks": bad}
    if missing:
        ev["not_observed"] = missing
        left = [d for d in days if d not in seen and d >= today]
        if len(observed) + len(left) < c["criteria"]["min_observed"]:
            ev["cannot_reach_min_observed"] = {"observed": len(observed), "sessions_left": len(left), "needed": c["criteria"]["min_observed"]}
    if bad:
        return "FAIL", ev
    if days and today > days[-1]:
        return ("PASS" if len(observed) >= c["criteria"]["min_observed"] else "INCOMPLETE"), ev
    return "PENDING", ev


def _fc02(c, root, today):
    days = sessions(root, START, c["criteria"]["sessions"])
    if not days:
        return "PENDING", {"why": "no calendar"}
    j = [r for r in _jsonl(root / "state" / "learn" / "journal.jsonl") if r.get("kind") == "decision"
         and (r.get("data") or {}).get("action") == "shadow-enter" and (r["data"].get("decision_ts") or "")[:10] in days]
    preds = {r["id"]: r for r in _jsonl(root / "state" / "reality" / "predictions.jsonl") if r.get("kind") == "prediction"}
    res = {r["ref"] for r in _jsonl(root / "state" / "reality" / "predictions.jsonl") if r.get("kind") == "resolution"}
    missing, late, unresolved = [], [], []
    for r in j:
        d = r["data"]
        pid = f"PRED-{d.get('version')}-{d['instrument']['ticker']}-{d['decision_ts']}"
        p = preds.get(pid)
        if not p:
            missing.append(pid)
            continue
        if p["data"].get("predicted_at") != d["decision_ts"]:
            late.append(pid)
        if pid not in res and (d["decision_ts"][:10] < today):
            unresolved.append(pid)
    ev = {"decisions": len(j), "registered": len(j) - len(missing), "missing": missing[:5], "stamp_mismatch": late[:5],
          "unresolved_after_their_day": unresolved[:5]}
    if late:
        return "FAIL", ev
    if today > days[-1]:
        if missing or unresolved:
            return "FAIL", ev
        return ("PASS" if j else "INCOMPLETE"), ev
    return "PENDING", ev


def _fc03(c, root, today):
    d = _load(root / "state" / "reality" / "treasury_auctions.json", {}) or {}
    from . import treasury as T
    by = {T.auction_id(r): r for r in d.get("auctions") or []}
    held, waiting, moved = [], [], []
    for aid in c["criteria"]["auctions"]:
        r = by.get(aid)
        if r is None:
            moved.append(aid)                    # the id holds the date: a missing id means the date or CUSIP changed
        elif T.has_result(r):
            held.append(aid)
        else:
            waiting.append(aid)
    ev = {"held_with_result": len(held), "waiting": waiting, "not_found_on_announced_date": moved, "fetched_at": d.get("fetched_at")}
    if not waiting and not moved:
        return "PASS", ev
    if moved and today > "2026-12-11":
        return "FAIL", ev
    if today > c["deadline"]:
        return "FAIL" if waiting or moved else "PASS", ev
    return "PENDING", ev


def _fc04(c, root, today):
    from datetime import date
    from . import treasury as T
    d = _load(root / "state" / "reality" / "treasury_auctions.json", {}) or {}
    recs = d.get("auctions") or []
    out, open_ = [], []
    tol = c["criteria"]["tolerance_days"]
    for p in c["criteria"]["projections"]:
        pd = date.fromisoformat(p["date"])
        # nominal fixed-coupon notes and bonds only, as in the projection itself (treasury.projected): a TIPS or a
        # floating-rate reopening carries the same original term (5-Year, 2-Year) and is not the projected auction
        hits = [r for r in recs if (r.get("originalSecurityTerm") or r.get("securityTerm")) == p["term"] and r.get("auctionDate")
                and T.kind(r) in ("Note", "Bond") and abs((date.fromisoformat(r["auctionDate"][:10]) - pd).days) <= 10]
        if hits:
            best = min(hits, key=lambda r: abs((date.fromisoformat(r["auctionDate"][:10]) - pd).days))
            delta = (date.fromisoformat(best["auctionDate"][:10]) - pd).days
            out.append({"term": p["term"], "projected": p["date"], "announced": best["auctionDate"][:10], "days_off": delta, "ok": abs(delta) <= tol})
        elif today <= p["date"]:
            open_.append(p)
        else:
            out.append({"term": p["term"], "projected": p["date"], "announced": None, "ok": False})
    ev = {"judged": out, "open": open_}
    if open_ and today <= c["deadline"]:
        return "PENDING", ev
    return ("PASS" if out and all(x["ok"] for x in out) else "FAIL"), ev


def _fc05(c, root, today):
    pit = _load(root / "state" / "reality" / "pit" / f"CIK{c['criteria']['cik']:010d}.json", {}) or {}
    new = sorted([(v["accepted_raw"], a, v) for a, v in (pit.get("filings") or {}).items()
                  if v.get("form") in ("8-K", "8-K/A") and "2.02" in (v.get("items") or "") and (v.get("accepted_raw") or "")[:10] >= START])
    if not new:
        return ("INCOMPLETE" if today > c["deadline"] else "PENDING"), {"why": "no new Costco results 8-K yet"}
    acc_raw, accn, v = new[0]
    from datetime import timedelta
    from . import pit as P
    acc, _ = P.parse_acceptance(acc_raw)
    av, basis = P.available_at(v)
    ok_pit = bool(av) and datetime.fromisoformat(av.replace("Z", "+00:00")) >= acc + timedelta(minutes=1)
    cons = _load(root / "state" / "reality" / "consensus_COST.json", {}) or {}
    row = next((r for r in cons.get("rows") or [] if r.get("accession") == accn), None)
    c0 = (row or {}).get("consensus") or {}
    est_at = c0.get("published_at") or ((c0.get("eps") or {}).get("published_at"))
    in_time = bool(est_at) and (c0.get("point_in_time", {}).get("usable_before_the_release") or
                                datetime.fromisoformat(est_at.replace("Z", "+00:00")) <= acc + timedelta(hours=c["criteria"]["consensus_within_hours"]))
    measured = bool(row and row["assessment"]["status"] == "MEASURED" and in_time)
    reaction = bool(row and row["assessment"].get("abnormal_return") is not None)
    ev = {"accession": accn, "accepted": acc_raw, "available_at": av, "basis": basis, "pit_rule_ok": ok_pit, "consensus": (row or {}).get("assessment"),
          "consensus_point_in_time": ((row or {}).get("consensus") or {}).get("point_in_time")}
    days = sessions(root, acc_raw[:10], 4)
    due = days[2] if len(days) > 2 else None
    if ok_pit and measured and reaction:
        return "PASS", ev
    if ok_pit is False:
        return "FAIL", ev
    if due and today > due:
        return "FAIL", ev
    return "PENDING", ev


def _fc06(c, root, today):
    d = _load(root / "state" / "reality" / "level4_forward.json", {}) or {}
    s = d.get("summary") or {}
    n = (s.get("market_orders") or 0)
    ev = {"paper_orders_since_7_dec": d.get("filled", 0), "summary": s, "shadow_level4": d.get("shadow")}
    if n < c["criteria"]["min_orders"]:
        return ("INCOMPLETE" if today > c["deadline"] else "PENDING"), ev
    met = s.get("criteria_met") or {}
    return ("PASS" if met and all(met.values()) else "FAIL"), ev


def _fc07(c, root, today):
    o = _load(root / "state" / "reality" / "official_times.json", {}) or {}
    out = {}
    for k, spec in c["criteria"].items():
        got = (o.get(k) or {}).get("published_at")
        if not got:
            out[k] = None
            continue
        dt = abs((datetime.fromisoformat(got.replace("Z", "+00:00")) - datetime.fromisoformat(spec["at"])).total_seconds()) / 60
        out[k] = {"published_at": got, "minutes_off": round(dt, 1), "ok": dt <= spec["tolerance_min"], "source": (o.get(k) or {}).get("source")}
    if all(v and v["ok"] for v in out.values()):
        return "PASS", out
    if any(v and not v["ok"] for v in out.values()):
        return "FAIL", out
    return ("INCOMPLETE" if today > c["deadline"] else "PENDING"), out


def _fc08(c, root, today):
    d = _load(root / "state" / "reality" / "ca_forward.json", {}) or {}
    ev = {"events": d.get("events", 0), "checked": d.get("checked", 0), "failures": (d.get("failures") or [])[:5],
          "share_class_changes": d.get("share_class_changes", 0), "refused_multi_leg": d.get("refused_multi_leg", 0), "fetched_at": d.get("fetched_at")}
    if d.get("failures"):
        return "FAIL", ev
    if today > c["deadline"]:
        return ("PASS" if d.get("checked", 0) >= c["criteria"]["min_events"] else "INCOMPLETE"), ev
    return "PENDING", ev


EVAL = {"FC-01": _fc01, "FC-02": _fc02, "FC-03": _fc03, "FC-04": _fc04, "FC-05": _fc05, "FC-06": _fc06, "FC-07": _fc07, "FC-08": _fc08}


def evaluate(root: Path | None = None, path: Path | None = None, today: str | None = None) -> dict:
    """Judge every registered check on the data now present; append an evaluation only when it changed."""
    root = root or ROOT
    L = Log(path or FILE)
    recs = L.load()
    checks = [r for r in recs if r["kind"] == "check"]
    last = {}
    for r in recs:
        if r["kind"] == "evaluation":
            last[r["ref"]] = r["data"]
    today = today or now()[:10]
    out = {}
    for r in checks:
        c = r["data"]
        prev = last.get(c["id"])
        if prev and prev["result"] in FINAL:
            out[c["id"]] = prev
            continue
        if today < c["earliest"]:
            out[c["id"]] = {"result": "PENDING", "evidence": {"why": f"not before {c['earliest']}"}}
            continue
        try:
            res, ev = EVAL[c["id"]](c, root, today)
        except Exception as e:                            # noqa: BLE001 - a broken evaluator is reported, never a pass
            res, ev = "PENDING", {"error": f"{type(e).__name__}: {str(e)[:160]}"}
        cur = {"result": res, "evidence": ev, "judged_on": today}
        if not prev or prev["result"] != res or json.dumps(prev.get("evidence"), sort_keys=True, default=str) != json.dumps(ev, sort_keys=True, default=str):
            L.append("evaluation", f"EVAL-{c['id']}-{today}-{len(recs) + len(out) + 1}", cur, "bot/reality/forward_checks.py", ref=c["id"])
        out[c["id"]] = cur
    return out


def status(path: Path | None = None) -> list[dict]:
    L = Log(path or FILE)
    recs = L.load()
    last, amends, finds = {}, {}, {}
    for r in recs:
        if r["kind"] == "evaluation":
            last[r["ref"]] = r["data"]
        if r["kind"] == "amendment":
            amends.setdefault(r["ref"], []).append(r["data"]["note"])
        if r["kind"] == "finding":
            finds.setdefault(r["ref"], []).append({"at": r["data"]["at"], "note": r["data"]["note"]})
    return [{"id": r["id"], "capability": r["data"]["capability"], "statement": r["data"]["statement"], "registered_at": r["data"]["registered_at"],
             "deadline": r["data"]["deadline"], "result": (last.get(r["id"]) or {}).get("result", "PENDING"),
             "judged_on": (last.get(r["id"]) or {}).get("judged_on"), "amendments": amends.get(r["id"], []),
             "findings": finds.get(r["id"], [])} for r in recs if r["kind"] == "check"]
