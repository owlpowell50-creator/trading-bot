"""
ledger.py - every scan and every setup the Trading Opportunity Analyst produces, kept forever and never edited.

The record lives in its own hash-chained, append-only log, state/learn/opportunities.jsonl (bot.learn.core.Log, the
same machinery as the learning journal; demonstrations go to state/learn/demo/opportunities.jsonl). Kinds:
  protocol   rules and evaluation criteria, written BEFORE they are used
  scan       one scan: inputs, universe, data sources and timestamps, counts, rejected setups with reasons
  setup      one qualifying or candidate setup, exactly as proposed (id OPP-...), with its market data snapshot
  outcome    a later evaluation of a setup, pointing at it; the setup itself is never changed
  amendment  a correction to a record (bot.learn.core.Log.amend), never an edit

Outcome rules (evaluate()):
  * daily bars after the scan's last bar only (no look-ahead); the trigger is the first bar that trades through the entry
  * a gap through the entry fills at the open (worse); a gap through the stop exits at the open (worse)
  * when one daily bar touches both the stop and a target (or the entry and the stop), the order inside the bar is
    unknown: intraday bars decide it when supplied, otherwise the outcome is AMBIGUOUS and gets no win or loss
  * costs: the setup's assumed round trip is charged on every simulated fill; results are SIMULATED from bars, never
    broker fills
"""
from __future__ import annotations

import hashlib
import json

from ..learn.core import Log, STATE, DEMO, now_utc

LOG = STATE / "opportunities.jsonl"
DEMO_LOG = DEMO / "opportunities.jsonl"


def log(demo: bool = False) -> Log:
    return Log(DEMO_LOG if demo else LOG)


def setup_id(setup, scan_time: str) -> str:
    stamp = scan_time.replace("-", "").replace(":", "").replace("T", "-")[:13]
    h = hashlib.sha1(json.dumps([setup["symbol"], setup["rule_version"], setup["as_of"], setup["entry"]["price"]]).encode()).hexdigest()[:6]
    return f"OPP-{stamp}-{setup['symbol']}-{setup['setup_type']}-{h}"


def record_scan(L: Log, scan_id: str, data: dict, source: str):
    return L.append("scan", scan_id, data, source)


def record_setup(L: Log, sid: str, data: dict, scan_id: str, source: str):
    return L.append("setup", sid, data, source, ref=scan_id)


def setups(L: Log) -> dict:
    return {r["id"]: r for r in L.load() if r["kind"] == "setup"}


def outcomes(L: Log) -> dict:
    """setup id -> its latest outcome record."""
    out = {}
    for r in L.load():
        if r["kind"] == "outcome":
            out[r["ref"]] = r
    return out


# ------------------------------------------------------------------------------------------------ outcome evaluation
def _first_touch(bar_intraday, levels, direction):
    """Order of first touch among named levels inside one session, from intraday bars. Returns the name or None."""
    for b in bar_intraday:
        hit = []
        for name, px, kind in levels:
            if kind == "up" and b["h"] >= px:
                hit.append(name)
            if kind == "down" and b["l"] <= px:
                hit.append(name)
        if len(hit) == 1:
            return hit[0]
        if len(hit) > 1:
            return None                                   # same 5-minute bar: still unknown
    return None


def evaluate(setup: dict, later_bars: list, cost_bp: float, intraday=None, final=True) -> dict:
    """Outcome of a swing/long setup from the daily bars AFTER its as_of date (oldest first, completed sessions).
    intraday: optional {date: [5-minute bars]} used only to order touches within one session.
    final=False marks an outcome still open (more bars may come)."""
    d = setup["direction"]
    sgn = 1 if d == "long" else -1
    e, s = setup["entry"]["price"], setup["stop"]["price"]
    t1 = setup["target1"]["price"]
    t2 = (setup.get("target2") or {}).get("price")
    exp_n, hold_n = setup["expiry"]["sessions"], setup["hold_sessions"]
    R = abs(e - s)
    up_ = (lambda px: "up") if sgn > 0 else (lambda px: "down")
    res = {"evaluated_at": now_utc(), "bars_used": len(later_bars), "from": later_bars[0]["d"] if later_bars else None,
           "to": later_bars[-1]["d"] if later_bars else None, "simulated": True, "cost_bp_round_trip": cost_bp,
           "triggered": False, "status": "PENDING", "failure_mode": None}
    fill = fill_day = None
    k0 = None
    for k, b in enumerate(later_bars[:exp_n]):
        touched = b["h"] >= e if sgn > 0 else b["l"] <= e
        if touched:
            gap = (b["o"] >= e) if sgn > 0 else (b["o"] <= e)
            fill = b["o"] if gap else e
            fill_day, k0 = b["d"], k
            break
    if fill is None:
        if len(later_bars) >= exp_n:
            res.update(status="EXPIRED", failure_mode="entry never triggered before expiry")
        return res
    res.update(triggered=True, fill_date=fill_day, fill_price=round(fill, 4), entry_slippage=round((fill - e) * sgn, 4))
    path = later_bars[k0:k0 + hold_n + 1]
    exit_px = exit_day = None
    t2_hit = False
    mfe = mae = 0.0
    for j, b in enumerate(path):
        fav = (b["h"] - fill) / R if sgn > 0 else (fill - b["l"]) / R
        adv = (b["l"] - fill) / R if sgn > 0 else (fill - b["h"]) / R
        mfe, mae = max(mfe, fav), min(mae, adv)
        stop_hit = b["l"] <= s if sgn > 0 else b["h"] >= s
        t1_hit = b["h"] >= t1 if sgn > 0 else b["l"] <= t1
        if j == 0:                                       # the trigger day: the entry happened somewhere inside the bar
            if stop_hit or t1_hit:
                levels = [("entry", e, up_(e)), ("stop", s, "down" if sgn > 0 else "up"), ("target1", t1, up_(t1))]
                order = None
                if intraday and b["d"] in intraday:
                    seq = []
                    for ib in intraday[b["d"]]:
                        for name, px, kind in levels:
                            if name not in seq and ((kind == "up" and ib["h"] >= px) or (kind == "down" and ib["l"] <= px)):
                                seq.append(name)
                    order = seq
                if order is None or len(order) < 2:
                    res.update(status="AMBIGUOUS", failure_mode="entry and an exit level touched in the same daily bar; order unknown",
                               ambiguous_date=b["d"])
                    return res
                after = order[order.index("entry") + 1:] if "entry" in order else []
                if after and after[0] == "stop":
                    exit_px, exit_day, kind = s, b["d"], "STOPPED"
                elif after and after[0] == "target1":
                    exit_px, exit_day, kind = t1, b["d"], "TARGET 1"
                if exit_px is not None:
                    break
            continue
        gap_stop = (b["o"] <= s) if sgn > 0 else (b["o"] >= s)
        gap_t1 = (b["o"] >= t1) if sgn > 0 else (b["o"] <= t1)
        if gap_stop:
            exit_px, exit_day, kind = b["o"], b["d"], "STOPPED (gap)"
            break
        if gap_t1:
            exit_px, exit_day, kind = b["o"], b["d"], "TARGET 1 (gap)"
            break
        if stop_hit and t1_hit:
            first = None
            if intraday and b["d"] in intraday:
                first = _first_touch(intraday[b["d"]], [("stop", s, "down" if sgn > 0 else "up"), ("target1", t1, up_(t1))], d)
            if first is None:
                res.update(status="AMBIGUOUS", failure_mode="stop and target 1 touched in the same daily bar; order unknown", ambiguous_date=b["d"])
                return res
            exit_px, exit_day, kind = (s, b["d"], "STOPPED") if first == "stop" else (t1, b["d"], "TARGET 1")
            break
        if stop_hit:
            exit_px, exit_day, kind = s, b["d"], "STOPPED"
            break
        if t1_hit:
            exit_px, exit_day, kind = t1, b["d"], "TARGET 1"
            break
    if exit_px is None:
        if len(path) >= hold_n + 1:
            last = path[-1]
            exit_px, exit_day, kind = last["c"], last["d"], "TIME EXIT"
        else:
            res.update(status="OPEN", mfe_r=round(mfe, 3), mae_r=round(mae, 3))
            return res
    if kind.startswith("TARGET 1") and t2 is not None:
        days = [b["d"] for b in later_bars]
        rest = later_bars[days.index(exit_day) + 1:]
        for b in rest:
            if (b["l"] <= s) if sgn > 0 else (b["h"] >= s):
                break
            if (b["h"] >= t2) if sgn > 0 else (b["l"] <= t2):
                t2_hit = True
                break
    gross_r = (exit_px - fill) * sgn / R
    cost_r = (fill * cost_bp / 1e4) / R
    net_r = gross_r - cost_r
    held = [b["d"] for b in path].index(exit_day) if exit_day in [b["d"] for b in path] else None
    fm = None
    if kind.startswith("STOPPED"):
        fm = "gap through the stop" if "gap" in kind else ("stopped on the entry day or the next" if held is not None and held <= 1 else "stopped")
    elif kind == "TIME EXIT":
        fm = "time exit at a loss" if net_r < 0 else None
    res.update(status=kind, exit_date=exit_day, exit_price=round(exit_px, 4), sessions_held=held, gross_r=round(gross_r, 3),
               cost_r=round(cost_r, 3), net_r=round(net_r, 3), target2_reached_later=t2_hit, failure_mode=fm,
               mfe_r=round(mfe, 3), mae_r=round(mae, 3))
    return res


def decision_audit(setup: dict) -> dict:
    """Did the setup follow its own rule when it was made? Every recorded condition must have been true."""
    bad = [k for k, v in (setup.get("conditions") or {}).items() if v is not True]
    return {"followed_rule": not bad, "violations": bad}


def calibration(pairs: list, min_n: int = 30) -> dict:
    """pairs: (forecast probability of target 1 before the stop, outcome 1/0). Brier score vs the base rate."""
    if len(pairs) < min_n:
        return {"n": len(pairs), "verdict": f"fewer than {min_n} resolved forecasts: no calibration verdict"}
    base = sum(o for _, o in pairs) / len(pairs)
    b = sum((p - o) ** 2 for p, o in pairs) / len(pairs)
    b0 = sum((base - o) ** 2 for _, o in pairs) / len(pairs)
    return {"n": len(pairs), "brier": round(b, 4), "brier_base_rate": round(b0, 4), "verdict": "better than the base rate" if b < b0 else "not better than the base rate"}


def evaluate_day(setup: dict, bars: list, cost_bp: float) -> dict:
    """Outcome of an intraday setup from that session's completed 5-minute bars after the signal bar (oldest first).
    Trigger within the expiry (3 bars); exits: stop or target 1 (both inside one 5-minute bar = AMBIGUOUS), else flat at the
    15:55 bar's open."""
    d = setup["direction"]
    sgn = 1 if d == "long" else -1
    e, s, t1 = setup["entry"]["price"], setup["stop"]["price"], setup["target1"]["price"]
    R = abs(e - s)
    sig = setup["as_of"][-5:]
    after = [b for b in bars if b["hm"] > sig]
    res = {"evaluated_at": now_utc(), "simulated": True, "cost_bp_round_trip": cost_bp, "triggered": False, "status": "PENDING", "failure_mode": None}
    if setup["setup_type"] == "orb_pair":
        k0, fill = 0, e                                   # the bot's rule enters at the confirming close
    else:
        k0 = next((k for k, b in enumerate(after[:3]) if (b["h"] >= e if sgn > 0 else b["l"] <= e)), None)
        if k0 is None:
            if len(after) >= 3:
                res.update(status="EXPIRED", failure_mode="entry never triggered before expiry")
            return res
        b = after[k0]
        fill = b["o"] if ((b["o"] >= e) if sgn > 0 else (b["o"] <= e)) else e
    res.update(triggered=True, fill_price=round(fill, 4), fill_time=after[k0]["hm"] if after else sig)
    for k, b in enumerate(after[k0:]):
        if b["hm"] >= "15:55":
            exit_px, kind = b["o"], "FLAT 15:55"
            break
        st = b["l"] <= s if sgn > 0 else b["h"] >= s
        tg = b["h"] >= t1 if sgn > 0 else b["l"] <= t1
        if st and tg:
            res.update(status="AMBIGUOUS", failure_mode="stop and target 1 inside one 5-minute bar; order unknown")
            return res
        if k == 0 and setup["setup_type"] != "orb_pair" and (st or tg):
            res.update(status="AMBIGUOUS", failure_mode="entry and an exit inside the trigger bar; order unknown")
            return res
        if st:
            exit_px, kind = s, "STOPPED"
            break
        if tg:
            exit_px, kind = t1, "TARGET 1"
            break
    else:
        res["status"] = "OPEN"
        return res
    gross = (exit_px - fill) * sgn / R
    cost = fill * cost_bp / 1e4 / R
    res.update(status=kind, exit_price=round(exit_px, 4), gross_r=round(gross, 3), cost_r=round(cost, 3), net_r=round(gross - cost, 3),
               failure_mode="stopped" if kind == "STOPPED" else ("flat at a loss" if kind.startswith("FLAT") and gross - cost < 0 else None))
    return res
