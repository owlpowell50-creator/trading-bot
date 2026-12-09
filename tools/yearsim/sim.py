"""
sim.py - replay the long-term model (CORE, the paper bot's core@v1) and the comparison strategies over one year.

Point in time: bot.backtest.run computes each month-end target from closes up to that day and trades at the next close.
`pit_check` rebuilds every signal on a series CUT at the signal day and demands the same weights (no look-ahead).
"""
from __future__ import annotations

import math
from statistics import mean, pstdev
from typing import Dict, List, Optional

from bot import backtest as bt
from bot import data
from bot import strategies as st

START = "2025-12-09"
WARMUP = "2025-09-01"          # the bot "as it stood" on START: its holdings come from the rebalances before it
HALT_LONG_TERM = 0.25          # bot/config.py max_drawdown_halt (long-term account)
KILL_DD = 0.08                 # bot/killswitch.py MAX_DRAWDOWN (day-trading account): shown for scope only
KILL_DAY = 0.02                # bot/killswitch.py MAX_DAILY_LOSS


def cut(s: data.Series, i: int) -> data.Series:
    """The series as it was known at the close of day i."""
    return data.Series(s.dates[: i + 1], {a: lv[: i + 1] for a, lv in s.levels.items()}, dict(s.first_valid),
                       {a: lv[: i + 1] for a, lv in s.price_levels.items()})


def rebase(r: bt.Result, start: str, end: Optional[str] = None):
    ix = [k for k, d in enumerate(r.dates) if d >= start and (end is None or d <= end)]
    e0 = r.equity[ix[0]]
    return [r.dates[k] for k in ix], [r.equity[k] / e0 for k in ix]


def max_dd(eq: List[float]):
    pk, m, at = eq[0], 0.0, 0
    for k, x in enumerate(eq):
        pk = max(pk, x)
        if x / pk - 1 < m:
            m, at = x / pk - 1, k
    return m, at


def stats(dates, eq, spy_eq, cash_eq) -> dict:
    r = [eq[k] / eq[k - 1] - 1 for k in range(1, len(eq))]
    rs = [spy_eq[k] / spy_eq[k - 1] - 1 for k in range(1, len(spy_eq))]
    rc = [cash_eq[k] / cash_eq[k - 1] - 1 for k in range(1, len(cash_eq))]
    ex = [a - c for a, c in zip(r, rc)]
    vol = pstdev(r) * math.sqrt(252) if len(r) > 1 else 0.0
    sharpe = (mean(ex) / pstdev(ex) * math.sqrt(252)) if len(ex) > 1 and pstdev(ex) > 0 else 0.0
    ms = mean(rs)
    cov = sum((a - mean(r)) * (b - ms) for a, b in zip(r, rs)) / len(r)
    var = sum((b - ms) ** 2 for b in rs) / len(rs)
    dd, at = max_dd(eq)
    pk, first8, first25 = eq[0], None, None
    for d, x in zip(dates, eq):
        pk = max(pk, x)
        if first8 is None and x / pk - 1 <= -KILL_DD:
            first8 = d
        if first25 is None and x / pk - 1 <= -HALT_LONG_TERM:
            first25 = d
    return {"total_return": eq[-1] - 1, "vol": vol, "sharpe": sharpe, "beta": cov / var if var else None,
            "max_dd": dd, "max_dd_date": dates[at], "worst_day": min(r) if r else 0.0,
            "days_loss_over_2pct": sum(1 for x in r if x <= -KILL_DAY),
            "first_8pct_dd": first8, "first_25pct_dd": first25, "days": len(r)}


def drift_return(s: data.Series, w: Dict[str, float], i: int, j: int) -> float:
    """Return of weights w bought at close i and left alone until close j."""
    tot = 0.0
    for a, x in w.items():
        lv = s.levels[a]
        if lv[i] and lv[j]:
            tot += x * (lv[j] / lv[i] - 1)
    return tot


def run_strategy(s, strat, cost_bps, band, start=START, end=None):
    r = bt.run(s, strat, start=WARMUP, end=end, cost_bps=cost_bps, band=band, capital=1.0)
    return r


def decisions(s: data.Series, strat: st.Core, r: bt.Result, cost_bps: float, start=START) -> List[dict]:
    """One record per rebalance the model made inside the window, scored afterwards."""
    me = st.MonthEnds(s)
    log = r.weights_log
    out = []
    risky = list(strat.risky)
    end_i = len(s.dates) - 1
    for k, (d, w) in enumerate(log):
        if d < start:
            continue
        i = s.idx[d]
        sig_i = i - 1                                              # signal on the previous close (a month-end)
        nxt = log[k + 1][0] if k + 1 < len(log) else s.dates[end_i]
        j = s.idx[nxt]
        prev = log[k - 1][1] if k > 0 else {"CASH": 1.0}
        sc = strat.scores(s, me, sig_i) or {}
        turn = sum(abs(w.get(a, 0) - prev.get(a, 0)) for a in set(w) | set(prev))
        cost = turn * cost_bps / 10000.0
        r_new = drift_return(s, w, i, j)
        r_old = drift_return(s, prev, i, j)
        r_spy = s.levels["US"][j] / s.levels["US"][i] - 1
        realized = {a: s.levels[a][j] / s.levels[a][i] - 1 for a in risky + ["CASH"] if s.levels[a][i] and s.levels[a][j]}
        ranked = sorted(((a, v) for a, v in realized.items() if a != "CASH"), key=lambda kv: -kv[1])
        top3 = [a for a, _ in ranked[:3]]
        picks = [a for a, x in sorted(w.items(), key=lambda kv: (-kv[1], kv[0])) if a != "CASH" and x > 0.005]
        out.append({
            "date": d, "signal_date": s.dates[sig_i], "until": nxt, "sessions": j - i,
            "weights": {a: round(x, 4) for a, x in sorted(w.items(), key=lambda kv: -kv[1])},
            "previous": {a: round(x, 4) for a, x in sorted(prev.items(), key=lambda kv: -kv[1])},
            "scores": {a: round(v, 4) for a, v in sorted(sc.items(), key=lambda kv: -kv[1])},
            "turnover": round(turn, 4), "cost": round(cost, 5),
            "ret_model": round(r_new - cost, 5), "ret_if_no_trade": round(r_old, 5), "ret_spy": round(r_spy, 5),
            "trade_value": round(r_new - cost - r_old, 5), "excess_vs_spy": round(r_new - cost - r_spy, 5),
            "realized": {a: round(v, 4) for a, v in ranked}, "best_asset": ranked[0][0] if ranked else None,
            "picks": picks, "picks_in_realized_top3": [a for a in picks if a in top3],
            "cash_weight": round(w.get("CASH", 0.0), 4),
        })
    return out


def pit_check(s: data.Series, strat: st.Strategy, decs: List[dict]) -> dict:
    """Recompute every signal from a series cut at the signal day; the weights must match the full-series replay."""
    bad = []
    for dcs in decs:
        i = s.idx[dcs["signal_date"]]
        sc = cut(s, i)
        nxt_day = s.dates[i + 1] if i + 1 < len(s.dates) else None
        tgt = strat.target(sc, st.MonthEnds(sc, today=nxt_day), i)
        full = strat.target(s, st.MonthEnds(s), i)
        if tgt is None or full is None or any(abs(tgt.get(a, 0) - full.get(a, 0)) > 1e-9 for a in set(tgt) | set(full)):
            bad.append(dcs["signal_date"])
    return {"checked": len(decs), "mismatches": bad, "ok": not bad}


def asset_attribution(s: data.Series, r: bt.Result, start=START) -> Dict[str, float]:
    """Contribution of each asset to the model's return over the window (daily weight x daily return, summed)."""
    log = [x for x in r.weights_log]
    contrib: Dict[str, float] = {}
    w: Dict[str, float] = {"CASH": 1.0}
    li = 0
    for d in s.dates:
        while li < len(log) and log[li][0] <= d:
            if d >= start or li + 1 >= len(log) or log[li + 1][0] > start:
                w = dict(log[li][1])
            li += 1
        if d <= start:
            continue
        i = s.idx[d]
        g = sum(x * s.ret(a, i) for a, x in w.items())
        for a, x in w.items():
            contrib[a] = contrib.get(a, 0.0) + x * s.ret(a, i)
        if 1 + g > 0:
            w = {a: x * (1 + s.ret(a, i)) / (1 + g) for a, x in w.items()}
    return {a: round(v, 4) for a, v in sorted(contrib.items(), key=lambda kv: -kv[1])}


def block_bootstrap_p(a: List[float], b: List[float], n: int = 4000, block: int = 21, seed: int = 7) -> float:
    """One-sided p-value that daily excess return a-b has mean <= 0 (circular block bootstrap, centred)."""
    import random
    ex = [x - y for x, y in zip(a, b)]
    m = mean(ex)
    c = [x - m for x in ex]
    rnd = random.Random(seed)
    L = len(c)
    hits = 0
    for _ in range(n):
        tot, k = 0.0, 0
        while k < L:
            st0 = rnd.randrange(L)
            for q in range(block):
                if k >= L:
                    break
                tot += c[(st0 + q) % L]
                k += 1
        if tot / L >= m:
            hits += 1
    return hits / n


def run(cfg: Optional[dict] = None, s: Optional[data.Series] = None, start: str = START) -> dict:
    from bot import config as cfgmod
    from bot.learn import regime as RG
    cfg = cfg or cfgmod.load()
    s = s or data.build_series()
    cost, band = cfg["cost_bps"], cfg["no_trade_band"]
    core = st.Core(vol_cap=cfg["vol_cap"], max_weight=cfg["max_single_asset"])
    core.name = "CORE"
    r_core = run_strategy(s, core, cost, band)
    r_core2 = run_strategy(s, core, cost * 2, band)
    r_spy = run_strategy(s, st.BuyHold({"US": 1.0}, "SPY"), 0.0, 0.0)
    r_cash = run_strategy(s, st.BuyHold({"CASH": 1.0}, "CASH"), 0.0, 0.0)
    dates, e_core = rebase(r_core, start)
    _, e_core2 = rebase(r_core2, start)
    _, e_spy = rebase(r_spy, start)
    _, e_cash = rebase(r_cash, start)
    n = min(len(dates), len(e_spy), len(e_cash), len(e_core2))
    dates, e_core, e_core2, e_spy, e_cash = dates[:n], e_core[:n], e_core2[:n], e_spy[:n], e_cash[:n]
    rc = [e_core[k] / e_core[k - 1] - 1 for k in range(1, n)]
    rsp = [e_spy[k] / e_spy[k - 1] - 1 for k in range(1, n)]
    out = {"window": [dates[0], dates[-1]], "model": "core@v1 (bot.strategies.Core, top-3 momentum rotation)",
           "settings": {"cost_bps": cost, "no_trade_band": band, "vol_cap": round(cfg["vol_cap"], 4),
                        "max_single_asset": cfg["max_single_asset"]},
           "core": stats(dates, e_core, e_spy, e_cash), "core_double_costs": stats(dates, e_core2, e_spy, e_cash),
           "spy": stats(dates, e_spy, e_spy, e_cash), "cash": {"total_return": e_cash[-1] - 1},
           "p_core_beats_spy": block_bootstrap_p(rc, rsp)}
    # comparison set: the other long-term strategies in the code, descriptive only (no selection on this year)
    comp = {}
    for strat in st.default_strategies(cfg["vol_cap"], cfg["max_single_asset"]):
        if strat.name in ("CORE", "SPY"):
            continue
        try:
            rr = run_strategy(s, strat, cost, band)
            d2, e2 = rebase(rr, start)
            comp[strat.name] = {"total_return": e2[-1] - 1, "max_dd": max_dd(e2)[0]}
        except ValueError as e:
            comp[strat.name] = {"error": str(e)}
    out["comparison"] = comp
    decs = decisions(s, core, r_core, cost, start)
    out["decisions"] = decs
    out["pit_check"] = pit_check(s, core, decs)
    out["attribution"] = asset_attribution(s, r_core, start)
    out["regimes"] = {dcs["date"]: RG.label(RG.classify(dcs["date"], s)) for dcs in decs}
    # monthly path
    months, prev_m, m0c, m0s = [], None, e_core[0], e_spy[0]
    for k, d in enumerate(dates):
        if prev_m and d[:7] != prev_m:
            months.append({"month": prev_m, "core": e_core[k - 1] / m0c - 1, "spy": e_spy[k - 1] / m0s - 1})
            m0c, m0s = e_core[k - 1], e_spy[k - 1]
        prev_m = d[:7]
    months.append({"month": prev_m, "core": e_core[-1] / m0c - 1, "spy": e_spy[-1] / m0s - 1})
    out["months"] = [{k: (round(v, 5) if isinstance(v, float) else v) for k, v in m.items()} for m in months]
    out["curve"] = {"dates": dates[::5] + [dates[-1]], "core": [round(x, 5) for x in e_core[::5] + [e_core[-1]]],
                    "spy": [round(x, 5) for x in e_spy[::5] + [e_spy[-1]]]}
    return out
