"""
strategy_config.py - which strategy each paper bot runs, and how it got there (Financial Brain 40.0, 4 Dec 2026).

state/strategy_config.json is the one switch both bots read at the start of every run:

    day-trader  mode "paper": place paper orders for the `active` strategies
                mode "no-trade": the cash / no-trade paper policy - no new orders (anything open is still closed at
                15:55); the strategies listed in `shadow` still run every session as experiments: their decisions
                are computed and journaled, never sent
    long-term   mode "paper": rebalance to the `active` strategy's target
                mode "cash": hold the cash fund (T-bills); the `shadow` strategy's target is still computed each run
                and journaled as an experimental decision

A missing file means the configuration from before 4 Dec 2026 (both bots trading their live rules on paper).
Every change is also an `activation` record in state/learn/strategies.jsonl - immutable, with the previous
configuration inside - and `rollback` restores the previous one as a new record. Nothing here can turn on real
money: a configuration that names a live mode or sets paper_only to false is refused, and the bots' own guards
(02 - Risk Limits: live_trading_confirmed, the paper endpoints) are untouched. Risk limits are not stored here and
cannot be changed here.

    python -m bot.strategy_config show
    python -m bot.strategy_config set day-trader no-trade --shadow orb-pair@v1 skill-pack@v1 --why "..." --approval "..."
    python -m bot.strategy_config rollback day-trader --why "..."
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from datetime import datetime, timezone

from .data import ROOT

FILE = ROOT / "state" / "strategy_config.json"
MODES = {"day-trader": ("paper", "no-trade"), "long-term": ("paper", "cash")}
DEFAULT = {
    "paper_only": True,
    "bots": {
        "day-trader": {"mode": "paper", "active": ["orb-pair@v1", "skill-pack@v1"], "shadow": [],
                       "since": "2026-11-30", "why": "configuration before Financial Brain 40.0 (owner marked H-006 alive on 2 Dec 2026; "
                                                      "the skill pack is a paper trial, H-007)"},
        "long-term": {"mode": "paper", "active": ["core@v1"], "shadow": [], "since": "2026-11-12",
                      "why": "configuration before Financial Brain 40.0 (owner marked H-008 alive on 1 Dec 2026)"},
    },
}
RISK_LIMITS = {"day-trader": "unchanged: kill switch 2% day / 8% drawdown / 1% per order (bot/killswitch.py), $500 a trade, $5,000 a "
                             "day, combined limit 10% below both bots' peak, flat by 15:55, fresh-data rule, owner's off switch",
               "long-term": "unchanged: 25% drawdown halt, at most 80% in one fund, 10% no-trade band, owner's off switch"}


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def validate(cfg: dict) -> dict:
    if cfg.get("paper_only") is not True:
        raise ValueError("strategy config must set paper_only: true (real money is the owner's decision, made elsewhere)")
    for bot, c in (cfg.get("bots") or {}).items():
        if bot not in MODES:
            raise ValueError(f"unknown bot {bot}")
        if c.get("mode") not in MODES[bot]:
            raise ValueError(f"{bot}: mode must be one of {MODES[bot]} (no live mode can be set here)")
        if c["mode"] == "paper" and not c.get("active"):
            raise ValueError(f"{bot}: paper mode needs an active strategy")
    return cfg


def load(path=None) -> dict:
    p = path or FILE
    if not p.exists():
        return copy.deepcopy(DEFAULT)
    try:
        return validate(json.loads(p.read_text()))
    except Exception as e:  # noqa: BLE001 - an unreadable or invalid switch must fail safe: no new orders
        return {"paper_only": True, "error": f"{type(e).__name__}: {e}",
                "bots": {"day-trader": {"mode": "no-trade", "active": [], "shadow": [], "why": "config unreadable: fail safe"},
                         "long-term": {"mode": "cash", "active": [], "shadow": [], "why": "config unreadable: fail safe"}}}


def get(bot: str, path=None) -> dict:
    return load(path)["bots"][bot]


def _record(bot, new_cfg, old_cfg, why, approval, evidence, kind="activation"):
    from .learn.core import strategies_log
    V = strategies_log()
    n = len([r for r in V.load() if r["kind"] == "activation" and r["data"]["bot"] == bot]) + 1
    rec, _ = V.append("activation", f"ACT-{bot}-{n}", {"bot": bot, "config": new_cfg, "previous": old_cfg, "why": why,
                                                       "approval": approval, "evidence": evidence, "event": kind,
                                                       "risk_limits": RISK_LIMITS[bot]}, "bot/strategy_config.py")
    return rec


def _promotion(old: dict, mode: str, active) -> bool:
    """Paper orders for a different set of strategies (or paper orders resumed) = a promotion to active paper execution."""
    return mode == "paper" and (old.get("mode") != "paper" or sorted(old.get("active") or []) != sorted(active or []))


def _require_owner_grant(bot: str, active, what: str, approvals_path=None) -> None:
    """PROJECT REALITY 61.0: a promotion needs a recorded owner grant (bot/reality/approvals.py); de-risking does not."""
    from .reality.approvals import require
    require("PROMOTE_STRATEGY_TO_PAPER", {"bot": bot, "active": sorted(active or [])}, what=what, by="bot/strategy_config.py",
            path=approvals_path)


def _require_approval_list(bot: str, active, approval_list_path=None) -> None:
    """Locked risk layer (owner request 14 Dec 2026): every strategy promoted to paper orders must have passed the
    evidence pipeline and been approved by the owner on the approval list (bot/approval_list.py)."""
    from . import approval_list as AL
    missing = [s for s in sorted(active or []) if not AL.approved(bot, s, approval_list_path)]
    if missing:
        raise PermissionError(f"{bot}: {', '.join(missing)} not approved by the owner on the approval list "
                              "(it must pass the evidence pipeline, be filed with python -m bot.risk_guard propose, and be "
                              "approved in Actions -> Owner decision); nothing changed")


def activate(bot: str, mode: str, active=None, shadow=None, why: str = "", approval: str = "", evidence=None, path=None,
             validated: bool = False, approvals_path=None, approval_list_path=None) -> dict:
    """Set a bot's paper policy. The previous configuration is kept in the activation record. Promoting strategies to
    active paper orders also needs the owner's approval on the approval list (after the evidence pipeline) and his
    recorded grant; moving to no-trade or cash never does."""
    if not why or not approval:
        raise ValueError("an activation needs a reason and an approval reference (the owner's instruction)")
    p = path or FILE
    cfg = load(p)
    if cfg.get("error"):
        cfg = copy.deepcopy(DEFAULT)
    old = copy.deepcopy(cfg["bots"][bot])
    if _promotion(old, mode, active):
        _require_approval_list(bot, active, approval_list_path)
        _require_owner_grant(bot, active, f"activate {bot} {mode} {sorted(active or [])}", approvals_path)
    new = {"mode": mode, "active": list(active or []), "shadow": list(shadow or []), "since": now_utc(), "why": why,
           "approval": approval, "evidence": evidence,
           "validated": bool(validated) if mode == "paper" else None}     # paper orders for an unvalidated rule = experimental
    cfg["bots"][bot] = new
    validate(cfg)
    rec = _record(bot, new, old, why, approval, evidence)
    new["activation_record"] = rec["id"]
    cfg["updated"] = new["since"]
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, indent=1))
    tmp.replace(p)                                     # atomic: a crash never leaves half a switch
    return new


def rollback(bot: str, why: str, path=None, approvals_path=None, approval_list_path=None) -> dict:
    """Restore the configuration in force before the bot's latest activation (recorded as a new activation)."""
    from .learn.core import strategies_log
    acts = [r for r in strategies_log().load() if r["kind"] == "activation" and r["data"]["bot"] == bot]
    if not acts:
        raise ValueError(f"{bot}: no activation to roll back")
    prev = acts[-1]["data"]["previous"]
    p = path or FILE
    cfg = load(p)
    old = copy.deepcopy(cfg["bots"][bot])
    if _promotion(old, prev.get("mode"), prev.get("active")):
        _require_approval_list(bot, prev.get("active"), approval_list_path)
        _require_owner_grant(bot, prev.get("active"), f"rollback {bot} to {prev.get('mode')} {sorted(prev.get('active') or [])}",
                             approvals_path)
    restored = dict(prev, since=now_utc(), why=f"rollback: {why}")
    cfg["bots"][bot] = restored
    validate(cfg)
    rec = _record(bot, restored, old, f"rollback: {why}", "rollback of " + acts[-1]["id"], acts[-1]["id"], kind="rollback")
    restored["activation_record"] = rec["id"]
    cfg["updated"] = restored["since"]
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, indent=1))
    tmp.replace(p)
    return restored


def long_term_policy(signal_target: dict | None, values: dict, equity: float, cfg: dict) -> tuple:
    """(target to trade, force a rebalance now?, cash policy?). Under the cash policy the target is the cash fund and
    the first run after the switch rebalances at once (no-trade band 0); otherwise the strategy's own target."""
    if cfg.get("mode") == "cash":
        risky = sum(v for a, v in values.items() if a != "CASH")
        return {"CASH": 1.0}, bool(equity and risky / equity > 0.02), True
    return signal_target, False, False


def describe(bot: str, path=None) -> str:
    c = get(bot, path)
    if c["mode"] == "paper":
        s = f"PAPER: {', '.join(c['active'])}" + ("" if c.get("validated") else " (experimental: not validated)")
    else:
        s = "CASH / NO-TRADE paper policy" if bot == "day-trader" else "CASH paper policy (T-bill fund)"
    if c.get("shadow"):
        s += f"; experimental shadow trials (no orders): {', '.join(c['shadow'])}"
    return s


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m bot.strategy_config")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("show")
    s = sub.add_parser("set")
    s.add_argument("bot", choices=list(MODES))
    s.add_argument("mode")
    s.add_argument("--active", nargs="*", default=[])
    s.add_argument("--shadow", nargs="*", default=[])
    s.add_argument("--why", required=True)
    s.add_argument("--approval", required=True)
    s.add_argument("--evidence")
    s.add_argument("--validated", action="store_true", help="only when the strategy met the activation standard")
    r = sub.add_parser("rollback")
    r.add_argument("bot", choices=list(MODES))
    r.add_argument("--why", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "show":
        for b in MODES:
            print(f"{b}: {describe(b)}")
        return 0
    if a.cmd == "set":
        c = activate(a.bot, a.mode, a.active, a.shadow, a.why, a.approval, a.evidence, validated=a.validated)
        print(f"{a.bot}: {describe(a.bot)} (record {c['activation_record']})")
        return 0
    if a.cmd == "rollback":
        c = rollback(a.bot, a.why)
        print(f"{a.bot}: rolled back to {describe(a.bot)} (record {c['activation_record']})")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
