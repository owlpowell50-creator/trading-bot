"""Part B, research: selling 1-month S&P 500 put spreads (defined risk) when implied vol is high relative to the
volatility expected, crash periods first. RESEARCH ONLY: nothing here places an order, and nothing here can become a
strategy without Claude 3's and the Auditor's review and the owner's grant.

The history of real option prices is not free (see the findings note for what it would cost), so the spread is
PRICED BY A MODEL from the VIX: Black-Scholes with a put skew

    iv(K) = VIX/100 * (ATM_RATIO + skew * max(0, -ln(K/S)))       ATM_RATIO 0.87, SKEW 4.4 (base)

i.e. at-the-money 1-month vol ~13% when the VIX is 15, a 95% strike ~16%, a 90% strike ~20%: the usual shape of
S&P 500 one-month options. Skew 0.5x and 1.5x are run as sensitivities; the live surface (tools/volsurface/surface.py)
is the check once days accumulate. Every price, mark and fill below is a model number, not a quote.

Rules, fixed before any evaluation (pre-registered as protocol "volpremium" in state/evidence/registry.jsonl):
  every 21 trading days at the close: if the variant's condition holds, sell one put spread
      short strike 95% of the index, long strike 90%, expiry 30 calendar days
  size: contracts such that the spread's maximum loss (width - credit) is 1.0% of equity at entry
        (the kill switch's 1% risk per order; the spread can never lose more than that)
  hold to expiry, settle at intrinsic; the rest of the equity earns cash (BIL; 0 before BIL starts)
  costs: half-spread COST_BPS of the index per leg at entry (x1, x2, x3), plus nothing at settlement
  variants  V1 always | V2 only when VIX - HAR forecast > the fit-window median spread
            V3 V2 and the VIX curve not inverted (VIX <= VIX3M)
Daily marks re-price the open spread with that day's index and VIX, so drawdowns and daily losses are visible to the
kill-switch check (2% daily loss, 8% drawdown).

For the crash lesson only (not a strategy, never allowed): the same short put WITHOUT the long leg, (a) sized to the
same number of contracts and (b) cash-secured on the whole account (one put per index unit of equity, the size of
the published put-writing indexes), shows what an undefined-risk seller would have lost.
"""
from __future__ import annotations

import math
from datetime import date, timedelta
from typing import Dict, List, Optional

from . import bs
from . import history as Hh

ATM_RATIO, SKEW = 0.87, 4.4
SHORT_K, LONG_K, CAL_DAYS, EVERY = 0.95, 0.90, 30, 21
RISK = 0.01
COST_BPS = 0.5                     # 0.5 bp of the index per leg per side ~ $0.03 on a $600 SPY option
DAILY_LOSS, MAX_DD = 0.02, 0.08


def iv_model(K: float, S: float, vix: float, skew: float = SKEW, atm: float = ATM_RATIO) -> float:
    return max(0.02, vix / 100.0 * (atm + skew * max(0.0, -math.log(K / S))))


def spread_value(S, Ks, Kl, T, vix, skew=SKEW, atm=ATM_RATIO, r=0.0) -> float:
    if T <= 0:
        return max(0.0, Ks - S) - max(0.0, Kl - S)
    return (bs.bs_price(S, Ks, T, r, 0.0, iv_model(Ks, S, vix, skew, atm), "put")
            - bs.bs_price(S, Kl, T, r, 0.0, iv_model(Kl, S, vix, skew, atm), "put"))


def put_value(S, K, T, vix, skew=SKEW, atm=ATM_RATIO) -> float:
    if T <= 0:
        return max(0.0, K - S)
    return bs.bs_price(S, K, T, 0.0, 0.0, iv_model(K, S, vix, skew, atm), "put")


def simulate(dates: List[str], spx: List[float], vix: List[float], cash: List[float], allow: List[bool], *,
             skew: float = SKEW, cost_mult: float = 1.0, naked: bool = False, cash_secured: bool = False,
             start: Optional[str] = None, end: Optional[str] = None) -> dict:
    """Daily equity of the overlay. allow[t]: the variant's condition at day t's close. Returns returns by date, the
    trades and the kill-switch events."""
    i0 = next((i for i, d in enumerate(dates) if start is None or d >= start), len(dates))
    i1 = max((i for i, d in enumerate(dates) if end is None or d <= end), default=-1)
    eq, peak = 1.0, 1.0
    rets: Dict[str, float] = {}
    costs: Dict[str, float] = {}
    trades, kills = [], []
    pos = None
    next_entry = i0
    for t in range(i0, i1 + 1):
        d, S, v = dates[t], spx[t], vix[t]
        pnl = 0.0
        if t > i0:
            pnl += eq * cash[t]                           # cash interest on the whole equity (margin is held in cash)
        if pos:
            T = max(0.0, (pos["expiry"] - date.fromisoformat(d)).days / 365.0)
            val = (put_value(S, pos["Ks"], T, v, skew) if naked else spread_value(S, pos["Ks"], pos["Kl"], T, v, skew))
            pnl -= (val - pos["mark"]) * pos["n"]
            pos["mark"] = val
            if T <= 0 or date.fromisoformat(d) >= pos["expiry"]:
                pos["exit"], pos["exit_date"] = val, d
                pos["pnl"] = (pos["credit"] - val) * pos["n"] - pos["cost"]
                trades.append({k: (round(x, 6) if isinstance(x, float) else x) for k, x in pos.items()
                               if k not in ("expiry",)})
                pos = None
        new_eq = eq + pnl
        r = pnl / eq if eq > 0 else 0.0
        if t >= next_entry and pos is None and t < i1:
            if allow[t]:
                Ks, Kl = SHORT_K * S, LONG_K * S
                T = CAL_DAYS / 365.0
                sp_credit = spread_value(S, Ks, Kl, T, v, skew)
                credit = put_value(S, Ks, T, v, skew) if naked else sp_credit
                maxloss = max((Ks - Kl) - sp_credit, 1e-9)
                n = RISK * new_eq / maxloss                # the naked illustration sells the same count
                if cash_secured:                          # illustration: one put per index unit of equity, the
                    naked, credit = True, put_value(S, Ks, T, v, skew)   # put-writing benchmarks' size
                    n = new_eq / Ks
                cost = (1 if naked else 2) * COST_BPS / 1e4 * S * cost_mult * n
                new_eq -= cost
                costs[d] = cost / eq
                r = (new_eq - eq) / eq
                pos = {"entry_date": d, "expiry": date.fromisoformat(d) + timedelta(days=CAL_DAYS), "S": S, "vix": v,
                       "Ks": Ks, "Kl": Kl, "credit": credit, "n": n, "mark": credit, "cost": cost,
                       "max_loss_pct": RISK, "equity_at_entry": new_eq + cost}
            next_entry = t + EVERY                          # one decision a month, entered or not
        if new_eq <= 0:                                   # ruin (only the naked illustration can get here)
            rets[d] = -1.0
            kills.append({"date": d, "rule": "account wiped out", "value": round(r, 4)})
            eq = 0.0
            break
        rets[d] = r
        eq = new_eq
        peak = max(peak, eq)
        dd = 1 - eq / peak
        if r <= -DAILY_LOSS:
            kills.append({"date": d, "rule": "2% daily loss", "value": round(r, 4)})
        if dd >= MAX_DD and not any(k["rule"] == "8% drawdown" and k.get("peak_eq") == round(peak, 6) for k in kills):
            kills.append({"date": d, "rule": "8% drawdown", "value": round(-dd, 4), "peak_eq": round(peak, 6)})
    return {"returns": rets, "costs": {d: costs.get(d, 0.0) for d in rets}, "trades": trades, "kills": kills,
            "final_equity": eq}


def stats(rets: Dict[str, float], a: str = "0000", b: str = "9999") -> dict:
    xs = [(d, r) for d, r in sorted(rets.items()) if a <= d <= b]
    if not xs:
        return {"days": 0}
    eq, peak, mdd, worst = 1.0, 1.0, 0.0, 0.0
    for _, r in xs:
        eq *= 1 + r
        peak = max(peak, eq)
        mdd = max(mdd, 1 - eq / peak)
        worst = min(worst, r)
    n = len(xs)
    yrs = n / 252.0
    mean = sum(r for _, r in xs) / n
    sd = math.sqrt(sum((r - mean) ** 2 for _, r in xs) / max(1, n - 1))
    return {"days": n, "total": round(eq - 1, 4), "cagr": round(eq ** (1 / yrs) - 1, 4) if yrs > 0 else None,
            "vol": round(sd * math.sqrt(252), 4),
            "sharpe_raw_not_over_cash": round(mean / sd * math.sqrt(252), 3) if sd > 0 else None,
            "max_dd": round(-mdd, 4), "worst_day": round(worst, 4)}


def inputs(px=None) -> dict:
    """Aligned arrays, the frozen HAR fit and each variant's daily condition."""
    px = px or Hh.load()
    P = Hh.panel(px)
    har = Hh.fit_har(P["dates"], P["feats"], P["rv_fwd"])
    cut = Hh.fit_spread_cut(P, har["beta"])
    dates = P["dates"]
    bil = px.get("BIL", {})
    cash = [0.0]
    for i in range(1, len(dates)):
        a, b = bil.get(dates[i - 1]), bil.get(dates[i])
        cash.append(b / a - 1 if a and b else 0.0)
    vix = [x * 100 for x in P["iv"]]
    v3 = px.get("^VIX3M", {})
    spread = [None if f is None else P["iv"][t] - Hh.har_forecast(har["beta"], f) for t, f in enumerate(P["feats"])]
    v1 = [True] * len(dates)
    v2 = [s is not None and s > cut for s in spread]
    v3c = [ok and dates[t] in v3 and vix[t] <= v3[dates[t]] for t, ok in enumerate(v2)]
    return {"dates": dates, "spx": P["closes"], "vix": vix, "cash": cash, "har": har, "cut": cut,
            "variants": {"V1 always": v1, "V2 implied high vs HAR": v2, "V3 V2 and curve not inverted": v3c},
            "spy": px.get("SPY", {}), "bil": bil}


def crash_table(I: dict, start: str, skews=(SKEW,), naked_too: bool = True) -> dict:
    """Each crash window: every variant's overlay (and the naked-put illustration) from `start`, stats inside the window."""
    out = {}
    runs = {}
    for name, allow in I["variants"].items():
        for sk in skews:
            runs[(name, sk, False)] = simulate(I["dates"], I["spx"], I["vix"], I["cash"], allow, skew=sk, start=start)
    if naked_too:
        runs[("naked put, same contracts (illustration)", SKEW, True)] = simulate(
            I["dates"], I["spx"], I["vix"], I["cash"], I["variants"]["V1 always"], naked=True, start=start)
        runs[("cash-secured put on the whole account (illustration)", SKEW, True)] = simulate(
            I["dates"], I["spx"], I["vix"], I["cash"], I["variants"]["V1 always"], cash_secured=True, start=start)
    for cname, (a, b) in Hh.CRASHES.items():
        out[cname] = {}
        for (name, sk, nk), run in runs.items():
            label = name if sk == SKEW else f"{name}, skew x{sk / SKEW:.1f}"
            st = stats(run["returns"], a, b)
            st["kill_switch"] = [k for k in run["kills"] if a <= k["date"] <= b]
            out[cname][label] = st
    return {"windows": out, "runs": runs}
