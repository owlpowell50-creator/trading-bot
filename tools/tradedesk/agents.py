"""One deterministic step per desk role. Each step reads the files the existing system already writes, works the
tickets assigned to its role, and writes ONLY its own outbox through queue.post (a REPORT of what it saw, plus
ticket events). Same inputs, same output; every claim carries the number it rests on.

Nothing here trades, changes a strategy, a limit, a halt or the off switch. The Trader's "execution" is the bots'
own scheduled runs (bot/live.py, bot/daytrade_live.py); its step proves that what runs is approved and paper.

A Claude session acting in a role uses the CLI (`python -m tools.tradedesk act ...`) under its own actor name; the
steps here run as actor "workflow".
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional

from . import queue as Q
from . import roles as R

ROOT = R.ROOT
STATE = ROOT / "state"
WIP_IDEAS = 3                  # the Researcher keeps at most this many ideas open with the Quant
DSR_BAR = 0.95                 # the evidence gate's deflated-Sharpe bar (tools/loop/pipeline.py), at both trial counts


def _json(p: Path, default=None):
    try:
        return json.loads(p.read_text())
    except Exception:  # noqa: BLE001
        return default


def _jsonl(p: Path) -> List[dict]:
    if not p.exists():
        return []
    out = []
    for x in p.read_text().splitlines():
        if x.strip():
            try:
                out.append(json.loads(x))
            except Exception:  # noqa: BLE001
                pass
    return out


def _experiments() -> List[dict]:
    try:
        from tools.loop import memory as M
        return M.records(kind="experiment")
    except Exception:  # noqa: BLE001
        return []


def _passed(e: dict) -> bool:
    return e.get("verdict") == "pass" or e.get("status") == "alive"


def _metrics(e: dict) -> dict:
    r = e.get("results") or {}
    d = r.get("deflated_sharpe") or {}
    s = r.get("strategy") or {}
    return {"experiment_id": e.get("experiment_id"), "protocol_id": e.get("protocol_id"), "verdict": e.get("verdict"),
            "sharpe": s.get("sharpe"), "cagr": s.get("cagr"), "worst_fall": s.get("worst_fall"),
            "dsr_family": (d.get("family") or {}).get("value"), "dsr_global": (d.get("global") or {}).get("value"),
            "trials_family": (d.get("family") or {}).get("trials"), "trials_global": (d.get("global") or {}).get("trials"),
            "worst_year": r.get("worst_year"), "recorded_at": e.get("recorded_at")}


def _post(base, role, kind, **kw):
    kw.setdefault("actor", "workflow")
    return Q.post(role, kind, base=base, **kw)


# ------------------------------------------------------------------ 1. Researcher

def researcher(base: Path = R.OUTBOX) -> dict:
    st = Q.state(base)
    done: List[str] = []
    # a proposed rule change from the Analyst becomes a written-up idea for the Quant
    for t in Q.assigned(st, "researcher"):
        if t["type"] == "RULE_CHANGE":
            _post(base, "researcher", "DONE", ticket=t["id"], subject="written up as a new idea for the Quant",
                  body={"verdict": "info"})
            ev = _post(base, "researcher", "OPEN", type="IDEA", ref=t["id"],
                       subject=f"Rule change proposed by the Analyst: {t['subject']}"[:200],
                       body={"source": "analyst", "proposal": t["body"], "catalogue_id": None,
                             "needs": "exact rules in plain English, confirmed by the owner (tools.loop english/confirm)"})
            done.append(ev["ticket"])
    st = Q.state(base)
    try:
        from tools.loop import hunt
        table = hunt.table()
    except Exception as x:  # noqa: BLE001
        table = []
        err = f"{type(x).__name__}: {x}"
    else:
        err = None
    tested = {e.get("library_id") for e in _experiments()}
    ticketed = {(t["body"] or {}).get("catalogue_id") for t in st["tickets"].values() if t["type"] == "IDEA"}
    open_ideas = [t for t in Q.open_tickets(st) if t["type"] == "IDEA"]
    queue = [r for r in sorted(table, key=lambda r: (r.get("rank") or 999))
             if r.get("rank") and r["id"] not in tested and r["id"] not in ticketed
             and r["stage"] in ("shortlisted", "coded, queued")]
    for r in queue[:max(0, WIP_IDEAS - len(open_ideas))]:
        ev = _post(base, "researcher", "OPEN", type="IDEA",
                   subject=f"{r['name']} (grade {r['grade']}, shortlist #{r['rank']})",
                   body={"catalogue_id": r["id"], "module": r.get("module"), "family": r.get("family"),
                         "grade": r["grade"], "why": r.get("grade_why"), "account": r.get("account"),
                         "note": "Research Loop/Strategy Library.md"})
        done.append(ev["ticket"])
    body = {"catalogue": len(table), "shortlist": sum(1 for r in table if r.get("rank")),
            "tested_ideas": len(tested - {None}), "waiting_untested": len(queue), "opened": done, "error": err}
    subj = (f"Catalogue {len(table)} strategies, {body['tested_ideas']} tested; {len(queue)} shortlisted ideas "
            f"untested; opened {len(done)} ticket(s)") if not err else f"Catalogue unreadable: {err}"
    _post(base, "researcher", "REPORT", subject=subj, body=body)
    return body


# ------------------------------------------------------------------ 2. Quant

def quant(base: Path = R.OUTBOX) -> dict:
    st = Q.state(base)
    exps = _experiments()
    by_lib: Dict[str, dict] = {}
    for e in exps:                                   # newest version per catalogue id
        by_lib[e.get("library_id")] = e
    closed, waiting = [], []
    for t in Q.assigned(st, "quant"):
        if t["type"] != "IDEA":
            continue
        cid = (t["body"] or {}).get("catalogue_id")
        e = by_lib.get(cid) if cid else None
        if e and not _passed(e):
            reasons = ((e.get("results") or {}).get("reasons") or [])[:2]
            _post(base, "quant", "DONE", ticket=t["id"], subject=f"{e['verdict']}: {e['experiment_id']}",
                  body={"verdict": "rejected", **_metrics(e), "reasons": [x[:160] for x in reasons]})
            closed.append(t["id"])
        elif e and _passed(e):
            if t["status"] == "open":
                _post(base, "quant", "TAKE", ticket=t["id"],
                      subject=f"passed the evidence gate ({e['experiment_id']}); waiting for Claude 3's sign-off",
                      body=_metrics(e))
            waiting.append(t["id"])
        elif t["status"] == "open":
            why = ("queued for the research loop's next cycle (Actions -> Research loop)" if cid
                   else "needs exact rules: the owner confirms the plain-English restatement first")
            _post(base, "quant", "TAKE", ticket=t["id"], subject=why, body={"catalogue_id": cid})
    last = max(exps, key=lambda e: e.get("recorded_at") or "") if exps else None
    body = {"experiments": len(exps), "survivors": sum(1 for e in exps if _passed(e)),
            "closed": closed, "waiting_signoff": waiting,
            "last": _metrics(last) if last else None}
    subj = (f"{len(exps)} experiments in the loop's memory, {body['survivors']} survivor(s); closed {len(closed)}, "
            f"{len(waiting)} waiting for Claude 3" + (f"; last {last['experiment_id']} {last['verdict']}" if last else ""))
    _post(base, "quant", "REPORT", subject=subj, body=body)
    return body


def signoff(ticket: str, actor: str, base: Path = R.OUTBOX, note: str = "") -> dict:
    """Claude 3, as the Quant, signs off a passed IDEA: closes it and opens the RISK_REVIEW (CLI: signoff)."""
    st = Q.state(base)
    t = st["tickets"].get(ticket)
    if not t or t["type"] != "IDEA":
        raise Q.Refused(f"{ticket} is not an IDEA ticket")
    cid = (t["body"] or {}).get("catalogue_id")
    e = next((x for x in reversed(_experiments()) if x.get("library_id") == cid), None) if cid else None
    if not e or not _passed(e):
        raise Q.Refused("no passing experiment in the loop's memory for this idea: nothing to sign off")
    _post(base, "quant", "DONE", ticket=ticket, actor=actor, subject=f"signed off by {actor}",
          body={"verdict": "pass", **_metrics(e), "note": note})
    return _post(base, "quant", "OPEN", actor=actor, type="RISK_REVIEW", ref=ticket,
                 subject=f"Risk review: {e['experiment_id']}", body=_metrics(e))


# ------------------------------------------------------------------ 3. Risk manager

def _risk_checks() -> dict:
    out = {"locks": None, "halted": None, "fb46_stop": None, "limits": {}}
    try:
        from bot import risk_lock as RL
        out["locks"] = RL.verify()
        out["limits"] = dict(RL.LIMITS)
    except Exception as x:  # noqa: BLE001
        out["locks"] = [f"risk_lock unreadable: {type(x).__name__}: {x}"]
    try:
        from bot import killswitch
        out["halted"] = bool(killswitch.halted())
    except Exception:  # noqa: BLE001
        out["halted"] = None
    k = _json(STATE / "fb46" / "kill.json", {}) or {}
    out["fb46_stop"] = bool(k.get("killed") or k.get("active") or k.get("halted"))
    return out


def risk(base: Path = R.OUTBOX) -> dict:
    st = Q.state(base)
    c = _risk_checks()
    sc = [p for p in R.pieces_status() if p["role"] == "risk"]
    halt_lt = c["limits"].get("MAX_DRAWDOWN_HALT_LONG_TERM", 0.25)
    broken = bool(c["locks"]) or c["halted"] or c["fb46_stop"]
    vetoed, passed = [], []
    for t in Q.open_tickets(st):
        if broken and t["type"] in ("RISK_REVIEW", "AUDIT", "APPROVAL"):
            why = ("locked limits drifted: " + "; ".join(c["locks"])[:300]) if c["locks"] else \
                  "the kill switch or the risk officer's stop is on"
            _post(base, "risk", "VETO", ticket=t["id"], subject="vetoed: risk layer not clean", body={"reason": why})
            vetoed.append(t["id"])
    st = Q.state(base)
    for t in Q.assigned(st, "risk"):
        if t["type"] != "RISK_REVIEW":
            continue
        b = t["body"] or {}
        checks = {
            "locked limits equal their sources and the approved record": not c["locks"],
            "kill switch and risk officer not stopped": not c["halted"] and not c["fb46_stop"],
            f"worst fall within the long-term halt ({halt_lt:.0%})": b.get("worst_fall") is not None and b["worst_fall"] >= -halt_lt,
            f"deflated Sharpe >= {DSR_BAR} at the family and global trial counts":
                (b.get("dsr_family") or 0) >= DSR_BAR and (b.get("dsr_global") or 0) >= DSR_BAR,
        }
        fails = [k for k, v in checks.items() if not v]
        if fails:
            _post(base, "risk", "VETO", ticket=t["id"], subject="vetoed: " + fails[0],
                  body={"reason": "; ".join(fails), "checks": checks})
            vetoed.append(t["id"])
        else:
            _post(base, "risk", "DONE", ticket=t["id"], subject="passed the risk checks",
                  body={"verdict": "pass", "checks": checks,
                        "scorecard": next((p["file"] for p in sc if p["merged"] and "scorecard" in p["what"]), None)})
            _post(base, "risk", "OPEN", type="AUDIT", ref=t["id"], subject=f"Audit: {b.get('experiment_id')}", body=b)
            passed.append(t["id"])
    body = {"locks_ok": not c["locks"], "lock_problems": c["locks"], "halted": c["halted"], "fb46_stop": c["fb46_stop"],
            "limits": {k: c["limits"].get(k) for k in ("MAX_DAILY_LOSS", "MAX_DRAWDOWN", "MAX_TRADE_RISK",
                                                       "MAX_DRAWDOWN_HALT_LONG_TERM", "MODE")},
            "vetoed": vetoed, "passed": passed,
            "pieces": [{"what": p["what"], "merged": p["merged"]} for p in sc]}
    subj = (f"Limits {'locked and equal to the approved record' if not c['locks'] else 'DRIFTED'}; kill switch "
            f"{'ON' if c['halted'] else 'off'}; risk officer stop {'ON' if c['fb46_stop'] else 'off'}; "
            f"vetoed {len(vetoed)}, passed {len(passed)}")
    _post(base, "risk", "REPORT", subject=subj, body=body)
    return body


# ------------------------------------------------------------------ 4. Trader

def _approved(bot: str, b: dict) -> List[str]:
    probs = []
    if b.get("mode") not in ("paper", "no-trade", "cash"):
        probs.append(f"{bot}: mode {b.get('mode')!r} is not a paper mode")
    if b.get("active"):
        if not b.get("approval"):
            probs.append(f"{bot}: active {b['active']} without a recorded owner approval")
        if not b.get("activation_record"):
            probs.append(f"{bot}: active {b['active']} without an activation record")
    return probs


def trader(base: Path = R.OUTBOX) -> dict:
    cfg = _json(STATE / "strategy_config.json", {}) or {}
    probs = [] if cfg.get("paper_only") is True else ["strategy_config: paper_only is not true"]
    bots = {}
    for name, b in (cfg.get("bots") or {}).items():
        probs += _approved(name, b)
        bots[name] = {"mode": b.get("mode"), "active": b.get("active"), "shadow": b.get("shadow"),
                      "since": b.get("since"), "record": b.get("activation_record")}
    lr = _json(STATE / "last_run.json", {}) or {}
    dt = _json(STATE / "daytrade_live.json", {}) or {}
    dt_trades = dt.get("trades") or []
    last_dt = dt_trades[-1] if dt_trades and isinstance(dt_trades[-1], dict) else None
    runs = {"long-term": {"date": lr.get("date"), "mode": lr.get("mode"), "orders": len(lr.get("orders") or []),
                          "fills": len(lr.get("fills") or []), "problems": lr.get("problems") or []},
            "day-trader": {"trades_recorded": len(dt_trades),
                           "last_trade": (last_dt or {}).get("date") or (last_dt or {}).get("day")}}
    # a new run with fills (or a new day-trader trade) goes to the Analyst once
    prev = (Q.state(base)["reports"].get("trader") or {}).get("body") or {}
    seen = prev.get("seen") or {}
    key = {"long-term": f"{lr.get('date')}:{runs['long-term']['fills']}", "day-trader": str(len(dt_trades))}
    opened = []
    if runs["long-term"]["fills"] and key["long-term"] != seen.get("long-term"):
        opened.append(_post(base, "trader", "OPEN", type="TRADE_REVIEW",
                            subject=f"Long-term paper run {lr.get('date')}: {runs['long-term']['fills']} fill(s)",
                            body={"bot": "long-term", "date": lr.get("date"), "fills": runs["long-term"]["fills"]})["ticket"])
    if dt_trades and seen.get("day-trader") is not None and key["day-trader"] != seen.get("day-trader"):
        opened.append(_post(base, "trader", "OPEN", type="TRADE_REVIEW",
                            subject=f"Day trader: {len(dt_trades) - int(seen['day-trader'])} new paper trade(s)",
                            body={"bot": "day-trader", "since_count": int(seen["day-trader"]), "now": len(dt_trades)})["ticket"])
    body = {"approved_only": not probs, "problems": probs, "bots": bots, "runs": runs, "seen": key, "opened": opened}
    act = "; ".join(f"{k} {v['mode']}" + (f" ({', '.join(v['active'])})" if v.get("active") else "") for k, v in bots.items())
    subj = (("Only approved paper strategies run: " if not probs else "NOT CLEAN: " + probs[0] + "; ") + act +
            f"; last long-term run {lr.get('date')} with {runs['long-term']['fills']} fill(s)")
    _post(base, "trader", "REPORT", subject=subj, body=body)
    return body


# ------------------------------------------------------------------ 5. Analyst

def analyst(base: Path = R.OUTBOX) -> dict:
    st = Q.state(base)
    mistakes = _jsonl(STATE / "firm" / "mistakes.jsonl")
    failures = _jsonl(STATE / "autopsy" / "failures.jsonl")
    reviewed, proposed = [], []
    for t in Q.assigned(st, "analyst"):
        if t["type"] != "TRADE_REVIEW":
            continue
        since = (t["body"] or {}).get("date") or t["opened_at"][:10]
        mine = [m for m in mistakes if (m.get("date") or "") >= since]
        rule_breaks = [m for m in mine if m.get("kind") == "MISTAKE"]
        _post(base, "analyst", "DONE", ticket=t["id"],
              subject=f"reviewed: {len(rule_breaks)} rule break(s), {len(mine) - len(rule_breaks)} other record(s) since {since}",
              body={"verdict": "info", "rule_breaks": [m.get("lesson") for m in rule_breaks][:5],
                    "source": "state/firm/mistakes.jsonl (firm/review.py)"})
        reviewed.append(t["id"])
        lessons = sorted({m.get("rule_name") or m.get("lesson") for m in rule_breaks if m.get("lesson")})
        if lessons:
            ev = _post(base, "analyst", "OPEN", type="RULE_CHANGE", ref=None,
                       subject=f"Rule broken in paper trading: {lessons[0]}"[:200],
                       body={"lessons": lessons[:5], "from_review": t["id"],
                             "note": "a proposal only: it becomes a new idea and goes through the Quant, Risk and Auditor"})
            proposed.append(ev["ticket"])
    body = {"mistakes_logged": sum(1 for m in mistakes if m.get("kind") == "MISTAKE"),
            "rules_followed_losses": sum(1 for m in mistakes if m.get("kind") == "RULES-FOLLOWED LOSS"),
            "autopsy_failures": len(failures), "reviewed": reviewed, "proposed": proposed}
    subj = (f"{body['mistakes_logged']} rule breaks and {body['rules_followed_losses']} rules-followed losses on record; "
            f"{len(failures)} losing trades in the autopsy log; reviewed {len(reviewed)}, proposed {len(proposed)} rule change(s)")
    _post(base, "analyst", "REPORT", subject=subj, body=body)
    return body


# ------------------------------------------------------------------ 6. Auditor

def _chains() -> Dict[str, object]:
    out: Dict[str, object] = {}
    try:
        from firm import bus
        out["firm bus"] = not bus.verify()
    except Exception as x:  # noqa: BLE001
        out["firm bus"] = f"unreadable: {type(x).__name__}"
    try:
        from tools.loop import memory as M
        out["loop memory"] = bool(M.verify().get("ok"))
    except Exception as x:  # noqa: BLE001
        out["loop memory"] = f"unreadable: {type(x).__name__}"
    return out


def recompute(b: dict) -> dict:
    """The Auditor's own re-read of an experiment: from the loop's memory and the evidence registry, not from the
    ticket. The ticket's numbers must equal the record, the protocol must be registered before its result, and the
    record itself must clear the bar."""
    e = next((x for x in _experiments() if x.get("experiment_id") == b.get("experiment_id")), None)
    if not e:
        return {"ok": False, "checks": {"experiment found in the loop's memory": False}}
    m = _metrics(e)
    checks = {"experiment found in the loop's memory": True,
              "ticket numbers equal the record": all(b.get(k) == m.get(k) for k in ("dsr_family", "dsr_global", "worst_fall", "sharpe")),
              f"deflated Sharpe >= {DSR_BAR} at both trial counts (from the record)":
                  (m["dsr_family"] or 0) >= DSR_BAR and (m["dsr_global"] or 0) >= DSR_BAR}
    try:
        from tools.evidence import registry as ER
        p = [x for x in ER.protocols() if x.get("protocol_id") == e.get("protocol_id")]
        r = [x for x in ER.results() if x.get("protocol_id") == e.get("protocol_id")]
        checks["protocol registered"] = bool(p)
        checks["exactly one result for the protocol"] = len(r) == 1
        pt = (p[0].get("registered_at") or p[0].get("recorded_at") or "") if p else ""
        rt = (r[0].get("recorded_at") or r[0].get("registered_at") or "") if r else ""
        checks["protocol registered before its result"] = bool(pt and rt and pt <= rt)
    except Exception:  # noqa: BLE001
        checks["evidence registry readable"] = False
    return {"ok": all(checks.values()), "checks": checks}


def _safety() -> Optional[bool]:
    try:
        p = subprocess.run([sys.executable, str(ROOT / "tools" / "check_done.py"), "safety"], cwd=ROOT,
                           capture_output=True, text=True, timeout=300)
        return p.returncode == 0
    except Exception:  # noqa: BLE001
        return None


def auditor(base: Path = R.OUTBOX, run_safety: bool = True) -> dict:
    qp = Q.verify(base)
    chains = _chains()
    safety = _safety() if run_safety else None
    st = Q.state(base)
    audited = []
    for t in Q.assigned(st, "auditor"):
        if t["type"] != "AUDIT":
            continue                       # CODE_REVIEW waits for a session or a person: see the playbook
        rc = recompute(t["body"] or {})
        _post(base, "auditor", "DONE", ticket=t["id"],
              subject=("PASS" if rc["ok"] else "FAIL") + " on recompute (deterministic; not a different-model review)",
              body={"verdict": "pass" if rc["ok"] else "fail", "independence": "recompute", **rc})
        audited.append(t["id"])
        if rc["ok"]:
            try:
                ev = _post(base, "auditor", "OPEN", type="APPROVAL", ref=t["id"],
                           subject=f"For Oliver: {(t['body'] or {}).get('experiment_id')} passed the Quant, Risk and Auditor",
                           body={**(t["body"] or {}), "how": "only Oliver approves: PROMOTE_STRATEGY_TO_PAPER in the "
                                 "approvals registry, then python -m bot.strategy_config set citing his words"})
                audited.append(ev["ticket"])
            except Q.Refused as x:
                _post(base, "auditor", "REPORT", subject=f"APPROVAL not opened for {t['id']}: {x}", body={"refused": str(x)})
    body = {"queue_ok": not qp, "queue_problems": qp[:10], "chains": chains, "safety_checks": safety, "audited": audited,
            "independence_note": R.INDEPENDENCE["recompute"]}
    bad = [k for k, v in chains.items() if v is not True]
    subj = (f"Desk queue {'intact' if not qp else f'{len(qp)} PROBLEM(S)'}; chains "
            f"{'intact' if not bad else 'NOT intact: ' + ', '.join(bad)}; safety checks "
            f"{ {True: 'pass', False: 'FAIL', None: 'not run'}[safety] }; audited {len(audited)}")
    _post(base, "auditor", "REPORT", subject=subj, body=body)
    return body


STEPS = {"researcher": researcher, "quant": quant, "risk": risk, "trader": trader, "analyst": analyst, "auditor": auditor}


def run_all(base: Path = R.OUTBOX, run_safety: bool = True) -> Dict[str, dict]:
    """The desk's daily pass, in handoff order: Trader and Analyst first (yesterday's fills), then the research chain,
    Risk before the Auditor, the Auditor last so it sees everything the others wrote."""
    out = {}
    for r in ("trader", "analyst", "researcher", "quant", "risk"):
        out[r] = STEPS[r](base)
    out["auditor"] = auditor(base, run_safety=run_safety)
    return out
