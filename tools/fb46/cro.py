"""Chief Risk Officer: the central pre-trade gate and the global paper kill switch. Standard library only.

Independent of the CIO: it never reads a research decision, only the order, the data and the risk state.
The kill switch only ADDS a stop. It reads the bots' own kill switch (state/halt.json) and the owner's off switch
(state/off_switch.json) but never writes either. Recovery from a CRO stop is never automatic: it needs an explicit
--confirm with a reason, and is refused while any trigger is still active.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, time, timezone, timedelta
from pathlib import Path
from typing import Dict, List, Optional

from .common import ROOT, STATE, chain_append, now, record, write_json
from . import dataq as Q

KILL = "fb46/kill.json"
KILL_LOG = "fb46/kill_log.jsonl"
MAX_TRADE_RISK_PCT = 0.01        # bot/killswitch.py MAX_TRADE_RISK
TRADE_RISK_USD = 500.0           # bot/daytrade_live.py
CORRELATED_BUDGET_R = 1.5        # rule R44-3 (proposed): same-direction correlated positions share 1.5R
CORRELATED = [{"SPY", "QQQ", "VOO", "IVV", "DIA", "IWM"}]
MAX_COST_SHARE_OF_RISK = 0.10    # estimated round-trip cost above 10% of the planned risk = unreasonable
ACCOUNTING_TOLERANCE = 50.0      # USD between the ledger and the broker's fills
NY = timedelta(hours=-5)         # EST; the 2026 NYSE calendar in dataq.py. Summer time (EDT) would need -4


def _read(p: Path) -> Optional[dict]:
    try:
        return json.loads(p.read_text())
    except Exception:  # noqa: BLE001
        return None


def risk_limits_note(root: Path = ROOT) -> dict:
    txt = (root / "02 - Risk Limits.md").read_text() if (root / "02 - Risk Limits.md").exists() else ""
    g = lambda k: (re.search(rf"^{k}:\s*([^\s#]+)", txt, re.M) or [None, None])[1]
    return {"mode": g("mode"), "live_trading_confirmed": g("live_trading_confirmed"), "max_single_asset": g("max_single_asset"),
            "cost_bps": g("cost_bps")}


# ---------------------------------------------------------------- kill switch

def kill_status(state: Path = STATE, root: Path = ROOT) -> dict:
    reasons, src = [], {}
    k = _read(state / KILL)
    if k and k.get("tripped"):
        reasons.append(f"CRO kill switch: {k.get('reason')} ({k.get('at')})")
    src["cro_kill"] = k or {"tripped": False}
    h = _read(state / "halt.json")
    if h and h.get("halted"):
        reasons.append(f"day-trader kill switch (state/halt.json): {h.get('reason')}")
    src["halt"] = h or {"halted": False}
    off_p = state / "off_switch.json"
    off = _read(off_p) if off_p.exists() else None
    if off_p.exists() and (off is None or off.get("off", True)):
        reasons.append("owner's off switch is OFF (state/off_switch.json)")
    src["off_switch"] = off or ({"off": False} if not off_p.exists() else {"off": True, "note": "unreadable: treated as OFF"})
    rl = risk_limits_note(root)
    if (rl["mode"] or "").endswith("-live") or str(rl["live_trading_confirmed"]).lower() == "true":
        reasons.append(f"unauthorized trading mode: mode={rl['mode']}, live_trading_confirmed={rl['live_trading_confirmed']}")
    src["risk_limits"] = rl
    return {"stopped": bool(reasons), "reasons": reasons, "sources": src, "checked": now()}


def trip(reason: str, by: str, state: Path = STATE, detail: Optional[dict] = None) -> dict:
    rec = {"tripped": True, "reason": reason, "by": by, "at": now(), "detail": detail or {},
           "how_to_recover": "python -m tools.fb46 kill recover --confirm \"<why it is safe>\" (refused while a trigger is active)"}
    write_json(state / KILL, rec)
    chain_append(state / KILL_LOG, {"event": "trip", **rec})
    return rec


def recover(reason: str, by: str, confirm: bool, state: Path = STATE, root: Path = ROOT, triggers: Optional[List[str]] = None) -> dict:
    if not confirm:
        return {"ok": False, "why": "recovery needs --confirm: it is never automatic"}
    if not reason.strip():
        return {"ok": False, "why": "a reason is required"}
    active = triggers if triggers is not None else auto_triggers(state, root)
    if active:
        return {"ok": False, "why": "triggers still active: " + "; ".join(active)}
    k = _read(state / KILL) or {}
    if not k.get("tripped"):
        return {"ok": False, "why": "the CRO kill switch is not tripped"}
    rec = {"tripped": False, "recovered_at": now(), "recovered_by": by, "reason": reason, "previous": k}
    write_json(state / KILL, rec)
    chain_append(state / KILL_LOG, {"event": "recover", **rec})
    others = kill_status(state, root)
    return {"ok": True, "still_stopped_by": others["reasons"]}


def auto_triggers(state: Path = STATE, root: Path = ROOT, data_ok: Optional[bool] = None) -> List[str]:
    """Conditions that must stop all new paper orders. Each is computed from records, never assumed."""
    out = []
    rl = risk_limits_note(root)
    if (rl["mode"] or "").endswith("-live") or str(rl["live_trading_confirmed"]).lower() == "true":
        out.append("unauthorized trading mode")
    for f in ("data/history.csv", "state/strategy_config.json"):
        if not (root / f).exists():
            out.append(f"missing critical dependency {f}")
    dl = _read(state / "daytrade_live.json") or {}
    rec = _read(state / "daytrade_reconcile.json") or {}
    if dl.get("trades") and rec.get("broker_round_trip_pnl") is not None:
        gap = sum(t.get("pnl", 0) for t in dl["trades"]) - rec["broker_round_trip_pnl"]
        if abs(gap) > ACCOUNTING_TOLERANCE:
            out.append(f"accounting mismatch: ledger minus broker fills {gap:+.2f} USD")
    snap = _read(state / "alpaca_snapshot.json") or {}
    seen = {}
    for o in snap.get("orders") or []:
        key = (o.get("symbol"), o.get("side"), o.get("notional") or o.get("qty"), (o.get("submitted_at") or "")[:19])
        if key in seen:
            out.append(f"duplicate order: {key}")
        seen[key] = 1
    days = dl.get("days") or []
    if days:
        peak = max([dl.get("start_equity") or 0] + [d["equity"] for d in days])
        if peak and days[-1]["equity"] < peak * 0.92:
            out.append(f"day-trading drawdown {days[-1]['equity'] / peak - 1:.1%} beyond 8%")
    per_day: Dict[str, int] = {}
    for t in dl.get("trades") or []:
        per_day[t["date"]] = per_day.get(t["date"], 0) + 1
    if per_day and max(per_day.values()) > 6:
        out.append(f"uncontrolled strategy behaviour: {max(per_day.values())} trades in one day")
    if data_ok is False:
        out.append("market-data failure on an instrument the bots trade")
    return out


# ---------------------------------------------------------------- pre-trade gate

def market_open(ts_utc: datetime, bot: str) -> (bool, str):
    t = (ts_utc + NY).replace(tzinfo=None)
    d = t.date().isoformat()
    if t.weekday() >= 5 or d in Q.NYSE_HOLIDAYS_2026:
        return False, f"{d} is not a trading day"
    close = time(13, 0) if d in Q.NYSE_EARLY_CLOSE_2026 else time(16, 0)
    if not (time(9, 30) <= t.time() < close):
        return False, f"{t:%H:%M} New York is outside the session (09:30-{close:%H:%M})"
    if bot == "day-trader" and t.time() >= time(15, 50):
        return False, "no new day-trading entries after 15:50 (flat by 15:55)"
    return True, f"{t:%H:%M} New York, session open"


def gate(order: dict, state: Path = STATE, root: Path = ROOT, data_report: Optional[dict] = None,
         open_positions: Optional[List[dict]] = None) -> dict:
    """Ten checks before a proposed PAPER order. Any hard FAIL rejects it. Advisory until the bots call it."""
    checks = []

    def add(n, name, ok, detail, hard=True):
        checks.append({"n": n, "check": name, "result": "PASS" if ok else ("FAIL" if hard else "WARN"), "detail": detail})

    cfg = _read(state / "strategy_config.json") or {}
    bot = order.get("bot", "?")
    sym = str(order.get("symbol", "")).upper()
    eligible = bool(re.fullmatch(r"[A-Z]{1,5}(\.[A-Z])?", sym)) and order.get("asset_class", "us_equity") == "us_equity"
    add(1, "Instrument eligible", eligible, f"{sym}: US-listed stock or ETF" if eligible else f"{sym or '?'} is not an eligible US equity symbol")
    dr = data_report or {}
    ser = [s for s in dr.get("series", []) if s["symbol"] == sym]
    as_of = order.get("data_as_of")
    ts = datetime.fromisoformat(order["time"].replace("Z", "+00:00")) if order.get("time") else datetime.now(timezone.utc)
    if as_of:
        age = (ts.date() - datetime.fromisoformat(as_of[:10]).date()).days
        data_ok = age <= 4 and not any(s["status"] == "FAIL" for s in ser)
        add(2, "Market data valid", data_ok, f"price as of {as_of[:10]} ({age} days before the order)"
            + ("; data-quality FAIL on this symbol" if any(s["status"] == "FAIL" for s in ser) else ""))
    else:
        add(2, "Market data valid", False, "the order carries no price timestamp (data_as_of)")
    b = (cfg.get("bots") or {}).get(bot, {})
    strat = order.get("strategy")
    active = bool(b) and b.get("mode") not in ("no-trade", "cash", "off") and strat in (b.get("active") or [])
    add(3, "Approved strategy active", active,
        f"{bot}: mode {b.get('mode', '?')}, active {b.get('active', [])}; order from {strat}" if b else f"unknown bot {bot}")
    rl = risk_limits_note(root)
    paper = order.get("mode", "paper") == "paper" and not (rl["mode"] or "").endswith("-live") and str(rl["live_trading_confirmed"]).lower() != "true"
    valid = order.get("side") in ("buy", "sell") and float(order.get("qty") or 0) > 0 and paper
    add(4, "Order permitted", valid, f"side {order.get('side')}, qty {order.get('qty')}, paper only" if valid else
        "rejected: not a valid paper order (real money is disabled; side must be buy/sell; quantity positive)")
    eq = float(order.get("equity") or 0)
    price, stop, qty = float(order.get("price") or 0), order.get("stop"), float(order.get("qty") or 0)
    risk = abs(price - float(stop)) * qty if stop not in (None, "") else None
    if risk is None:
        add(5, "Position size within limits", False, "no stop: the risk of the order cannot be measured")
    else:
        lim = min(TRADE_RISK_USD, MAX_TRADE_RISK_PCT * eq) if eq else TRADE_RISK_USD
        add(5, "Position size within limits", risk <= lim + 1e-6, f"risk {risk:,.2f} USD vs limit {lim:,.2f} (min of $500 and 1% of equity)")
    same = [p for p in (open_positions or []) if p.get("side") == order.get("side")
            and any(sym in g and p.get("symbol") in g for g in CORRELATED)]
    comb = (risk or 0) + sum(float(p.get("risk") or 0) for p in same)
    add(6, "Portfolio exposure acceptable", comb <= CORRELATED_BUDGET_R * TRADE_RISK_USD + 1e-6,
        f"combined risk with correlated same-direction positions {comb:,.2f} USD vs {CORRELATED_BUDGET_R * TRADE_RISK_USD:,.0f} (1.5R)")
    cost = price * qty * 2 * float(rl["cost_bps"] or 10) / 1e4
    add(7, "Estimated execution cost reasonable", risk is not None and cost <= MAX_COST_SHARE_OF_RISK * risk,
        f"round-trip cost about {cost:,.2f} USD at {rl['cost_bps'] or 10} bp a side vs planned risk {risk or 0:,.2f}", hard=False)
    ok, why = market_open(ts, bot)
    add(8, "Market open", ok, why)
    unresolved = [i for s in ser for i in s["issues"] if s["status"] == "FAIL"]
    add(9, "No unresolved data issues", not unresolved, "; ".join(unresolved) or "none on this symbol")
    ks = kill_status(state, root)
    add(10, "No risk rule violated (kill switches clear)", not ks["stopped"], "; ".join(ks["reasons"]) or "all clear")
    fails = [c for c in checks if c["result"] == "FAIL"]
    decision = "REJECT" if fails else "APPROVE (paper only)"
    return record("risk_review", "CRO (tools/fb46/cro.py)", {"order": order, "checks": checks, "decision": decision,
                                                              "failed": [c["check"] for c in fails]},
                  sources=["state/strategy_config.json", "02 - Risk Limits.md", "state/halt.json", "state/off_switch.json",
                           "state/fb46/kill.json", "FB46 data-quality report"],
                  evidence=[f"{c['n']}. {c['check']}: {c['result']}" for c in checks], version="fb46-cro-1",
                  validation="VALIDATED CALCULATION", limitations=["advisory until the bots call it before each order",
                                                                   "New York time assumes EST (Nov-Mar)"],
                  consumers=["day trader", "long-term bot", "CIO", "health monitor"])
