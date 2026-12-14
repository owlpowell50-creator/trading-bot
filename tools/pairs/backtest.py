"""The pairs book, day by day: z-score entries and exits on each pair, position limits, costs and borrow, and the
scheduled cointegration re-test that retires pairs. Standard library; research only; places no orders.

Rules (RULES below is the plain-English copy the protocol registers):
  * hedge ratio beta_t of log(y) on log(x): rolling least squares over HEDGE_WINDOW days, or a Kalman filter
  * z_t = today's spread log y - beta_t log x against the same spread over the last `lookback` days
  * enter when |z| >= k (long the spread below -k: buy y, short x; short it above +k), only while the pair is active,
    beta is between BETA_MIN and BETA_MAX, and |z| < k + STOP_GAP (a spread already past the stop is not entered)
  * exit when z crosses 0; stop when |z| >= k + STOP_GAP against the position; time stop after MAX_HOLD days;
    a stopped or timed-out pair may not re-enter until |z| < REARM
  * the pair is closed at once if its scheduled re-test retires it or a price is missing
  * sizing: each open pair holds PAIR_GROSS of equity in total (y leg 1/(1+beta), x leg beta/(1+beta) of it, opposite
    signs); at most MAX_OPEN pairs at once, the largest |z| first; so gross <= 100%, net close to 0
  * the rest of equity is collateral and is held in BIL (cash ETF), so the excess return over BIL is the pairs' P&L

Timing: everything decided at day i's close uses closes up to day i; the positions earn day i+1's returns. Costs are
charged on the trade day (tools/pairs/costs.py), borrow on every day a short is held.
"""
from __future__ import annotations

from typing import Dict, List, Optional

from . import costs as CO
from . import hedge as H

HEDGE_WINDOW = 252
KALMAN_DELTA, KALMAN_VE = 1e-4, 1e-3
BETA_MIN, BETA_MAX = 0.2, 5.0
STOP_GAP = 2.0
MAX_HOLD = 63
REARM = 0.5
PAIR_GROSS = 0.20
MAX_OPEN = 5

PARAMS = {"hedge": "ols", "lookback": 60, "k": 2.0}                 # Gatev et al.'s 2 sd; a quarter of z history
GRID = {"hedge": ["ols", "kalman"], "lookback": [20, 60], "k": [1.5, 2.0, 2.5]}
RULES = (
    f"For each active pair (y, x): hedge ratio beta of log y on log x by rolling least squares over {HEDGE_WINDOW} days "
    f"or a Kalman filter (delta {KALMAN_DELTA:g}, observation variance {KALMAN_VE:g}); z = today's spread log y - beta log x "
    "against the same spread over the last `lookback` days (today's beta). Enter when |z| >= k: below -k buy y and short "
    "x, above +k the reverse, only if beta is between "
    f"{BETA_MIN:g} and {BETA_MAX:g} and |z| < k + {STOP_GAP:g}. Exit when z crosses 0; stop at |z| >= k + {STOP_GAP:g} "
    f"against the position; time stop after {MAX_HOLD} trading days; no re-entry after a stop until |z| < {REARM:g}. "
    "Close at once when the scheduled cointegration re-test retires the pair. Each open pair uses "
    f"{PAIR_GROSS:.0%} of equity gross (legs in the ratio 1 : beta, opposite signs), at most {MAX_OPEN} pairs at a time "
    "(largest |z| first). Idle equity is collateral held in BIL. Decisions at the close, held from the next day.")


def signals(D: dict, y: str, x: str, p: dict) -> dict:
    """beta and z for one pair under parameters p (point in time)."""
    ly, lx = D["logp"][y], D["logp"][x]
    if p["hedge"] == "kalman":
        beta = H.kalman(ly, lx, KALMAN_DELTA, KALMAN_VE)[0]
    else:
        beta = H.rolling_ols(ly, lx, HEDGE_WINDOW)[0]
    return {"beta": beta, "z": H.zscore(ly, lx, beta, int(p["lookback"]))}


def run(D: dict, pairs: List[tuple], active: Dict[str, List[bool]], p: dict, cash: str = "BIL",
        cost_mult: float = 1.0, oneway: Optional[Dict[str, Dict[str, bool]]] = None) -> dict:
    """The book over D["days"]. pairs: (y, x, ...) tuples; active[name][i] says whether the pair may be held at day i's
    close; oneway[name] = {symbol: shortable} blocks the side of a pair that would short a symbol the broker will not
    lend. Returns {"dates", "returns" (net, including BIL on collateral), "costs" (trading + borrow, per day),
    "excess" (returns minus BIL), "trades" [...], "gross" [...], "open" [...]}."""
    days = D["days"]
    n = len(days)
    k = float(p["k"])
    sig = {f"{a}/{b}": signals(D, a, b, p) for a, b, *_ in pairs}
    names = [f"{a}/{b}" for a, b, *_ in pairs]
    legs = {f"{a}/{b}": (a, b) for a, b, *_ in pairs}
    pos: Dict[str, dict] = {}                 # name -> {"dir", "w": {sym: weight}, "entry_i", "beta", "pnl", "cost"}
    cooling: Dict[str, bool] = {}
    trades: List[dict] = []
    out_d, out_r, out_c, out_x, gross, nopen = [], [], [], [], [], []
    for i in range(n - 1):
        cost = 0.0

        def trade(sym: str, dw: float) -> float:
            if abs(dw) < 1e-12:
                return 0.0
            return cost_mult * CO.leg_cost(dw, D["adv"][sym][i], D["sigma"][sym][i], sell=dw < 0)

        # 1. exits
        for nm in list(pos):
            P = pos[nm]
            z = sig[nm]["z"][i]
            y, x = legs[nm]
            why = None
            if not active[nm][i]:
                why = "retired by re-test"
            elif z is None or D["logp"][y][i] is None or D["logp"][x][i] is None:
                why = "no signal or price"
            elif (P["dir"] > 0 and z >= 0) or (P["dir"] < 0 and z <= 0):
                why = "converged (z crossed 0)"
            elif (P["dir"] > 0 and z <= -(k + STOP_GAP)) or (P["dir"] < 0 and z >= k + STOP_GAP):
                why = "stop (spread widened)"
            elif i - P["entry_i"] >= MAX_HOLD:
                why = "time stop"
            if why:
                c = sum(trade(s, -w) for s, w in P["w"].items())
                cost += c
                P["cost"] += c
                trades.append({"pair": nm, "dir": "long spread" if P["dir"] > 0 else "short spread",
                               "entry": days[P["entry_i"]], "exit": days[i], "days": i - P["entry_i"], "reason": why,
                               "beta": round(P["beta"], 4), "pnl": P["pnl"] - P["cost"], "gross_pnl": P["pnl"],
                               "cost": P["cost"], "z_entry": round(P["z_entry"], 3), "z_exit": None if z is None else round(z, 3)})
                if why in ("stop (spread widened)", "time stop"):
                    cooling[nm] = True
                del pos[nm]
        # 2. entries, largest |z| first
        cands = []
        for nm in names:
            z = sig[nm]["z"][i]
            if z is None:
                continue
            if cooling.get(nm) and abs(z) < REARM:
                cooling[nm] = False
            if nm in pos or cooling.get(nm) or not active[nm][i]:
                continue
            b = sig[nm]["beta"][i]
            if b is None or not (BETA_MIN <= b <= BETA_MAX):
                continue
            if k <= abs(z) < k + STOP_GAP:
                cands.append((-abs(z), nm, z, b))
        for _, nm, z, b in sorted(cands):
            if len(pos) >= MAX_OPEN:
                break
            y, x = legs[nm]
            d = 1 if z < 0 else -1                       # long the spread when it is low
            if oneway and nm in oneway and not oneway[nm].get(x if d > 0 else y, True):
                continue                                 # that side needs a short the broker will not allow
            w = {y: d * PAIR_GROSS / (1 + b), x: -d * PAIR_GROSS * b / (1 + b)}
            c = sum(trade(s, dw) for s, dw in w.items())
            cost += c
            pos[nm] = {"dir": d, "w": w, "entry_i": i, "beta": b, "pnl": 0.0, "cost": c, "z_entry": z}
        # 3. borrow on shorts held overnight
        for nm, P in pos.items():
            for s, w in P["w"].items():
                if w < 0:
                    bc = cost_mult * CO.borrow_per_day(w, D["adv"][s][i])
                    cost += bc
                    P["cost"] += bc
        # 4. earn day i+1
        rc = D["ret"][cash][i + 1] or 0.0
        pnl = 0.0
        tot_g = 0.0
        for nm, P in pos.items():
            pp = 0.0
            for s in P["w"]:
                rs = D["ret"][s][i + 1] or 0.0
                pp += P["w"][s] * rs
                P["w"][s] *= 1 + rs
            P["pnl"] += pp
            pnl += pp
            tot_g += sum(abs(w) for w in P["w"].values())
        r = rc + pnl - cost
        # weights are fractions of equity: re-express them after the day's return
        for P in pos.values():
            for s in P["w"]:
                P["w"][s] /= (1 + r)
        out_d.append(days[i + 1])
        out_r.append(r)
        out_c.append(cost)
        out_x.append(r - rc)
        gross.append(tot_g)
        nopen.append(len(pos))
    for nm, P in pos.items():                    # still open at the end: reported, marked open
        trades.append({"pair": nm, "dir": "long spread" if P["dir"] > 0 else "short spread", "entry": days[P["entry_i"]],
                       "exit": None, "days": n - 1 - P["entry_i"], "reason": "open at end", "beta": round(P["beta"], 4),
                       "pnl": P["pnl"] - P["cost"], "gross_pnl": P["pnl"], "cost": P["cost"],
                       "z_entry": round(P["z_entry"], 3), "z_exit": None})
    return {"dates": out_d, "returns": out_r, "costs": out_c, "excess": out_x, "trades": trades, "gross": gross,
            "open": nopen}


def stats(r: List[float]) -> dict:
    import math
    n = len(r)
    if n < 2:
        return {"cagr": None, "sharpe": None, "worst_fall": None, "vol": None}
    eq = peak = 1.0
    dd = 0.0
    for x in r:
        eq *= 1 + x
        peak = max(peak, eq)
        dd = min(dd, eq / peak - 1)
    m = sum(r) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in r) / (n - 1))
    return {"cagr": eq ** (252 / n) - 1, "sharpe": (m / sd * math.sqrt(252)) if sd > 0 else None, "worst_fall": dd,
            "vol": sd * math.sqrt(252), "total": eq - 1}
