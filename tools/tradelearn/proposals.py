"""Findings become PROPOSED rule changes; every proposal goes through the same stages as any new strategy.

A proposal is written to the hash-chained state/tradelearn/proposals.jsonl with its acceptance criteria BEFORE any
test, and is never edited: every stage result is a new record pointing at it. Stages, in order:

  1. memory    the hypothesis ledger (bot.ledger.check) and the experiment memory (tools.loop.memory.check): a dead
               idea is not tested again
  2. evidence  tools.evidence: the proposed rule against the current rule on FORWARD trades only (paper and shadow
               records of the same strategy whose entry is after the proposal was registered), a protocol registered
               on state/evidence/registry.jsonl, then evaluated once against the project's bar for that bot. The
               trades the finding came from are never used to test it (owner's rule of 9 Dec 2026: replay and learn,
               no new rules; a fix is confirmed on forward shadow data first).
  3. overfit   the overfitting audit, tools.loop.overfit.audit (its own thread is building it)
  4. gate      the strategy version gate, tools.gate.check (its own thread is building it)

A stage that cannot run yet (too few forward trades, a module not on main yet) is PENDING. PENDING is never a pass:
a proposal is only "passed" when every stage says so, and even then it is a CANDIDATE for Claude 3's and the
Auditor's review and the owner's approval (PLAYBOOK sections 3 and 13). Nothing here switches a bot's strategy,
places an order or changes what a bot does.

Only entry-time findings become proposals (a filter on something known when the trade was opened). Rule breaks are
the bot not doing what its rule says: they are bugs for PLAYBOOK section 4, listed in the note, not rule changes.
Slippage problems change a research cost assumption, not a rule; they are listed with their numbers.
"""
from __future__ import annotations

import importlib
import json
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional

from bot.learn import core as LC

from . import SOURCE
from .record import STATE

PROPOSALS = STATE / "proposals.jsonl"
FORWARD = STATE / "forward"
MIN_FORWARD_TRADES = 30          # forward trades of the strategy before the evidence stage runs
MIN_FORWARD_MATCHING = 10        # of which this many must match the filter (otherwise the rule changed nothing)
RERUN_GROWTH = 1.5               # an inconclusive evidence stage is re-run only after the forward sample grew by half
DEFAULT_RISK = 0.005             # a day trade's risk as a share of equity when the record has none (the bots' 0.5%)
STAGES = ("memory", "evidence", "overfit", "gate")
OWNER_RULE = ("Owner's rule (Oliver, 9 Dec 2026) for data from Dec 2025 on: replay and learn, no new rules. The trades "
              "this finding came from are not used to test it; only trades entered after the proposal count.")


def log(path: Path = PROPOSALS) -> LC.Log:
    return LC.Log(path)


def _rule_text(p: dict) -> str:
    return f"{p['strategy']}: skip new entries when {p['rule']['feature']} is {p['rule']['value']}"


def fold(L: Optional[LC.Log] = None) -> Dict[str, dict]:
    L = L or log()
    out: Dict[str, dict] = {}
    for r in L.load():
        d = r["data"]
        if r["kind"] == "proposal":
            out[r["id"]] = dict(d, id=r["id"], registered_at=r["recorded_at"], stages={s: {"state": "PENDING", "why": "not run yet"}
                                                                                        for s in STAGES}, history=[])
        elif r["kind"] == "stage" and r["ref"] in out:
            out[r["ref"]]["stages"][d["stage"]] = {k: v for k, v in d.items() if k != "stage"}
            out[r["ref"]]["history"].append({"at": r["recorded_at"], "stage": d["stage"], "state": d["state"]})
    for p in out.values():
        p["status"] = status_of(p)
    return out


def status_of(p: dict) -> str:
    st = p["stages"]
    if st["memory"]["state"] == "FAIL":
        return "BLOCKED BY MEMORY"
    for s in STAGES:
        if st[s]["state"] == "FAIL":
            return f"REJECTED AT {s.upper()}"
    if all(st[s]["state"] == "PASS" for s in STAGES):
        return "PASSED ALL STAGES: candidate for Claude 3 and Auditor review, then the owner"
    first = next(s for s in STAGES if st[s]["state"] != "PASS")
    return f"OPEN: waiting at {first}"


def is_open(p: dict) -> bool:
    return p["status"].startswith("OPEN")


def propose(candidates: List[dict], week: str, tries: int, L: Optional[LC.Log] = None) -> List[dict]:
    """One proposal per new candidate (the same strategy, feature and value is never proposed twice while open)."""
    L = L or log()
    have = fold(L)
    made = []
    for c in candidates:
        klass, bot = c["test"].split(" | ")[0].split(" ", 1)
        strat = None
        if c["feature"] == "strategy":
            strat = c["value"]
        key = (bot, strat or "any", c["feature"], c["value"])
        if any((p["bot"], p["strategy"], p["rule"]["feature"], p["rule"]["value"]) == key and not p["status"].startswith("REJECTED")
               for p in have.values()):
            continue
        pid = f"TL-P-{len(have) + len(made) + 1:04d}"
        body = {"week": week, "class": klass, "bot": bot, "strategy": strat or "any",
                "rule": {"kind": "skip entries", "feature": c["feature"], "value": c["value"]},
                "finding": {k: c.get(k) for k in ("test", "n", "n_rest", "mean", "mean_rest", "win_rate", "p", "p_holm")},
                "tries": tries,
                "acceptance": {
                    "data": f"forward {bot} records (paper and shadow) entered after this proposal was registered",
                    "min_forward_trades": MIN_FORWARD_TRADES, "min_forward_matching": MIN_FORWARD_MATCHING,
                    "evidence": f"tools.evidence verdict 'pass' at the project's bar for the {bot} (bar.default_criteria)",
                    "overfit": "tools.loop.overfit.audit passed",
                    "gate": "tools.gate.check verdict 'pass'",
                    "then": "a candidate for Claude 3's and the Auditor's review and the owner's approval; no live change"},
                "owner_rule": OWNER_RULE, "status_at_creation": "HYPOTHESIS PROPOSED"}
        body["rule_text"] = _rule_text(body)
        L.append("proposal", pid, body, SOURCE)
        made.append(dict(body, id=pid))
    return made


def _stage(L: LC.Log, p: dict, stage: str, state: str, why: str, **extra) -> bool:
    """Write a stage result only when it changed (a weekly re-run that finds the same thing adds nothing)."""
    cur = p["stages"][stage]
    if cur.get("state") == state and cur.get("why") == why:
        return False
    n = sum(1 for h in p["history"] if h["stage"] == stage) + 1
    L.append("stage", f"{p['id']}~{stage}-{n}", dict(stage=stage, state=state, why=why, **extra), SOURCE, ref=p["id"])
    p["stages"][stage] = dict(state=state, why=why, **extra)
    p["history"].append({"stage": stage, "state": state})
    return True


def _module(name: str):
    try:
        return importlib.import_module(name)
    except Exception:  # noqa: BLE001 - not on main yet
        return None


def stage_memory(p: dict) -> tuple:
    from bot import ledger
    idea = p["rule_text"]
    ok, entry = ledger.check(idea)
    if not ok:
        return "FAIL", f"the hypothesis ledger has it as {entry.get('status')}: {entry.get('id', '')}"
    M = _module("tools.loop.memory")
    if M is None:
        return "PENDING", "the experiment memory (tools.loop.memory) could not be imported"
    try:
        chk = M.check(idea)
    except Exception as e:  # noqa: BLE001
        return "PENDING", f"the experiment memory could not be read ({type(e).__name__}: {e})"
    if chk.get("blocked"):
        return "FAIL", chk.get("why") or "blocked by the experiment memory"
    sim = "; ".join(f"{h['source']} {h['id']} ({h['score']:.0%})" for h in (chk.get("similar") or [])[:3])
    return "PASS", "not in the ledger, not blocked by the experiment memory" + (f"; similar: {sim}" if sim else "")


def _matches(t: dict, p: dict) -> bool:
    return (t.get("features") or {}).get(p["rule"]["feature"]) == p["rule"]["value"]


def forward_trades(p: dict, trades: List[dict]) -> List[dict]:
    start = p["registered_at"][:10]
    return [t for t in trades if t["bot"] == p["bot"] and t["class"] in ("paper", "shadow") and t["day"] > start
            and (p["strategy"] == "any" or t["strategy"] == p["strategy"]) and t["outcome"].get("value") is not None]


def tracks(p: dict, fw: List[dict]) -> dict:
    """Daily returns of the current rule (every forward trade) and the proposed rule (matching trades skipped).
    A day-trade result in R becomes a return through its risk share of equity; a shadow trade (a replay, no fill) is
    charged the research cost model."""
    from tools import costs
    base: Dict[str, float] = {}
    prop: Dict[str, float] = {}
    cost: Dict[str, float] = {}
    for t in sorted(fw, key=lambda t: t["day"]):
        o, s = t["outcome"], t.get("size") or {}
        if o["metric"] == "R":
            risk = s.get("risk_pct_equity") or DEFAULT_RISK
            ret = float(o["value"]) * risk
        else:
            w = (s.get("notional_usd") or 0) / (s.get("equity_before") or 1)
            ret = float(o["value"]) * w
        c = 0.0
        if t["class"] == "shadow" and s.get("notional_usd") and s.get("equity_before"):
            c = costs.ASSUMED_BP / 1e4 * s["notional_usd"] / s["equity_before"]
        d = t["exit"].get("date") or t["day"]
        base[d] = base.get(d, 0.0) + ret - c
        prop.setdefault(d, 0.0)
        cost[d] = cost.get(d, 0.0)
        if not _matches(t, p):
            prop[d] += ret - c
            cost[d] += c
    return {"current": base, "proposed": prop, "costs": cost}


def stage_evidence(p: dict, trades: List[dict], registry_path: Optional[Path] = None, forward_dir: Optional[Path] = None) -> tuple:
    fw = forward_trades(p, trades)
    m = [t for t in fw if _matches(t, p)]
    counts = {"forward_trades": len(fw), "forward_matching": len(m)}
    if len(fw) < MIN_FORWARD_TRADES or len(m) < MIN_FORWARD_MATCHING:
        return "PENDING", (f"{len(fw)} of {MIN_FORWARD_TRADES} forward trades, {len(m)} of {MIN_FORWARD_MATCHING} matching the "
                           f"filter since {p['registered_at'][:10]}"), counts
    last = p["stages"]["evidence"]
    if last.get("state") == "PENDING" and last.get("forward_trades") and len(fw) < RERUN_GROWTH * last["forward_trades"] \
            and last.get("protocol_id"):
        return "PENDING", last["why"], dict(counts, protocol_id=last.get("protocol_id"))
    from tools import evidence as EV
    T = tracks(p, fw)
    forward_dir = Path(forward_dir or FORWARD)
    forward_dir.mkdir(parents=True, exist_ok=True)
    snap = forward_dir / f"{p['id']}-{len(fw)}.json"
    snap.write_text(json.dumps({"proposal": p["id"], "rule": p["rule_text"], "trades": [t["trade"] for t in fw],
                                "matching": [t["trade"] for t in m], **T}, indent=1, sort_keys=True))
    root = Path(__file__).resolve().parents[2]
    spec = {"hypothesis": f"{p['rule_text']} (from {p['finding']['test']}, week {p['week']})", "bot": p["bot"],
            "benchmark": "the current rule on the same forward days", "metric": "daily return from trade results",
            "criteria": EV.default_criteria(p["bot"]), "data": [str(snap.relative_to(root)) if snap.is_relative_to(root) else str(snap)],
            "cost_assumption": "paper fills are net of measured slippage; shadow trades are charged tools.costs.ASSUMED_BP a round trip",
            "trial_family": {"name": f"tradelearn:{p['bot']}:{p['strategy']}", "trials": max(1, int(p.get("tries") or 1))},
            "known_biases": ["the filter was found on earlier trades of the same bots; only later trades test it",
                             "shadow outcomes are replays at the next bar's open, not fills"],
            "risk_review_facts": {"symbols": sorted({t["symbol"] for t in fw}), "selection": "predefined"},
            "proposal": p["id"]}
    kw = {"registry_path": registry_path} if registry_path else {}
    try:
        proto = EV.register(spec, root=root, **kw)
        res = EV.run(proto["protocol_id"], T["proposed"], T["current"], costs=T["costs"], root=root, **kw)
    except Exception as e:  # noqa: BLE001 - fail closed
        return "PENDING", f"the evidence pipeline could not run ({type(e).__name__}: {e})", counts
    v = res.get("verdict")
    state = {"pass": "PASS", "rejected": "FAIL"}.get(v, "PENDING")
    return state, f"tools.evidence verdict: {v}", dict(counts, protocol_id=proto["protocol_id"], snapshot=spec["data"][0])


def stage_overfit(p: dict, trades: List[dict]) -> tuple:
    O = _module("tools.loop.overfit")
    if O is None or not hasattr(O, "audit"):
        return "PENDING", "the overfitting audit (tools.loop.overfit) is not on main yet"
    T = tracks(p, forward_trades(p, trades))
    inp = {"name": p["id"], "variants": {"current": T["current"], "proposed": T["proposed"]}, "chosen": "proposed",
           "tries": max(1, int(p.get("tries") or 1))}
    FORWARD.mkdir(parents=True, exist_ok=True)
    (FORWARD / f"{p['id']}-audit.json").write_text(json.dumps(inp, indent=1, sort_keys=True))   # the version gate reads it
    (FORWARD / f"{p['id']}-track.json").write_text(json.dumps({"net": T["proposed"], "cost": T["costs"]}, indent=1, sort_keys=True))
    try:
        a = O.audit(inp)
    except Exception as e:  # noqa: BLE001
        return "PENDING", f"the overfitting audit could not run ({type(e).__name__}: {e})"
    return ("PASS" if a.get("passed") else "FAIL"), f"overfitting audit: {a.get('verdict')}" + (
        f" ({'; '.join(a.get('flags') or [])})" if a.get("flags") else "")


def _rel(path: Path) -> str:
    root = Path(__file__).resolve().parents[2]
    try:
        return str(Path(path).relative_to(root))
    except ValueError:
        return str(path)


def stage_gate(p: dict) -> tuple:
    G = _module("tools.gate")
    if G is None or not hasattr(G, "check"):
        return "PENDING", "the version gate (tools.gate) is not on main yet"
    ev = p["stages"]["evidence"]
    cand = {"strategy": p["strategy"] if p["strategy"] != "any" else f"{p['bot']}-all", "bot": p["bot"], "rules": p["rule_text"],
            "params": {"skip_when": {p["rule"]["feature"]: p["rule"]["value"]}}, "universe": [],
            "data_period": [p["registered_at"][:10], date.today().isoformat()],
            "evidence": {"protocol_id": ev.get("protocol_id"), "audit_input": _rel(FORWARD / f"{p['id']}-audit.json")},
            "track": {"provider": "returns", "path": _rel(FORWARD / f"{p['id']}-track.json")},
            "source": f"tools/tradelearn proposal {p['id']}"}
    try:
        g = G.check(cand)
    except Exception as e:  # noqa: BLE001
        return "PENDING", f"the version gate could not run ({type(e).__name__}: {e})"
    v = g.get("verdict")
    return {"pass": "PASS", "fail": "FAIL"}.get(v, "PENDING"), f"version gate {g.get('key')}: {v}" + (
        f" ({'; '.join(g.get('reasons') or [])})" if g.get("reasons") else "")


def run_gates(trades: List[dict], L: Optional[LC.Log] = None, registry_path: Optional[Path] = None) -> List[dict]:
    """Move every open proposal as far as it can go this week. Later stages run only after earlier ones pass."""
    L = L or log()
    out = []
    for p in fold(L).values():
        if not is_open(p):
            out.append(p)
            continue
        if p["stages"]["memory"]["state"] != "PASS":
            st, why = stage_memory(p)
            _stage(L, p, "memory", st, why)
        if p["stages"]["memory"]["state"] == "PASS":
            st, why, extra = stage_evidence(p, trades, registry_path)
            if p["stages"]["evidence"]["state"] != "PASS":
                _stage(L, p, "evidence", st, why, **extra)
        if p["stages"]["evidence"]["state"] == "PASS" and p["stages"]["overfit"]["state"] != "PASS":
            st, why = stage_overfit(p, trades)
            _stage(L, p, "overfit", st, why)
        if p["stages"]["overfit"]["state"] == "PASS" and p["stages"]["gate"]["state"] != "PASS":
            st, why = stage_gate(p)
            _stage(L, p, "gate", st, why)
        p["status"] = status_of(p)
        out.append(p)
    return out
