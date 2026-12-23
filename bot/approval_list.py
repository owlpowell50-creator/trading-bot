"""approval_list.py - the owner's approval list for strategy updates (owner request 14 Dec 2026).

"No strategy change reaches paper trading without passing the evidence pipeline", and "I approve every strategy update
before it goes live on paper, through an approval list in the vault (approve or reject, with the evidence linked)".

One hash-chained log, state/risklock/approvals.jsonl; the vault note "Risk Lock/Approval List.md" shows it.

  proposal   any agent files one: python -m bot.risk_guard propose day-trader name@vN --evidence ID [ID ...]
             Each evidence id is checked at filing time and must PASS the evidence pipeline for that exact strategy
             and version: a research-loop experiment (state/loop/experiments.jsonl, verdict "pass"), an evidence-registry
             protocol that names the strategy (state/evidence/registry.jsonl, verdict "pass"), or a version-gate record
             (tools/gate, stage passed). When the overfitting audit exists (tools/loop/overfit.py) its verdict must be
             "no sign of overfitting" too. With no passing evidence the proposal is recorded as REFUSED and can never be
             approved.
  decision   approve or reject, written ONLY by the owner's own workflow run (Actions -> Owner decision, bot/owner.py).

bot/strategy_config.activate (and rollback) refuses any promotion to paper orders unless every strategy in it is
approved here for that bot; the pre-order guard refuses an order from a strategy that is not. Moving to cash or
no-trade never needs approval. Other items (for example go-live thresholds) may be filed with propose_item(): they need
no evidence pipeline, and the owner decides them the same way.

GRANDFATHERED: core@v1 on the long-term account was put on paper by the owner on 9 Dec 2026 (GRANT-0002,
ACT-long-term-2), before this list existed, although it did not pass the evidence bar. It is recorded as grandfathered
for the long-term account so the bot keeps running as he decided; any change to it goes through this list.

OWNER_EXCEPTIONS: a strategy the owner lets trade ON PAPER although it has not passed the evidence pipeline. An entry
exists only because the owner approved, in his own words, the pull request that added it (`approved`). It waives the
evidence requirement for that one strategy on that one bot and nothing else: the sealed limits, the pause, the kill
switches, the risk officer and the paper-only hosts apply to it like to any other. It never counts as an approved
strategy (the go-live clock stays off). An entry whose `approved` is empty is only a proposal: it is not in force and
approves nothing until his own words are in it. A later rejection on the list beats it. Delete the entry and the pre-order
guard refuses the strategy's orders again. No session adds, widens or restores an entry without the owner's own words
on that pull request.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from .data import ROOT

FILE = ROOT / "state" / "risklock" / "approvals.jsonl"
BOTS = ("day-trader", "long-term")
GRANDFATHERED = [
    {"bot": "long-term", "strategy": "core@v1", "owner_grant": "GRANT-0002", "activation": "ACT-long-term-2",
     "why": "put on paper by the owner on 9 Dec 2026 ('paper-trade the top-3 momentum rotation on the long-term account'), "
            "before the approval list existed; it did NOT pass the evidence bar (FB40 family deflated Sharpe 0.855 vs 0.95). "
            "Kept as he decided; any change goes through the list."},
]
OWNER_EXCEPTIONS = [
    {"id": "OX-0001", "bot": "day-trader", "strategy": "orb-pair@v1", "at": "2026-12-22",
     "owner_words": "Yes, day trader too",
     "where": "Claude main chat, 2026-12-21 23:46 UTC, asked whether to turn the day trader's paper orders back on, after being "
              "told no strategy had passed the tests",
     "approved": "'ight so do it', Claude paper bot task, 2026-12-22 00:33 UTC, in reply to the summary of pull request 116 (the "
                 "rule it overrides, the largest trades, the planned loss); Claude merged it on those words",
     "overrides": "his 14 Dec 2026 rule that a strategy must pass the evidence pipeline before it trades on paper, and his "
                  "4 Dec 2026 no-trade paper policy for the day trader",
     "why": "he wants the day trader placing paper orders in market hours. The SPY/QQQ rule has NOT passed: Financial Brain "
            "40.0 found its deflated Sharpe below the bar, and it failed 3 of 11 risk checks. Practice money only.",
     "off": "python -m bot.strategy_config set day-trader no-trade --shadow orb-pair@v1 skill-pack@v1 --why ... --approval ... "
            "(needs no approval step), or delete this entry"},
    {"id": "OX-0002", "bot": "day-trader", "strategy": "learning-lab@v1", "at": "2026-12-23",
     "owner_words": "the whole point is to have them tradin gi dont care if they lose money or take risks the biggest thing is having them learn",
     "where": "Claude main chat, 2026-12-22 21:52 UTC, in reply to a report that the day trader and the theme baskets had not traded",
     "approved": "'Switch them on', Claude task on the paper bots learning, 2026-12-23 22:59 UTC, in reply to 'Should I drop your Dec 14 tests-first rule for small paper learning trades, and switch them on Wednesday?', after a report of what they would do each day, the practice run's loss and that no idea beat the coin flip",
     "overrides": "his 14 Dec 2026 rule that a strategy must pass the evidence pipeline before it trades on paper, for the learning lab's "
                  "small trades only (bot/lab: $50 of planned risk each, at most 12 a day)",
     "why": "he wants the bots trading so that they learn. None of the ideas has passed a test. Practice money only.",
     "off": "python -m bot.strategy_config set day-trader paper --active orb-pair@v1 --shadow skill-pack@v1 --why ... --approval ..., "
            "or empty `approved` in this entry"},
    {"id": "OX-0003", "bot": "themes", "strategy": "learning-swing@v1", "at": "2026-12-23",
     "owner_words": "the whole point is to have them tradin gi dont care if they lose money or take risks the biggest thing is having them learn",
     "where": "Claude main chat, 2026-12-22 21:52 UTC, in reply to a report that the day trader and the theme baskets had not traded",
     "approved": "'Switch them on', Claude task on the paper bots learning, 2026-12-23 22:59 UTC, in reply to 'Should I drop your Dec 14 tests-first rule for small paper learning trades, and switch them on Wednesday?', after a report of what they would do each day, the practice run's loss and that no idea beat the coin flip",
     "overrides": "the same rule, and the theme account's once-a-month trading, for up to nine buys of about $1,000 held three sessions "
                  "(bot/lab/swing.py)",
     "why": "as OX-0002. The account is fully invested, so these buys use up to about 9% of paper margin.",
     "off": "empty `approved` in this entry: no new buys, and the open ones are still sold when their time is up"},
]
GATE_PASSED = ("gate_passed", "shadow", "ready_for_approval", "promoted")


def _log(path: Optional[Path] = None):
    from .learn.core import Log
    return Log(path or FILE)


def seed(path: Optional[Path] = None) -> int:
    """Write the grandfathered records once, as the list's first records. Returns how many were added."""
    L = _log(path)
    if L.load():
        return 0
    for i, g in enumerate(GRANDFATHERED, 1):
        L.append("grandfather", f"GF-{i:04d}", g, "bot/approval_list.py")
    return len(GRANDFATHERED)


# ------------------------------------------------------------------ evidence

def _loop_evidence(ev_id: str, strategy: str, root: Path) -> dict:
    p = root / "state" / "loop" / "experiments.jsonl"
    hit = None
    try:
        for line in p.read_text().splitlines():
            if line.strip():
                b = json.loads(line).get("body") or {}
                if b.get("experiment_id") == ev_id:
                    hit = b
    except OSError:
        return {"passed": False, "verdict": None, "why": "research-loop log missing"}
    if not hit:
        return {"passed": False, "verdict": None, "why": "no such research-loop experiment"}
    key = f"{str(hit.get('family', '')).split(':', 1)[-1]}@v{hit.get('version')}"
    if key != strategy:
        return {"passed": False, "verdict": hit.get("verdict"), "why": f"the experiment tested {key}, not {strategy}"}
    if hit.get("verdict") != "pass":
        return {"passed": False, "verdict": hit.get("verdict"), "why": f"evidence pipeline verdict {hit.get('verdict')!r}"}
    try:
        from tools.loop import overfit                     # the overfitting audit (its own thread); soft import
        ov = overfit.verdict_for(hit.get("family"), hit.get("version"))
        if not ov.get("passed"):
            return {"passed": False, "verdict": "pass", "why": f"overfitting audit: {ov.get('verdict')}"}
    except ImportError:
        pass
    return {"passed": True, "verdict": "pass", "why": "research-loop experiment passed the evidence pipeline"}


def _registry_evidence(ev_id: str, strategy: str, root: Path) -> dict:
    try:
        from tools.evidence import registry as ER
        reg = root / "state" / "evidence" / "registry.jsonl"
        prot = [x for x in ER.protocols(reg) if x["protocol_id"] == ev_id]
        res = [x for x in ER.results(reg) if x["protocol_id"] == ev_id]
    except Exception as e:  # noqa: BLE001
        return {"passed": False, "verdict": None, "why": f"evidence registry unreadable: {type(e).__name__}"}
    if not prot:
        return {"passed": False, "verdict": None, "why": "no such evidence protocol"}
    if (prot[0].get("spec") or {}).get("strategy") != strategy:
        return {"passed": False, "verdict": res[0]["verdict"] if res else None,
                "why": f"the protocol does not name {strategy} as its strategy"}
    if not res or res[-1].get("verdict") != "pass":
        return {"passed": False, "verdict": res[-1].get("verdict") if res else None, "why": "no passing result"}
    return {"passed": True, "verdict": "pass", "why": "evidence-registry protocol passed"}


def _gate_evidence(ev_id: str, strategy: str) -> dict:
    try:
        try:                                               # the version gate (its own thread); soft import
            from tools.gate import gate as G
        except ImportError:
            import tools.gate as G
        s = G.status(strategy)
    except Exception as e:  # noqa: BLE001
        return {"passed": False, "verdict": None, "why": f"version gate unavailable ({type(e).__name__})"}
    ok = bool(s.get("passed")) and s.get("stage") in GATE_PASSED and s.get("key") in (None, strategy)
    return {"passed": ok, "verdict": s.get("stage"), "why": "version gate passed" if ok else f"version gate stage {s.get('stage')}"}


def evidence_check(ev_id: str, strategy: str, root: Optional[Path] = None) -> dict:
    root = root or ROOT
    ev_id = str(ev_id).strip()
    if ev_id.startswith("loop:"):
        r, src = _loop_evidence(ev_id, strategy, root), "research loop"
    elif ev_id.startswith("GV-"):
        r, src = _gate_evidence(ev_id, strategy), "version gate"
    else:
        r, src = _registry_evidence(ev_id, strategy, root), "evidence registry"
    return {"id": ev_id, "source": src, **r}


# ------------------------------------------------------------------ filing and deciding

def _next_id(L) -> str:
    return f"SA-{1 + sum(1 for r in L.load() if r['kind'] == 'proposal'):04d}"


def propose(bot: str, strategy: str, evidence: List[str], summary: str, by: str, path: Optional[Path] = None,
            root: Optional[Path] = None) -> dict:
    """File a strategy update. Recorded either way; status "pending" only when at least one evidence item passes."""
    if bot not in BOTS:
        raise ValueError(f"unknown bot {bot}")
    if "@v" not in strategy:
        raise ValueError("strategy must be name@vN")
    seed(path)
    checks = [evidence_check(e, strategy, root) for e in (evidence or [])]
    passed = [c for c in checks if c["passed"]]
    status = "pending" if passed else "refused"
    why = (f"{len(passed)} of {len(checks)} evidence item(s) passed" if passed else
           "refused: no evidence item passed the evidence pipeline for this strategy and version"
           + (f" ({'; '.join(c['id'] + ': ' + c['why'] for c in checks)})" if checks else " (none given)"))
    L = _log(path)
    rec, _ = L.append("proposal", _next_id(L), {"kind": "strategy", "bot": bot, "strategy": strategy, "evidence": checks,
                                                "summary": summary, "by": by, "status": status, "why": why},
                      "bot/approval_list.py")
    return {"id": rec["id"], "status": status, "why": why}


def propose_item(kind: str, title: str, detail: str, evidence: List[str], by: str, path: Optional[Path] = None) -> dict:
    """File an item that is not a strategy (for example a go-live threshold). No evidence pipeline; the owner decides."""
    if kind == "strategy":
        raise ValueError("strategies go through propose(), which checks the evidence")
    seed(path)
    L = _log(path)
    rec, _ = L.append("proposal", _next_id(L), {"kind": kind, "title": title, "detail": detail,
                                                "evidence": [{"id": str(e), "source": "link"} for e in evidence or []],
                                                "by": by, "status": "pending", "why": "awaiting the owner"},
                      "bot/approval_list.py")
    return {"id": rec["id"], "status": "pending"}


def decide(pid: str, decision: str, reason: str, path: Optional[Path] = None, env=None) -> dict:
    """The owner's approve / reject, from his Owner decision run only."""
    from . import owner
    run = owner.context(env)
    if decision not in ("approve", "reject"):
        raise ValueError("decision must be approve or reject")
    L = _log(path)
    p = L.get(pid)
    if not p or p["kind"] != "proposal":
        raise KeyError(f"no proposal {pid}")
    if p["data"]["status"] == "refused" and decision == "approve":
        raise PermissionError(f"{pid} was refused because its evidence did not pass; it cannot be approved. File a new "
                              "proposal with passing evidence.")
    if any(r["kind"] == "decision" and r["data"]["proposal"] == pid for r in L.load()):
        raise ValueError(f"{pid} is already decided")
    rec, _ = L.append("decision", f"D-{pid}", {"proposal": pid, "decision": decision, "reason": reason, "run": run},
                      "bot/approval_list.py (Owner decision)")
    return rec


def _valid_decision(r: dict) -> bool:
    run = r["data"].get("run") or {}
    return str(run.get("run_id", "")).isdigit() and run.get("workflow") == "Owner decision"


def items(path: Optional[Path] = None) -> List[dict]:
    """Every proposal with its current status (pending / approved / rejected / refused), the grandfathered entries and,
    first, the owner's exceptions (so any later decision on the list beats them)."""
    L = _log(path)
    try:
        recs = L.load()
    except Exception:  # noqa: BLE001
        return []
    out, by_id = [{"kind": "strategy", "status": "owner-exception", **x} for x in OWNER_EXCEPTIONS if x.get("approved")], {}
    for r in recs:
        if r["kind"] == "grandfather":
            out.append({"id": r["id"], "kind": "strategy", "status": "grandfathered", "at": r["recorded_at"], **r["data"]})
        elif r["kind"] == "proposal":
            it = {"id": r["id"], "at": r["recorded_at"], **r["data"]}
            by_id[r["id"]] = it
            out.append(it)
        elif r["kind"] == "decision" and r["data"]["proposal"] in by_id and _valid_decision(r):
            it = by_id[r["data"]["proposal"]]
            if it["status"] == "pending":
                it.update(status="approved" if r["data"]["decision"] == "approve" else "rejected", decided_at=r["recorded_at"],
                          decision_reason=r["data"].get("reason"), run_id=r["data"]["run"]["run_id"])
    return out


def decision(pid: str, path: Optional[Path] = None) -> Optional[dict]:
    return next((i for i in items(path) if i["id"] == pid), None)


def approved(bot: str, strategy: str, path: Optional[Path] = None, root: Optional[Path] = None) -> Optional[dict]:
    """The approval (or grandfathered entry, or owner's exception) that lets `strategy` place paper orders on `bot`, else None.
    A damaged log approves nothing."""
    if verify(path, root):
        return None
    for i in reversed(items(path)):
        if i.get("kind") == "strategy" and i.get("bot") == bot and i.get("strategy") == strategy:
            if i["status"] in ("approved", "grandfathered", "owner-exception"):
                return i
            if i["status"] == "rejected":
                return None
    return None


def verify(path: Optional[Path] = None, root: Optional[Path] = None) -> List[str]:
    """[] when the chain is intact, the grandfathered entries are exactly the ones in the code, every decision was made
    by the owner's workflow run, no refused proposal is approved, and the evidence of every live strategy proposal still
    passes when checked again now (a hand-written "passed": true is caught)."""
    L = _log(path)
    try:
        recs = L.load()
        ok, probs = L.verify()
    except Exception as e:  # noqa: BLE001
        return [f"approval list unreadable: {type(e).__name__}: {e}"]
    probs = list(probs)
    gf = [r["data"] for r in recs if r["kind"] == "grandfather"]
    if gf and gf != GRANDFATHERED:
        probs.append("the grandfathered entries differ from bot/approval_list.GRANDFATHERED")
    if any(r["kind"] == "grandfather" for r in recs[len(gf):]):
        probs.append("a grandfathered entry was added after the list started")
    props = {r["id"]: r for r in recs if r["kind"] == "proposal"}
    for r in recs:
        if r["kind"] == "decision":
            if not _valid_decision(r):
                probs.append(f"{r['id']}: a decision not made by the owner's Owner decision run")
            p = props.get(r["data"].get("proposal"))
            if p and p["data"]["status"] == "refused" and r["data"].get("decision") == "approve":
                probs.append(f"{r['id']}: approves a proposal whose evidence failed")
        elif r["kind"] == "proposal" and r["data"].get("kind") == "strategy":
            d = r["data"]
            if d["status"] == "pending" and not any(evidence_check(c["id"], d["strategy"], root)["passed"]
                                                     for c in d.get("evidence") or []):
                probs.append(f"{r['id']}: its evidence does not pass the evidence pipeline when checked again")
    return probs


def is_approved(bot: str, strategy: str, path: Optional[Path] = None) -> Optional[dict]:
    """For other modules (the go-live check): the approval record (id, status, decided_at; grandfathered entries
    and owner's exceptions have no decided_at) that lets `strategy` place paper orders on `bot`, or None."""
    return approved(bot, strategy, path)


def status(pid: str, path: Optional[Path] = None) -> dict:
    """For other modules (the version gate): {"id", "status": pending / approved / rejected / refused / unknown, "why"}."""
    it = decision(pid, path)
    if not it:
        return {"id": pid, "status": "unknown", "why": "no such item on the approval list"}
    why = it.get("decision_reason") if it["status"] in ("approved", "rejected") else it.get("why")
    return {"id": pid, "status": it["status"], "why": why, "decided_at": it.get("decided_at")}
