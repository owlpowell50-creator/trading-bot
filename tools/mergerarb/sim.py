"""The daily simulation of the merger-arbitrage rules (rules.py). Pure standard library; no orders, no broker.

Input: a calendar of trading days, the cash ETF's daily returns, and one PANEL per deal, aligned to the calendar:
  {"id", "kind": "cash" | "hedged", "signal_i": index of the first-deal-filing day,
   "i0": first calendar index of the deal's arrays, "close": [raw close or None], "ret": [total return of that day or
   None], "dvol": [dollar volume or None], "acq_ret": [...] (hedged only), "acq_close": [...] (hedged only),
   "cash": cash per share (0 for pure stock), "ratio": exchange ratio (hedged only), "unaffected": close 5 days before
   the announcement, "exp_close_i": calendar index of the expected close or None, "term_i": index of the termination
   8-K day or None, "last_i": index of the target's last bar (its delisting when it was acquired), "equity_value",
   "flags": first-filing flags, "outcome": the dataset's outcome status (REPORTING ONLY: the rules never read it)}
Timing: a decision at day i's close uses data up to day i and earns from day i+1 (as tools/loop/backtest.py).
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional

from . import rules as R


def _at(p: dict, key: str, i: int):
    j = i - p["i0"]
    arr = p.get(key) or []
    return arr[j] if 0 <= j < len(arr) else None


def adv20(p: dict, i: int) -> Optional[float]:
    """Average dollar volume of the 20 trading days BEFORE day i (day i itself excluded)."""
    xs = [_at(p, "dvol", k) for k in range(i - 20, i)]
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if len(xs) >= 10 else None


def spread_at(p: dict, i: int) -> Optional[float]:
    c = _at(p, "close", i)
    if not c:
        return None
    if p["kind"] == "hedged":
        a = _at(p, "acq_close", i)
        if not a:
            return None
        return (p["ratio"] * a + (p.get("cash") or 0.0)) / c - 1
    return p["cash"] / c - 1


def qualifies(p: dict, i: int, prm: dict, days: List[str]) -> (bool, str, dict):
    """(ok, reason, facts) for entering deal p at the close of day i. Uses data up to day i only."""
    c = _at(p, "close", i)
    if c is None:
        return False, "no price", {}
    if p["kind"] == "cash":
        lo, hi = R.SYMBOL_BAND
        if not (lo <= c / p["cash"] <= hi):
            return False, "symbol/price check failed", {}
    s = spread_at(p, i)
    if s is None:
        return False, "no spread", {}
    if prm.get("universe"):   # the unfiltered baseline: every price-checked deal, entered on the first day after its filing
        days_left = (p["exp_close_i"] - i) * 365 / 252 if p.get("exp_close_i") is not None else R.DEFAULT_DAYS
        return True, "ok", {"spread": s, "annualised": R.annualised(s, days_left), "adv": adv20(p, i)}
    if c < R.MIN_PRICE:
        return False, "price below $5", {}
    adv = adv20(p, i)
    if adv is None or adv < prm["min_adv"]:
        return False, "too illiquid", {}
    if p.get("equity_value") is not None and p["equity_value"] < R.MIN_EQUITY_VALUE:
        return False, "too small", {}
    if s < prm["min_spread"]:
        return False, "spread too small", {"spread": s}
    if s > prm["max_spread"]:
        return False, "spread too wide", {"spread": s}
    days_left = (p["exp_close_i"] - i) * 365 / 252 if p.get("exp_close_i") is not None else R.DEFAULT_DAYS
    ann = R.annualised(s, days_left)
    if ann < R.MIN_ANNUALISED:
        return False, "annualised spread below 4%", {"spread": s, "annualised": ann}
    if prm["reg"] == "exclude_high" and R.regulatory_high(p.get("flags")):
        return False, "high regulatory risk", {"spread": s}
    return True, "ok", {"spread": s, "annualised": ann, "adv": adv}


def exit_index(p: dict, entry_i: int, n_days: int) -> (int, str):
    """The day the position is closed (at that day's close) and why. Known in advance only as a RULE: the termination
    day and the last bar are events the strategy reacts to when they happen."""
    cands = []
    if p.get("term_i") is not None and p["term_i"] >= entry_i:
        cands.append((p["term_i"] + 1, "termination"))
    if p.get("exp_close_i") is not None:
        cands.append((p["exp_close_i"] + int(R.TIME_STOP_DAYS * 252 / 365), "time stop"))
    else:
        cands.append((entry_i + int(R.TIME_STOP_NO_DATE * 252 / 365), "time stop"))
    if p.get("last_i") is not None:
        cands.append((p["last_i"], "last trading day"))
    cands.append((n_days - 1, "data end"))
    i, why = min(cands)
    return max(i, entry_i), why


def simulate(days: List[str], cash_ret: List[Optional[float]], panels: List[dict], prm: dict, max_trade_risk: float,
             max_gross: float = 1.0, cost_bps: float = R.COST_BPS, start: Optional[str] = None) -> dict:
    """{"dates", "returns" (net), "costs", "exposure", "trades": [...], "skipped": {reason: n}}, for days[1:]."""
    n = len(days)
    by_signal: Dict[int, List[dict]] = {}
    for p in panels:
        by_signal.setdefault(p["signal_i"], []).append(p)
    watch: List[dict] = []
    pos: Dict[str, dict] = {}         # id -> {"w", "w_short", "entry_i", "exit_i", "why", ...}
    trades, skipped = [], {}
    out_d, out_r, out_c, out_x = [], [], [], []
    c_side = cost_bps / 1e4
    for i in range(n - 1):
        cost = 0.0
        # 1. exits at day i's close
        for pid in list(pos):
            q = pos[pid]
            if i >= q["exit_i"]:
                paid = 0.0 if q["why"] == "last trading day" else c_side * (q["w"] + q.get("w_short", 0.0))
                cost += paid
                q["value_mult"] *= 1 - (paid / q["w"] if q["w"] > 0 else 0)
                trades.append({"id": pid, "entry": days[q["entry_i"]], "exit": days[i], "exit_reason": q["why"],
                               "weight": q["w0"], "spread": q["spread"], "annualised": q["annualised"],
                               "return": q["value_mult"] - 1, "days_held": i - q["entry_i"], "outcome": q["outcome"]})
                del pos[pid]
        # 2. entries at day i's close
        if start is None or days[i] >= start:
            watch += by_signal.get(i, [])
        keep = []
        for p in watch:
            if p["id"] in pos or p.get("_done"):
                continue
            if i <= p["signal_i"]:
                keep.append(p)
                continue
            if i > p["signal_i"] + R.ENTRY_WINDOW:
                skipped[p.get("_last_reason", "never qualified")] = skipped.get(p.get("_last_reason", "never qualified"), 0) + 1
                continue
            ok, why, facts = qualifies(p, i, prm, days)
            if not ok:
                p["_last_reason"] = why
                keep.append(p)
                continue
            w = R.weight(_at(p, "close", i), p.get("unaffected"), max_trade_risk)
            gross = sum(q["w"] + q.get("w_short", 0.0) for q in pos.values())
            ws = w if p["kind"] == "hedged" else 0.0
            if gross + w + ws > max_gross + 1e-12:
                p["_last_reason"] = "no room under the 100% limit"
                keep.append(p)
                continue
            ex_i, ex_why = exit_index(p, i, n)
            if ex_i <= i:
                p["_last_reason"] = "already at exit"
                continue
            cost += c_side * (w + ws)
            pos[p["id"]] = {"w": w, "w0": w, "w_short": ws, "entry_i": i, "exit_i": ex_i, "why": ex_why,
                            "spread": facts["spread"], "annualised": facts["annualised"], "outcome": p.get("outcome"),
                            "panel": p, "value_mult": 1 - c_side * (w + ws) / w}
        watch = keep
        # 3. earn day i+1
        inv = sum(q["w"] for q in pos.values())
        rc = cash_ret[i + 1] or 0.0
        r = max(0.0, 1.0 - inv) * rc
        for pid, q in pos.items():
            p = q["panel"]
            rt = _at(p, "ret", i + 1)
            rt = 0.0 if rt is None else rt
            leg = q["w"] * rt
            if p["kind"] == "hedged":
                ra = _at(p, "acq_ret", i + 1)
                ra = 0.0 if ra is None else ra
                leg -= q["w_short"] * ra + q["w_short"] * R.BORROW_BPS_YEAR / 1e4 / 252
                # the short is collateralised by the cash it raised: that cash earns the T-bill rate
                leg += q["w_short"] * rc
                q["w_short"] *= 1 + ra
            q["value_mult"] *= 1 + (leg / q["w"] if q["w"] > 0 else 0.0)
            r += leg
            q["w"] *= 1 + rt
        tot = 1 + r - cost
        for q in pos.values():
            q["w"] /= tot
            q["w_short"] = q.get("w_short", 0.0) / tot
        out_d.append(days[i + 1])
        out_r.append(r - cost)
        out_c.append(cost)
        out_x.append(inv)
    for pid, q in pos.items():
        trades.append({"id": pid, "entry": days[q["entry_i"]], "exit": None, "exit_reason": "open at data end",
                       "weight": q["w0"], "spread": q["spread"], "annualised": q["annualised"],
                       "return": q["value_mult"] - 1, "days_held": n - 1 - q["entry_i"], "outcome": q["outcome"]})
    return {"dates": out_d, "returns": out_r, "costs": out_c, "exposure": out_x, "trades": trades, "skipped": skipped}


def deal_stats(trades: List[dict]) -> dict:
    """What the owner asked for: spread, annualised return, break rate and the loss on broken deals (per trade)."""
    def mean(xs):
        xs = [x for x in xs if x is not None]
        return sum(xs) / len(xs) if xs else None

    def med(xs):
        xs = sorted(x for x in xs if x is not None)
        return xs[len(xs) // 2] if xs else None
    done = [t for t in trades if t["exit"] is not None]
    comp = [t for t in done if t["exit_reason"] == "last trading day"]
    brk = [t for t in done if t["exit_reason"] == "termination"]
    stop = [t for t in done if t["exit_reason"] == "time stop"]
    ann = []
    for t in done:
        if t["days_held"] > 0 and t["return"] > -1:
            ann.append((1 + t["return"]) ** (252 / max(t["days_held"], 5)) - 1)
    return {
        "trades": len(trades), "closed": len(done), "completed": len(comp), "terminated": len(brk), "time_stopped": len(stop),
        "break_rate": (len(brk) + len([t for t in stop if t["return"] < 0])) / len(done) if done else None,
        "mean_entry_spread": mean(t["spread"] for t in trades), "median_entry_spread": med(t["spread"] for t in trades),
        "mean_entry_annualised": mean(t["annualised"] for t in trades),
        "mean_return_completed": mean(t["return"] for t in comp), "mean_return_terminated": mean(t["return"] for t in brk),
        "worst_return": min((t["return"] for t in done), default=None),
        "mean_return_time_stopped": mean(t["return"] for t in stop),
        "loss_to_gain_ratio": (abs(mean(t["return"] for t in brk)) / mean(t["return"] for t in comp))
        if brk and comp and mean(t["return"] for t in comp) else None,
        "mean_days_held": mean(t["days_held"] for t in done),
        "mean_trade_annualised": mean(ann), "median_trade_annualised": med(ann),
        "win_rate": (sum(1 for t in done if t["return"] > 0) / len(done)) if done else None,
    }


def track_stats(r: List[float]) -> dict:
    n = len(r)
    if n < 2:
        return {"cagr": None, "sharpe": None, "worst_fall": None, "vol": None}
    eq, peak, dd = 1.0, 1.0, 0.0
    for x in r:
        eq *= 1 + x
        peak = max(peak, eq)
        dd = min(dd, eq / peak - 1)
    m = sum(r) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in r) / (n - 1))
    return {"cagr": eq ** (252 / n) - 1, "sharpe": (m / sd * math.sqrt(252)) if sd > 0 else None, "worst_fall": dd,
            "vol": sd * math.sqrt(252)}
