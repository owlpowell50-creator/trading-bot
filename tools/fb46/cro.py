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
try:
    from zoneinfo import ZoneInfo
    NY = ZoneInfo("America/New_York")      # EST in winter, EDT in summer
except Exception:  # noqa: BLE001 - no tz database: fall back to EST and say so in the check
    NY = timezone(timedelta(hours=-5))
LONG_TERM_COST_SHARE = 0.01      # long-term bot: estimated one-way cost above 1% of the order value = unreasonable
DT_DATA_MAX_MIN = 15.0           # day trader: the signal bar must have closed within 15 minutes (the bot's own rule is 8)
RECENT_DAYS = 10                 # the trade-count trigger looks at the last 10 calendar days


def _read(p: Path) -> Optional[dict]:
    try:
        return json.loads(p.read_text())
    except Exception:  # noqa: BLE001
        return None


def risk_limits_note(root: Path = ROOT) -> dict:
    txt = (root / "02 - Risk Limits.md").read_text() if (root / "02 - Risk Limits.md").exists() else ""
    g = lambda k: (re.search(rf"^{k}:\s*([^\s#]+)", txt, re.M) or [None, None])[1]
    return {"mode": g("mode"), "live_trading_confirmed": g("live_trading_confirmed"), "max_single_asset": g("max_single_asset"),
            "cost_bps": g("cost_bps"), "data_max_age_days": g("data_max_age_days")}


# ---------------------------------------------------------------- kill switch

def kill_status(state: Path = STATE, root: Path = ROOT, bot: Optional[str] = None, paths: Optional[dict] = None) -> dict:
    """Every stop that applies. bot=None: the global view. The day trader's own kill switch (state/halt.json) stops
    the day-trading account only, as in bot/killswitch.py; the CRO stop and the owner's off switch stop both bots."""
    paths = paths or {}
    reasons, src = [], {}
    k = _read(paths.get("kill") or state / KILL)
    if k and k.get("tripped"):
        reasons.append(f"CRO kill switch: {k.get('reason')} ({k.get('at')})")
    src["cro_kill"] = k or {"tripped": False}
    h = _read(paths.get("halt") or state / "halt.json")
    if h and h.get("halted") and bot in (None, "day-trader"):
        reasons.append(f"day-trader kill switch (state/halt.json): {h.get('reason')}")
    src["halt"] = h or {"halted": False}
    off_p = paths.get("off") or state / "off_switch.json"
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


def accounting_gap(state: Path = STATE) -> Optional[dict]:
    """The day trader's ledger P&L minus the broker's round-trip P&L, over the dates the fill check covers.
    The fill check (tools/daytrade_reconcile.py) runs on its own schedule: trades after its last round trip are not in it yet."""
    dl = _read(state / "daytrade_live.json") or {}
    rec = _read(state / "daytrade_reconcile.json") or {}
    if not dl.get("trades") or rec.get("broker_round_trip_pnl") is None:
        return None
    through = max([(rt.get("entry_time") or "")[:10] for rt in rec.get("round_trips") or []] or [""])
    led = sum(t.get("pnl", 0) for t in dl["trades"] if not through or t.get("date", "") <= through)
    return {"ledger": led, "broker": rec["broker_round_trip_pnl"], "gap": led - rec["broker_round_trip_pnl"], "through": through,
            "unreconciled_trades": sum(1 for t in dl["trades"] if through and t.get("date", "") > through)}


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
    acc = accounting_gap(state)
    if acc and abs(acc["gap"]) > ACCOUNTING_TOLERANCE:
        out.append(f"accounting mismatch: ledger minus broker fills {acc['gap']:+.2f} USD (trades to {acc['through'] or 'date unknown'})")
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
    since = (datetime.now(timezone.utc) - timedelta(days=RECENT_DAYS)).date().isoformat()
    for t in dl.get("trades") or []:                   # recent days only: an old day must not block recovery forever
        if t.get("date", "") >= since:
            per_day[t["date"]] = per_day.get(t["date"], 0) + 1
    if per_day and max(per_day.values()) > 6:
        out.append(f"uncontrolled strategy behaviour: {max(per_day.values())} trades in one day (last {RECENT_DAYS} days)")
    if data_ok is False:
        out.append("market-data failure on an instrument the bots trade")
    return out


# ---------------------------------------------------------------- pre-trade gate

def market_open(ts_utc: datetime, bot: str, clock_open: Optional[bool] = None) -> (bool, str):
    """Is the regular session open? The broker's own clock wins when the caller has it (the bots always do);
    otherwise the NYSE calendar in dataq.py, which covers 2026 only."""
    if ts_utc.tzinfo is None:
        ts_utc = ts_utc.replace(tzinfo=timezone.utc)
    t = ts_utc.astimezone(NY)
    d = t.date().isoformat()
    close = time(13, 0) if d in Q.NYSE_EARLY_CLOSE_2026 else time(16, 0)
    if clock_open is not None:
        if not clock_open:
            return False, f"{t:%H:%M} New York: the broker's clock says the market is closed"
        why = f"{t:%H:%M} New York, session open (broker clock)"
    else:
        if t.weekday() >= 5 or d in Q.NYSE_HOLIDAYS_2026:
            return False, f"{d} is not a trading day"
        if not (time(9, 30) <= t.time() < close):
            return False, f"{t:%H:%M} New York is outside the session (09:30-{close:%H:%M})"
        why = f"{t:%H:%M} New York, session open" + ("" if t.year == 2026 else
                                                     f" (no NYSE holiday calendar for {t.year}: weekday hours only)")
    if bot == "day-trader" and t.time() >= time(15, 50):
        return False, "no new day-trading entries after 15:50 (flat by 15:55)"
    return True, why


def reduces_risk(order: dict) -> bool:
    """True when the order only shrinks the bot's exposure: selling part or all of a long it holds, buying back part
    or all of a short, or (long-term bot) buying its T-bill cash fund. A kill switch never blocks these."""
    qty = float(order.get("qty") or 0)
    held = order.get("held_qty")
    side = order.get("side")
    if order.get("cash_equivalent") and side == "buy":
        return True
    if held is None:
        return False
    held = float(held)
    if side == "sell" and held > 0:
        return qty <= held + 1e-9 if qty else bool(order.get("notional"))
    if side == "buy" and held < 0:
        return 0 < qty <= -held + 1e-9
    return False


def gate(order: dict, state: Path = STATE, root: Path = ROOT, data_report: Optional[dict] = None,
         open_positions: Optional[List[dict]] = None, paths: Optional[dict] = None, clock_open: Optional[bool] = None,
         log_path: Optional[Path] = None) -> dict:
    """Ten checks before a proposed PAPER order. Any hard FAIL rejects it.

    The bots call it before every order they send (owner's approval, 5 Dec 2026): bot/cro_gate.py. `paths` points the
    checks at the files the calling bot itself reads (strategy config, halt file, off switch, CRO kill file), and
    `clock_open` passes the broker's clock. Orders that only reduce risk (see reduces_risk) are never blocked by a
    kill switch, stale data or a sizing limit: the bots already close positions under their own halt and the owner's
    off switch, and a stop must never trap the account in risk. With `log_path` the decision is appended to a
    hash-chained log."""
    checks = []
    paths = paths or {}

    def add(n, name, ok, detail, hard=True):
        checks.append({"n": n, "check": name, "result": "PASS" if ok else ("FAIL" if hard else "WARN"), "detail": detail})

    cfg = _read(paths.get("config") or state / "strategy_config.json") or {}
    bot = order.get("bot", "?")
    lt = bot == "long-term"
    sym = str(order.get("symbol", "")).upper()
    red = reduces_risk(order)
    tag = " (order only reduces risk)" if red else ""
    eligible = bool(re.fullmatch(r"[A-Z]{1,5}(\.[A-Z])?", sym)) and order.get("asset_class", "us_equity") == "us_equity"
    add(1, "Instrument eligible", eligible, f"{sym}: US-listed stock or ETF" if eligible else f"{sym or '?'} is not an eligible US equity symbol")
    rl = risk_limits_note(root)
    dr = data_report or {}
    ser = [s for s in dr.get("series", []) if s["symbol"] == sym]
    as_of = order.get("data_as_of")
    ts = datetime.fromisoformat(order["time"].replace("Z", "+00:00")) if order.get("time") else datetime.now(timezone.utc)
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    if as_of:
        a = datetime.fromisoformat(as_of.replace("Z", "+00:00"))
        if bot == "day-trader" and "T" in as_of:          # intraday: the signal bar's close time
            a = a if a.tzinfo else a.replace(tzinfo=timezone.utc)
            mins = (ts - a).total_seconds() / 60
            data_ok, what = -1 <= mins <= DT_DATA_MAX_MIN, f"signal bar closed {mins:.0f} minutes before the order (limit {DT_DATA_MAX_MIN:.0f})"
        else:
            lim = int(float(rl.get("data_max_age_days") or 4))
            age = (ts.astimezone(NY).date() - a.date()).days
            data_ok, what = age <= lim, f"price as of {as_of[:10]} ({age} days before the order, limit {lim})"
        bad = any(s["status"] == "FAIL" for s in ser)
        add(2, "Market data valid", (data_ok and not bad) or red, what + ("; data-quality FAIL on this symbol" if bad else "") + tag,
            hard=not red)
    else:
        add(2, "Market data valid", red, "the order carries no price timestamp (data_as_of)" + tag, hard=not red)
    b = (cfg.get("bots") or {}).get(bot, {})
    strat = order.get("strategy")
    if not b:
        add(3, "Approved strategy active", False, f"unknown bot {bot}")
    elif lt and b.get("mode") == "cash":
        ok3 = strat == "cash-policy" and red
        add(3, "Approved strategy active", ok3, "long-term: owner's CASH paper policy; " +
            ("the order moves the account toward the cash fund" if ok3 else f"only moves to the cash fund are allowed ({sym} {order.get('side')})"))
    else:
        active = b.get("mode") == "paper" and strat in (b.get("active") or [])
        add(3, "Approved strategy active", active, f"{bot}: mode {b.get('mode', '?')}, active {b.get('active', [])}; order from {strat}")
    paper = order.get("mode", "paper") == "paper" and not (rl["mode"] or "").endswith("-live") and str(rl["live_trading_confirmed"]).lower() != "true"
    size_ok = float(order.get("qty") or 0) > 0 or (lt and float(order.get("notional") or 0) > 0)
    no_short = not (lt and order.get("side") == "sell" and not red)        # the long-term bot never sells what it does not hold
    valid = order.get("side") in ("buy", "sell") and size_ok and paper and no_short
    add(4, "Order permitted", valid, f"side {order.get('side')}, {('qty ' + str(order.get('qty'))) if order.get('qty') else ('$' + str(order.get('notional')))}, paper only"
        if valid else "rejected: not a valid paper order (real money is disabled; side must be buy/sell; size positive"
        + ("; the long-term bot never sells more than it holds" if not no_short else "") + ")")
    eq = float(order.get("equity") or 0)
    price, stop, qty = float(order.get("price") or 0), order.get("stop"), float(order.get("qty") or 0)
    notional = float(order.get("notional") or 0) or price * qty
    risk = abs(price - float(stop)) * qty if stop not in (None, "") else None
    if lt:
        cap = float(rl.get("max_single_asset") or 0.8)
        w = order.get("weight_after")
        ok5 = red or order.get("cash_equivalent") or (w is not None and float(w) <= cap + 0.005)
        add(5, "Position size within limits", bool(ok5), (f"{sym} at {float(w):.0%} of the account after the order vs the {cap:.0%} limit (max_single_asset)"
                                                         if w is not None else "no post-trade weight supplied") + tag
            + (" (cash fund: no limit)" if order.get("cash_equivalent") else ""), hard=not red)
        g = order.get("gross_after")
        ok6 = g is not None and float(g) <= 1.0 + 0.01
        add(6, "Portfolio exposure acceptable", ok6 or red, f"invested after the orders {float(g or 0):.0%} of equity (no leverage, limit 100%)" + tag,
            hard=not red)
        cost = notional * float(rl["cost_bps"] or 10) / 1e4
        add(7, "Estimated execution cost reasonable", notional > 0 and cost <= LONG_TERM_COST_SHARE * notional,
            f"one-way cost about {cost:,.2f} USD at {rl['cost_bps'] or 10} bp on {notional:,.2f}", hard=False)
    else:
        if risk is None:
            add(5, "Position size within limits", red, "no stop: the risk of the order cannot be measured" + tag, hard=not red)
        else:
            lim = min(TRADE_RISK_USD, MAX_TRADE_RISK_PCT * eq) if eq else TRADE_RISK_USD
            add(5, "Position size within limits", risk <= lim + 1e-6 or red, f"risk {risk:,.2f} USD vs limit {lim:,.2f} (min of $500 and 1% of equity)" + tag,
                hard=not red)
        same = [p for p in (open_positions or []) if p.get("side") == order.get("side")
                and any(sym in g and p.get("symbol") in g for g in CORRELATED)]
        comb = (risk or 0) + sum(float(p.get("risk") or 0) for p in same)
        add(6, "Portfolio exposure acceptable", comb <= CORRELATED_BUDGET_R * TRADE_RISK_USD + 1e-6 or red,
            f"combined risk with correlated same-direction positions {comb:,.2f} USD vs {CORRELATED_BUDGET_R * TRADE_RISK_USD:,.0f} (1.5R)" + tag,
            hard=not red)
        cost = price * qty * 2 * float(rl["cost_bps"] or 10) / 1e4
        add(7, "Estimated execution cost reasonable", risk is not None and cost <= MAX_COST_SHARE_OF_RISK * risk,
            f"round-trip cost about {cost:,.2f} USD at {rl['cost_bps'] or 10} bp a side vs planned risk {risk or 0:,.2f}", hard=False)
    ok, why = market_open(ts, bot, clock_open)
    if not ok and red and "15:50" in why:
        ok, why = True, why.replace("no new day-trading entries", "closing order allowed") + tag
    add(8, "Market open", ok, why)
    unresolved = [i for s in ser for i in s["issues"] if s["status"] == "FAIL"]
    if dr.get("error"):
        unresolved.append(f"data-quality check could not run: {dr['error']}")
    add(9, "No unresolved data issues", not unresolved or red, ("; ".join(unresolved) or ("none on this symbol" if dr
        else "no daily data-quality report for intraday orders; the bot's fresh-data rule checks the bars")) + tag, hard=not red)
    ks = kill_status(state, root, bot=bot, paths=paths)
    add(10, "No risk rule violated (kill switches clear)", not ks["stopped"] or red,
        ("; ".join(ks["reasons"]) or "all clear") + (tag if ks["stopped"] else ""), hard=not red)
    fails = [c for c in checks if c["result"] == "FAIL"]
    decision = "REJECT" if fails else "APPROVE (paper only)"
    rec = record("risk_review", "CRO (tools/fb46/cro.py)", {"order": order, "checks": checks, "decision": decision,
                                                             "failed": [c["check"] for c in fails], "reduces_risk": red},
                 sources=["state/strategy_config.json", "02 - Risk Limits.md", "state/halt.json", "state/off_switch.json",
                          "state/fb46/kill.json", "broker clock" if clock_open is not None else "NYSE 2026 calendar",
                          "FB46 data-quality report" if dr else "the bot's own bars"],
                 evidence=[f"{c['n']}. {c['check']}: {c['result']}" for c in checks], version="fb46-cro-2",
                 validation="VALIDATED CALCULATION",
                 limitations=["checks the order the bot proposes; the bot's own kill switch, combined-risk and fresh-data rules still run first",
                              "orders that only reduce risk are never blocked by a stop, stale data or a sizing limit"],
                 consumers=["day trader", "long-term bot", "CIO", "health monitor"])
    if log_path is not None:
        chain_append(Path(log_path), {"event": "gate", "bot": bot, "symbol": sym, "side": order.get("side"),
                                      "decision": decision, "failed": rec["payload"]["failed"], "reduces_risk": red,
                                      "strategy": strat, "record_id": rec["id"], "checks": checks})
    return rec
