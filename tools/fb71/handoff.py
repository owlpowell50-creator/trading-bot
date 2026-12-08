"""
Cross-bot work (Phases 15 and 16): what FB71 takes from BOT 1 and what it hands to BOT 3.

BOT 1 -> FB71 (consumed through the contracts BOT 1 actually publishes in the repo; nothing re-derived):
  FD-691   state/fb691/handoff.json + registry.json: former-shell identities; shell years are dropped (evidence.panel)
  FB57     state/reality/consensus_*.json: analyst consensus with its source, time stamp and point-in-time flag
Every package is validated on intake: a contract id and version, a build time no older than MAX_AGE_DAYS, provenance
(accessions, item ids) and its own verification. Stale or unsupported rows are rejected with the reason, never repaired.
BOT 1 publishes no "anomaly package" contract yet; ANOMALY_SCHEMA is the format FB71 proposes, and validate_anomaly()
is the intake that will read it from state/fb691/anomalies/ when it exists (zero received so far).

FB71 -> BOT 3 (a test specification, never an approval): each READY FOR FORMAL TESTING hypothesis becomes
state/fb71/handoffs/<id>.json with the fields BOT 3 needs, including the controls the red team deferred to a formal test.
BOT 3 owns validation; FB71 marks nothing VALIDATED without BOT 3's record.

    python -m tools.fb71 handoffs
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from . import evidence as E
from . import policy
from .registry import Registry

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "state" / "fb71"
MAX_AGE_DAYS = 30

ANOMALY_SCHEMA = {
    "id": "BOT 1's identifier (e.g. AN-0001)", "contract": "contract id and version (e.g. FD-ANOM-1)", "as_of": "UTC time the package was built",
    "cik": "SEC CIK", "anomaly": "what is unusual, in one sentence", "kind": "data defect | accounting change | identity change | market anomaly",
    "records": "list of {concept, period_end, value, accession, filed}: the source records, each with its accession",
    "verification": "{method, passed: bool, by}: an independent re-derivation (FB69.1 style)",
    "trust_label": "BOT 1's trust label for the records", "usable_from": "the first time the anomaly was public (filing or 8-K time)",
}
REQUIRED_ANOMALY = ["id", "contract", "as_of", "cik", "anomaly", "kind", "records", "verification", "usable_from"]


def _age_days(ts: str, now: datetime) -> float:
    t = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    return (now - t).total_seconds() / 86400


# ------------------------------------------------------------------------------------------------ BOT 1 intake
def intake_fd691(now: datetime) -> dict:
    p = ROOT / "state" / "fb691" / "handoff.json"
    policy.guard("read", str(p))
    if not p.exists():
        return {"contract": "FD-691", "status": "NOT FOUND", "accepted": 0, "rejected": []}
    h = json.loads(p.read_text())
    c, ev = h.get("contract", {}), h.get("evidence", {})
    reasons = []
    if c.get("id") != "FD-691" or not c.get("version"):
        reasons.append("no contract id or version")
    age = _age_days(h["generated"], now)
    if age > MAX_AGE_DAYS:
        reasons.append(f"stale: built {age:.0f} days ago")
    v = ev.get("verification", {})
    if not v or v.get("cases_pass") != v.get("cases") or v.get("checks_pass") != v.get("checks"):
        reasons.append("its independent verification did not pass in full")
    reg = E.fd691()
    applied = {cik: len(c2["fd691_dropped"]) for cik, c2 in ((int(k), x) for k, x in E.panel()["companies"].items()) if c2["fd691_dropped"]}
    return {"contract": "FD-691", "version": c.get("version"), "built": h["generated"], "age_days": round(age, 1), "status": "REJECTED" if reasons else "ACCEPTED",
            "reasons": reasons, "verification": v, "companies_in_registry": len(reg), "panel_companies_affected": len(applied),
            "fiscal_years_dropped": sum(applied.values()), "how_used": "shell years dropped from the panel before any test (evidence.panel); FB68 notes exclude shell reports"}


def intake_consensus(now: datetime) -> dict:
    rows, rej, acc = [], [], []
    for p in sorted((ROOT / "state" / "reality").glob("consensus_*.json")):
        if p.name == "consensus_summary.json":
            continue
        policy.guard("read", str(p))
        d = json.loads(p.read_text())
        age = _age_days(d["built"], now)
        for r in d["rows"]:
            base = {"symbol": d["symbol"], "release": r["release"], "accession": r["accession"]}
            if age > MAX_AGE_DAYS:
                rej.append({**base, "why": f"stale package: built {age:.0f} days ago"})
            elif not r.get("consensus"):
                rej.append({**base, "why": "unsupported: BOT 1 found no estimate that passed its cross-checks (none is guessed)"})
            elif not (r["consensus"].get("item_id") and r["accession"]):
                rej.append({**base, "why": "no provenance (item id or accession)"})
            else:
                a, cn = r["assessment"], r["consensus"]
                pit = bool(cn.get("point_in_time", {}).get("usable_before_the_release"))
                acc.append({**base, "point_in_time": pit, "use": "decision-time expectations" if pit else "surprise measurement only (estimate seen after the release)",
                            "metric": a.get("metric"), "surprise_pct": a.get("eps_surprise_pct") if a.get("metric") == "EPS" else a.get("revenue_surprise_pct"),
                            "direction": a.get("eps_direction") or a.get("revenue_direction"), "abnormal_return_vs_spy": a.get("abnormal_return"),
                            "reaction_matches_surprise": a.get("reaction_matches_surprise"), "item_id": cn.get("item_id"), "provider": cn.get("provider")})
    beats = [a for a in acc if a["direction"] == "beat"]
    return {"contract": "FB57 consensus (bot/reality/consensus.py)", "status": "ACCEPTED" if acc else "NOTHING USABLE", "accepted": acc, "rejected": rej,
            "summary": {"releases": len(acc) + len(rej), "accepted": len(acc), "point_in_time": sum(a["point_in_time"] for a in acc),
                        "beats": len(beats), "beats_followed_by_loss_vs_spy": sum(1 for a in beats if (a["abnormal_return_vs_spy"] or 0) < 0),
                        "symbols": sorted({a["symbol"] for a in acc} | {r["symbol"] for r in rej})}}


def validate_anomaly(pkg: dict, now: datetime) -> list:
    """Reasons to reject a BOT 1 anomaly package ([] = accept)."""
    why = [f"missing field '{k}'" for k in REQUIRED_ANOMALY if k not in pkg]
    if why:
        return why
    if _age_days(pkg["as_of"], now) > MAX_AGE_DAYS:
        why.append("stale")
    if not pkg["records"] or any(not r.get("accession") for r in pkg["records"]):
        why.append("a record has no accession: unsupported")
    if not (pkg["verification"] or {}).get("passed"):
        why.append("not independently verified")
    return why


def intake_anomalies(now: datetime) -> dict:
    found = sorted((ROOT / "state" / "fb691" / "anomalies").glob("*.json")) if (ROOT / "state" / "fb691" / "anomalies").exists() else []
    acc, rej = [], []
    for p in found:
        pkg = json.loads(p.read_text())
        r = validate_anomaly(pkg, now)
        (rej if r else acc).append({"file": str(p.relative_to(ROOT)), "id": pkg.get("id"), "why": r})
    return {"contract": "proposed FD-ANOM-1 (not yet published by BOT 1)", "received": len(found), "accepted": acc, "rejected": rej, "schema": ANOMALY_SCHEMA}


def intake_fd70(now: datetime) -> dict:
    """BOT 1's FB70 discovery ideas (contract FD-70): the contract itself; each idea is reviewed by tools/fb71/bot1ideas.py."""
    p = ROOT / "state" / "fb70" / "handoff.json"
    policy.guard("read", str(p))
    if not p.exists():
        return {"contract": "FD-70", "status": "NOT FOUND"}
    h = json.loads(p.read_text())
    c = h.get("contract", {})
    reasons = []
    if c.get("id") != "FD-70" or not c.get("version"):
        reasons.append("no contract id or version")
    age = _age_days(h["generated"], now)
    if age > MAX_AGE_DAYS:
        reasons.append(f"stale: built {age:.0f} days ago")
    if h.get("contract_violations"):
        reasons.append(f"BOT 1 reports contract violations: {h['contract_violations']}")
    return {"contract": "FD-70", "version": c.get("version"), "built": h["generated"], "age_days": round(age, 1), "status": "REJECTED" if reasons else "ACCEPTED",
            "reasons": reasons, "ideas_to_bot2": len(h.get("to_bot2", [])), "ready_for_bot3": len(h.get("ready_for_bot3", [])),
            "how_used": "each TO BOT 2 idea is reviewed (intake, independent re-check, artifacts, FB71's measured evidence) and gets KEEP / NEEDS DATA / REJECT"}


def bot1_intake(now: datetime = None) -> dict:
    now = now or datetime.now(timezone.utc)
    return {"checked_at": now.isoformat(timespec="seconds"), "max_age_days": MAX_AGE_DAYS,
            "fd691": intake_fd691(now), "consensus": intake_consensus(now), "fd70": intake_fd70(now), "anomalies": intake_anomalies(now)}


# ------------------------------------------------------------------------------------------------ requests to BOT 1 / owner
def sent_log() -> dict:
    p = OUT / "coordination.json"
    return json.loads(p.read_text()) if p.exists() else {"sent": {}, "messages": []}


def data_requests(reg: Registry) -> list:
    sent = sent_log()["sent"]
    out = []
    for a in reg.agenda().values():
        if a.get("kind") == "owner_question" and a.get("status") == "DEFERRED":
            q = a["question"]
            to = "BOT 3" if "BOT 3" in q[:40] else "BOT 1"
            m = sent.get(a["id"])
            out.append({"id": a["id"], "to": to, "request": q, "raised_by": a.get("origin"), "why": a.get("source"),
                        "status": f"SENT ({m})" if m else "NOT SENT YET"})
    return out


# ------------------------------------------------------------------------------------------------ BOT 3 handoffs
CONTROLS = ["a point-in-time universe (BOT 1's FB69.1 universe or BOT 3's), not today's S&P 500 members",
            "signal dated by the 10-K filing date (EDGAR acceptance time), never the fiscal year end",
            "returns after realistic costs (bot/reality/execution.py), sector-relative",
            "a pre-registered evaluation look on data FB71 never used; reserved cohorts stay untouched"]


def bot3_spec(h: dict, reg: Registry) -> dict:
    rt = [e["data"] for e in reg.of_type("REDTEAM") if e["key"] == h["id"]]
    deferred = rt[-1]["deferred"] if rt else []
    objections = [o for o in (rt[-1]["objections"] if rt else []) if o["status"] in ("OPEN", "DEFERRED TO FORMAL TEST")]
    return {"id": h["id"], "status": h["status"], "title": h["title"], "mechanism": h["economic_mechanism"], "target_universe": h["target_universe"],
            "horizon": h["horizon"], "signal": h["signal_definition"], "expected_observations": h["testable_prediction"],
            "risks": h["fails_when"], "confounders": h["confounders"], "falsification": h["falsification_criteria"],
            "sources": h["data_requirements"], "fundamental_evidence": h["supporting_evidence"], "originality": h["originality"],
            "coordination_message": sent_log()["sent"].get(h["id"]),
            "required_controls": CONTROLS + [f"red team (deferred): {q}" for q in deferred],
            "open_objections": objections,
            "owner": "BOT 3 (claude-3) validates; FB71 never approves, promotes or marks it validated",
            "not_claimed": "no return, edge or tradability claim: only that the fundamental premise survived its registered tests"}


def write_all(reg: Registry = None, now: datetime = None) -> dict:
    reg = reg or Registry()
    now = now or datetime.now(timezone.utc)
    hd = OUT / "handoffs"
    hd.mkdir(parents=True, exist_ok=True)
    specs = []
    for h in reg.hypotheses().values():
        if h["status"] == "READY FOR FORMAL TESTING":
            s = bot3_spec(h, reg)
            (hd / f"{h['id']}.json").write_text(json.dumps(s, indent=1, default=str) + "\n")
            specs.append(h["id"])
    hs = reg.hypotheses()
    for p in sorted(hd.glob("*.json")):  # a handoff whose hypothesis left READY stays on file, marked with what happened (never left stale)
        hid = p.stem
        if hid in specs or hid not in hs:
            continue
        d = json.loads(p.read_text())
        h = hs[hid]
        last = h["history"][-1] if h.get("history") else {}
        if d.get("status") != h["status"]:
            d["status"] = h["status"]
            d["withdrawn"] = {"at": last.get("at"), "status": h["status"], "reason": last.get("reason"),
                              "note": "this specification is no longer an open request to BOT 3; it is kept as the record of what was handed over"}
            p.write_text(json.dumps(d, indent=1, default=str) + "\n")
    intake = bot1_intake(now)
    (OUT / "bot1_intake.json").write_text(json.dumps(intake, indent=1, default=str) + "\n")
    from . import bot1ideas as BI
    fd = BI.summary(reg)
    if fd["ideas_reviewed"]:
        (OUT / "fd70_review.json").write_text(json.dumps({"built": now.isoformat(timespec="seconds"), "contract": "FD-70", "reviewer": "BOT 2 (claude-2), tools/fb71/bot1ideas.py",
                                                          "coordination_message": sent_log()["sent"].get("fd70:reply"), **fd}, indent=1, default=str) + "\n")
    reqs = data_requests(reg)
    (OUT / "requests.json").write_text(json.dumps({"built": now.isoformat(timespec="seconds"), "requests": reqs}, indent=1) + "\n")
    return {"bot3_handoffs": specs, "bot1_intake": {k: intake[k].get("status") for k in ("fd691", "consensus", "fd70")}, "fd70_reviewed": fd["ideas_reviewed"], "anomalies_received": intake["anomalies"]["received"],
            "requests": len(reqs)}
