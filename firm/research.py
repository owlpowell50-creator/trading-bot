"""Continuous strategy testing: a small family of classic trend / momentum rules, registered before it runs.

Why a small family: the repo's registries already hold over 243,000 trials, and the deflated-Sharpe bar punishes
every extra variant. So the firm tests four well-known rules with their textbook settings, no tuning, and records
the family (with a hash of the rule text) in state/firm/registry.jsonl before the first test. Changing a rule
means a new family entry, and the trial count goes up.

Data: data/history.csv (adjusted closes, the repo's own Yahoo download). Monthly decisions at month-end closes,
held to the next month-end, 5 bps cost per unit of turnover. Start 2008-01 (first month every ETF exists).

Gates (all must pass; the same 0.95 bar as FB40):
  out-of-sample Sharpe >= 0.3 on the last 30% of months, deflated Sharpe >= 0.95 at the family's trial count,
  worst drawdown <= 25%, at least 10 position changes.
"""
from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from statistics import NormalDist
from typing import Dict, List, Optional, Tuple

from .paths import FIRM_STATE

N = NormalDist()
COST = 0.0005
UNIVERSE = ["SPY", "QQQ", "EFA", "GLD", "TLT", "IEF", "DBC", "VNQ", "BIL"]
START = "2008-01"
GATES = {"oos_sharpe": 0.3, "deflated_sharpe": 0.95, "max_drawdown": 0.25, "min_changes": 10}
REGISTRY = FIRM_STATE / "registry.jsonl"

FAMILY = {
    "F1-faber-10m": "Hold SPY when its month-end close is above its 10-month average, else BIL (Faber 2007).",
    "F2-dual-momentum": "12-month return: the better of SPY and EFA if it beats BIL, else IEF (Antonacci, Dual Momentum).",
    "F3-rotation-top3": "Top 3 of SPY QQQ EFA GLD TLT DBC VNQ by 12-1 month momentum, equal weight; a pick below its 10-month average is replaced by BIL.",
    "F4-monthly-breakout": "Buy SPY on a month-end close at a 12-month high; exit to BIL on a close at a 6-month low (Donchian / Turtle logic on monthly bars).",
}
FAMILY_ID = "QF-FAMILY-1"
# Repository-wide trial count, Claude Code session log 8 Dec 2026 (research index, branch claude-code/research-index).
# The owner has not yet decided which count is the bar of record (decision pending); until he does the firm applies
# the stricter one, so the gate uses REPO_WIDE_TRIALS and also reports the family-count result.
REPO_WIDE_TRIALS = 243884


# ------------------------------------------------------------------ data
def monthly(hist: Dict[str, Dict[str, tuple]]) -> Tuple[List[str], Dict[str, List[Optional[float]]]]:
    """Month-end dates (SPY calendar) and each symbol's adjusted close on them."""
    spy = sorted(hist["SPY"])
    ends = [d for i, d in enumerate(spy) if i + 1 == len(spy) or spy[i + 1][:7] != d[:7]]
    px = {}
    for s in UNIVERSE:
        h = hist.get(s, {})
        px[s] = [h[d][2] if d in h else None for d in ends]
    return ends, px


def _ret(p, i, n):
    a, b = (p[i - n] if i - n >= 0 else None), p[i]
    return None if a in (None, 0) or b is None else b / a - 1


def _sma(p, i, n):
    xs = p[max(0, i - n + 1): i + 1]
    return None if len(xs) < n or any(x is None for x in xs) else sum(xs) / n


# ------------------------------------------------------------------ the family
def weights(name: str, px: Dict[str, list], i: int, prev: Dict[str, float]) -> Dict[str, float]:
    if name == "F1-faber-10m":
        s = _sma(px["SPY"], i, 10)
        return {"SPY": 1.0} if s and px["SPY"][i] > s else {"BIL": 1.0}
    if name == "F2-dual-momentum":
        r = {k: _ret(px[k], i, 12) for k in ("SPY", "EFA", "BIL")}
        if None in r.values():
            return {"BIL": 1.0}
        best = "SPY" if r["SPY"] >= r["EFA"] else "EFA"
        return {best: 1.0} if r[best] > r["BIL"] else {"IEF": 1.0}
    if name == "F3-rotation-top3":
        pool = ["SPY", "QQQ", "EFA", "GLD", "TLT", "DBC", "VNQ"]
        mom = {}
        for k in pool:
            a = px[k][i - 12] if i >= 12 else None
            b = px[k][i - 1] if i >= 1 else None
            if a and b:
                mom[k] = b / a - 1
        top = sorted(mom, key=mom.get, reverse=True)[:3]
        if len(top) < 3:
            return {"BIL": 1.0}
        w: Dict[str, float] = {}
        for k in top:
            s = _sma(px[k], i, 10)
            dest = k if s and px[k][i] > s else "BIL"
            w[dest] = w.get(dest, 0) + 1 / 3
        return w
    if name == "F4-monthly-breakout":
        p = px["SPY"]
        if i < 12 or any(x is None for x in p[i - 12:i + 1]):
            return {"BIL": 1.0}
        if p[i] >= max(p[i - 12:i + 1]):
            return {"SPY": 1.0}
        if p[i] <= min(p[i - 6:i + 1]):
            return {"BIL": 1.0}
        return dict(prev) or {"BIL": 1.0}
    if name == "SPY-buy-hold":
        return {"SPY": 1.0}
    raise KeyError(name)


def simulate(name: str, ends: List[str], px: Dict[str, list]) -> dict:
    rets, dates, changes, prev = [], [], 0, {}
    first = next(i for i, d in enumerate(ends) if d[:7] >= START)
    for i in range(first, len(ends) - 1):
        w = weights(name, px, i, prev)
        turn = sum(abs(w.get(k, 0) - prev.get(k, 0)) for k in set(w) | set(prev))
        if prev and turn > 1e-9:
            changes += 1
        r = 0.0
        for k, wk in w.items():
            a, b = px[k][i], px[k][i + 1]
            r += wk * ((b / a - 1) if a and b else 0.0)
        r -= COST * turn
        rets.append(r)
        dates.append(ends[i + 1])
        prev = w
    return {"name": name, "dates": dates, "rets": rets, "changes": changes, "last_weights": prev}


# ------------------------------------------------------------------ statistics
def _moments(x: List[float]):
    n = len(x)
    m = sum(x) / n
    v = sum((a - m) ** 2 for a in x) / (n - 1)
    sd = math.sqrt(v) if v > 0 else 0.0
    if sd == 0:
        return m, 0.0, 0.0, 3.0
    sk = sum(((a - m) / sd) ** 3 for a in x) / n
    ku = sum(((a - m) / sd) ** 4 for a in x) / n
    return m, sd, sk, ku


def sharpe(x: List[float], rf: Optional[List[float]] = None) -> float:
    ex = [a - (rf[i] if rf else 0.0) for i, a in enumerate(x)]
    m, sd, _, _ = _moments(ex)
    return m / sd if sd else 0.0


def max_drawdown(x: List[float]) -> float:
    eq = pk = 1.0
    dd = 0.0
    for r in x:
        eq *= 1 + r
        pk = max(pk, eq)
        dd = min(dd, eq / pk - 1)
    return -dd


def deflated_sharpe(x: List[float], trial_srs: List[float], rf: Optional[List[float]] = None,
                    n_trials: Optional[int] = None) -> float:
    """Bailey & Lopez de Prado (2014): probability the true Sharpe beats the best of N trials by luck. Per-period units."""
    ex = [a - (rf[i] if rf else 0.0) for i, a in enumerate(x)]
    m, sd, sk, ku = _moments(ex)
    sr = m / sd if sd else 0.0
    n = max(2, n_trials or len(trial_srs))
    var = _moments(trial_srs)[1] ** 2 if len(trial_srs) > 1 else 0.0
    g = 0.5772156649
    sr0 = math.sqrt(var) * ((1 - g) * N.inv_cdf(1 - 1 / n) + g * N.inv_cdf(1 - 1 / (n * math.e)))
    t = len(ex)
    den = math.sqrt(max(1e-12, 1 - sk * sr + (ku - 1) / 4 * sr * sr))
    return N.cdf((sr - sr0) * math.sqrt(t - 1) / den)


# ------------------------------------------------------------------ registry and run
def _register(path=REGISTRY) -> dict:
    text = json.dumps(FAMILY, sort_keys=True) + json.dumps(GATES, sort_keys=True) + START
    h = hashlib.sha256(text.encode()).hexdigest()
    old = [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []
    for e in old:
        if e["family"] == FAMILY_ID:
            if e["hash"] != h:
                raise RuntimeError(f"{FAMILY_ID} changed after registration: register a new family id instead")
            return e
    e = {"family": FAMILY_ID, "registered": datetime.now(timezone.utc).isoformat(timespec="seconds"),
         "rules": FAMILY, "gates": GATES, "start": START, "trials": len(FAMILY), "hash": h}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(e, sort_keys=True) + "\n")
    return e


def run(hist=None, register: bool = True) -> dict:
    if hist is None:
        from bot import data
        hist = data.load_history()
    reg = _register() if register else {"family": FAMILY_ID, "trials": len(FAMILY)}
    ends, px = monthly(hist)
    sims = {k: simulate(k, ends, px) for k in list(FAMILY) + ["SPY-buy-hold"]}
    cash = sims["SPY-buy-hold"]  # placeholder for alignment
    bil = simulate_cash(ends, px, cash["dates"])
    srs = [sharpe(sims[k]["rets"], bil) for k in FAMILY]
    out = {}
    for k, s in sims.items():
        r = s["rets"]
        cut = int(len(r) * 0.7)
        yrs = len(r) / 12
        eq = 1.0
        for a in r:
            eq *= 1 + a
        res = {"months": len(r), "from": s["dates"][0], "to": s["dates"][-1],
               "cagr": eq ** (1 / yrs) - 1, "sharpe_ann": sharpe(r, bil) * math.sqrt(12),
               "oos_sharpe_ann": sharpe(r[cut:], bil[cut:]) * math.sqrt(12), "max_drawdown": max_drawdown(r),
               "changes": s["changes"], "last_weights": s["last_weights"]}
        if k in FAMILY:
            res["deflated_sharpe_family"] = deflated_sharpe(r, srs, bil)
            res["deflated_sharpe"] = deflated_sharpe(r, srs, bil, n_trials=REPO_WIDE_TRIALS + len(FAMILY))
            fails = []
            if res["oos_sharpe_ann"] < GATES["oos_sharpe"]:
                fails.append("oos_sharpe")
            if res["deflated_sharpe"] < GATES["deflated_sharpe"]:
                fails.append("deflated_sharpe")
            if res["max_drawdown"] > GATES["max_drawdown"]:
                fails.append("max_drawdown")
            if res["changes"] < GATES["min_changes"]:
                fails.append("min_changes")
            res["gate"] = "PASS" if not fails else "FAIL: " + ", ".join(fails)
            res["rule"] = FAMILY[k]
        out[k] = res
    passed = [k for k in FAMILY if out[k]["gate"] == "PASS"]
    lead = max(FAMILY, key=lambda k: (out[k]["deflated_sharpe"], out[k]["deflated_sharpe_family"]))
    return {"family": reg["family"], "trials": reg["trials"], "trials_of_record": REPO_WIDE_TRIALS + len(FAMILY), "data_through": ends[-1], "results": out,
            "passed": passed, "lead": lead}


def simulate_cash(ends, px, dates) -> List[float]:
    idx = {d: i for i, d in enumerate(ends)}
    out = []
    for d in dates:
        i = idx[d]
        a, b = px["BIL"][i - 1], px["BIL"][i]
        out.append((b / a - 1) if a and b else 0.0)
    return out


def daily_book(name: str, hist, start: str) -> List[Tuple[str, float]]:
    """The strategy's forward paper book: $100,000 on `start`, weights set at each month-end close, marked daily."""
    ends, px = monthly(hist)
    spy_days = sorted(d for d in hist["SPY"] if d >= start)
    if not spy_days:
        return []
    wmap, prev = {}, {}
    for i, d in enumerate(ends):
        prev = weights(name, px, i, prev)
        wmap[d] = prev
    def w_on(day):
        past = [d for d in ends if d < day]
        return wmap[past[-1]] if past else {"BIL": 1.0}
    eq, path = 100000.0, [(spy_days[0], 100000.0)]
    for a, b in zip(spy_days, spy_days[1:]):
        w = w_on(b)
        r = 0.0
        for k, wk in w.items():
            h = hist.get(k, {})
            if a in h and b in h and h[a][2]:
                r += wk * (h[b][2] / h[a][2] - 1)
        eq *= 1 + r
        path.append((b, eq))
    return path
