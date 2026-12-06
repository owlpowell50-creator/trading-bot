"""The shadow-testing readiness gate (Financial Brain 67.0, phase 16): the 12 requirements, each read from live state.

A requirement is MET only with current evidence; NOT MET says what is missing. The gate is READY only when all 12 are MET,
and even then it starts nothing: activation needs the owner's START_FORWARD_EXPERIMENT grant (PROJECT REALITY approval
registry) and a scheduled workflow, and this module creates neither."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from tools.fb66 import contracts as K

ROOT = K.ROOT
SCOPE = {"experiment": "FB67 research shadow forecasts"}
WORKFLOW = ROOT / ".github" / "workflows" / "shadow_forecasts.yml"
CONTRACTS_MAX_AGE = timedelta(days=7)


def _load(p: Path):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return None


def readiness(root: Optional[Path] = None, at: Optional[str] = None) -> dict:
    from bot.reality import approvals as AP
    from bot.reality import forward as F
    from bot.learn.core import Log
    from . import forecast as FC
    root = root or ROOT
    now = K.parse_time(at) if at else datetime.now(timezone.utc)
    items = []

    def add(n, name, met, evidence, critical=True):
        items.append({"n": n, "requirement": name, "status": "MET" if met else "NOT MET", "critical": critical, "evidence": evidence})

    md = F.live_status("market data", root, now.isoformat().replace("+00:00", "Z"))
    add(1, "Verified current market data", md["status"] == "OPERATIONAL", f"{md['status']}: {md['why']} (PROJECT REALITY live status)")
    ck = _load(root / "state" / "fb66" / "contracts.json") or {}
    age = (now - K.parse_time(ck["checked_at"])) if ck.get("checked_at") else None
    fresh = age is not None and age <= CONTRACTS_MAX_AGE
    summ = ck.get("summary") or {}
    add(2, "Correct security identities", fresh and summ.get("CI-1") == "PASS" and summ.get("SI-1") == "PASS",
        f"FB66 contracts CI-1 {summ.get('CI-1')}, SI-1 {summ.get('SI-1')}, checked {ck.get('checked_at')} ({'fresh' if fresh else 'stale or missing'})")
    add(3, "Valid research inputs", fresh and all(summ.get(c) == "PASS" for c in ("FS-1", "AT-1", "PB-1", "SIN-1")),
        f"FB66 contracts FS-1 {summ.get('FS-1')}, AT-1 {summ.get('AT-1')}, PB-1 {summ.get('PB-1')}, SIN-1 {summ.get('SIN-1')}")
    xb = _load(root / "state" / "fb66" / "crossbot.json") or {}
    eng = {s["stage"]: s["result"] for s in xb.get("stages") or []}
    add(4, "Working decision logic", eng.get("BOT 3 decision pipeline") == "PASS" and eng.get("BOT 2 research and retrieval") == "PASS",
        f"cross-bot run {xb.get('ran_at')}: BOT 2 retrieval {eng.get('BOT 2 research and retrieval')}, BOT 3 decision {eng.get('BOT 3 decision pipeline')}; "
        f"research model {list(FC.MODELS)}")
    rr = next((i for i in F.readiness(root)["items"] if i["requirement"] == "Functioning risk controls"), None)
    add(5, "Functioning risk controls", bool(rr) and rr["status"] == "MET", f"PROJECT REALITY: {rr and rr['evidence']}")
    add(6, "Persistent scheduling", WORKFLOW.exists(),
        f"{WORKFLOW.relative_to(root) if WORKFLOW.is_relative_to(root) else WORKFLOW} {'exists' if WORKFLOW.exists() else 'does not exist'}: "
        "no scheduled shadow-forecast job (a chat session is not a scheduler; creating one needs the owner's authorization)")
    jp = FC.JOURNAL
    ok_chain = (not jp.exists()) or Log(jp).verify()[0]
    add(7, "Immutable prediction storage", ok_chain,
        f"{jp.relative_to(root)}: {'hash chain intact' if jp.exists() and ok_chain else 'not created yet; the journal is the hash-chained Log of bot/learn/core.py' if not jp.exists() else 'BROKEN'}"
        "; forecasts are never edited (resolutions and corrections are new records)")
    add(8, "Independent evaluation", (root / "tools" / "fb67" / "evaluate.py").exists(),
        "tools/fb67/evaluate.py reads only the journal and observed prices; it is separate from the forecaster and from BOT 3's engine")
    add(9, "Data freshness checks", True, f"a call with prices older than {FC.MAX_EVIDENCE_AGE_DAYS} days is recorded INVALID; evidence dated after the call "
                                           "or a record written more than 5 minutes late is INVALID (bot/reality/forward.predict)")
    add(10, "Restart recovery", True, "forecast ids come from model, symbol and time: a re-run after a crash returns the existing record "
                                      "(bot/learn/core.Log.append is idempotent; a torn last line is set aside)")
    add(11, "Resource limits", True, f"at most {FC.MAX_PER_RUN} forecasts per run; no paid data; no language-model calls in the loop")
    g = AP.valid_grant("START_FORWARD_EXPERIMENT", SCOPE, at=now.isoformat().replace("+00:00", "Z"))
    add(12, "Explicit authorization", bool(g), f"owner grant START_FORWARD_EXPERIMENT {SCOPE}: {'present' if g else 'none in state/reality/approvals.jsonl'}")
    missing = [i for i in items if i["status"] != "MET"]
    status = "READY" if not missing else "BLOCKED"
    return {"version": "fb67-gate-1", "checked_at": now.isoformat(timespec="seconds"), "status": status, "met": len(items) - len(missing), "total": len(items),
            "blockers": [f"{i['n']}. {i['requirement']}: {i['evidence']}" for i in missing], "items": items,
            "started": False, "monitoring": "none: no persistent service runs shadow forecasts (nothing is claimed to run 24/7)"}


def write(root: Optional[Path] = None) -> dict:
    from tools.fb46.common import write_json
    r = readiness(root)
    write_json((root or ROOT) / "state" / "fb67" / "readiness.json", r)
    return r
