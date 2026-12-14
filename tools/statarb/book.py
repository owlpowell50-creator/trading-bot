"""The trading half: s-scores to a market- and sector-hedged long/short book, net of costs and borrow. Research only;
no orders, no broker.

Rules (Avellaneda and Lee 2010, section 5, our reading; the entry level is the one parameter the walk-forward chooses):
  open long   s < -s_open           open short   s > +s_open
  close long  s > -S_CLOSE_LONG     close short  s < +S_CLOSE_SHORT
  only stocks whose OU mean-reversion time 1/kappa is under MAX_TAU_DAYS trading days may open (kappa > 252/30)
  a holding is closed at once if the stock leaves the S&P 500 or its score cannot be computed (no data, no fit)
  eligible to open: a point-in-time S&P 500 member, previous month's last close >= MIN_PRICE, previous month's median
  dollar volume >= MIN_ADV
Sizing: every position is WEIGHT of capital (1%), at most SLOTS longs and SLOTS shorts (50 each: gross stock exposure
at most 100%); when more stocks qualify than slots are free, the largest |s| go first. A position is not resized while
held (its weight drifts with its price), so the only trades are openings, closings and the hedges.
Hedge: each day, after the stock trades, SPY and the nine sector SPDRs are set to minus the sum of each holding's
betas (model.Scores.beta_m, beta_s, the latest known for that stock), so the ex-ante market and sector exposure is zero.
Capital: the rest sits in the cash ETF (BIL), the collateral of the shorts, and earns its return.

Timing: decisions at day t's close use data to day t (model.compute) and earn day t+1's returns onward. Costs are charged
on the trade day; borrow daily on every short (stocks and ETF hedges) at costs.borrow_bps_year.
"""
from __future__ import annotations

from typing import Dict, List

import numpy as np

from . import costs as C
from . import data as D
from .model import Scores

S_CLOSE_LONG = 0.50
S_CLOSE_SHORT = 0.75
MAX_TAU_DAYS = 30.0
WEIGHT = 0.01
SLOTS = 50
MIN_PRICE = 5.0
MIN_ADV = 5e6
ETF_HALF_SPREAD_BPS = 2.0          # SPY and the sector SPDRs: liquid; 2 bp a side is conservative
ETF_BORROW_BPS = 30.0
CAPITAL = 1e6                      # dollars the base track is costed at (capacity() re-prices other sizes)


def rolling_sd(R: np.ndarray, n: int = 60) -> np.ndarray:
    """sd of the last n daily returns ending at each day (NaN where any is missing)."""
    X = np.nan_to_num(R)
    bad = np.isnan(R).astype(float)
    c1 = np.cumsum(X, 0)
    c2 = np.cumsum(X * X, 0)
    cb = np.cumsum(bad, 0)
    out = np.full(R.shape, np.nan)
    s1 = c1[n:] - c1[:-n]
    s2 = c2[n:] - c2[:-n]
    nb = cb[n:] - cb[:-n]
    var = (s2 - s1 * s1 / n) / (n - 1)
    out[n:] = np.where(nb == 0, np.sqrt(np.maximum(var, 0)), np.nan)
    return out


def simulate(panel: D.Panel, sc: Scores, s_open: float, t0: int, t1: int, capital: float = CAPITAL,
             weight: float = WEIGHT, slots: int = SLOTS) -> dict:
    """Day-by-day book from t0 to t1 (decisions on t0..t1-1, returns dated t0+1..t1)."""
    R = D.returns(panel.P)
    RE = {e: D.returns(v) for e, v in panel.E.items()}
    SD = rolling_sd(R)
    T, N = R.shape
    min_kappa = 252.0 / MAX_TAU_DAYS
    w = np.zeros(N)                     # stock weights (fraction of capital), drift with prices
    h = {e: 0.0 for e in (D.MARKET,) + D.SECTOR_ETFS}
    last_bm = np.ones(N)
    last_bs = np.zeros(N)
    last_sec = np.full(N, -1)
    opened = np.full(N, -1)
    entry_info: Dict[int, dict] = {}
    dates, net, gross, cost, borrow, turn_stock, turn_etf, nlong, nshort = [], [], [], [], [], [], [], [], []
    trades: List[tuple] = []            # (day index, |dw|, adv, sigma, sell) for capacity re-pricing
    etf_trades: List[tuple] = []        # (day index, |dh|)
    closed: List[dict] = []
    participation: List[float] = []
    for t in range(t0, t1):
        s = sc.s[t]
        have = sc.beta_m[t]
        upd = ~np.isnan(have)
        last_bm[upd] = sc.beta_m[t][upd]
        last_bs[upd] = sc.beta_s[t][upd]
        sect = sc.sector[t]
        last_sec[sect >= 0] = sect[sect >= 0]
        tgt = w.copy()
        # 1. closings
        held = np.where(w != 0)[0]
        for i in held:
            si = s[i]
            out = (not panel.member[t, i]) or np.isnan(si) or (w[i] > 0 and si > -S_CLOSE_LONG) or \
                  (w[i] < 0 and si < S_CLOSE_SHORT)
            if out:
                tgt[i] = 0.0
                info = entry_info.pop(i, {})
                closed.append({"ticker": panel.tickers[i], "side": "long" if w[i] > 0 else "short",
                               "entry": info.get("date"), "exit": panel.dates[t], "days": t - opened[i],
                               "half_life_at_entry": info.get("half_life"), "s_at_entry": info.get("s"),
                               "price_return": (panel.P[t, i] / info["p0"] - 1.0) if info.get("p0") and
                               not np.isnan(panel.P[t, i]) else None})
                opened[i] = -1
        # 2. openings
        ok = (tgt == 0) & panel.member[t] & ~np.isnan(s) & (sc.kappa[t] > min_kappa) & \
             (panel.px[t] >= MIN_PRICE) & (panel.adv[t] >= MIN_ADV) & ~np.isnan(sc.beta_m[t])
        nl, ns = int((tgt > 0).sum()), int((tgt < 0).sum())
        for side, cand in ((1, np.where(ok & (s < -s_open))[0]), (-1, np.where(ok & (s > s_open))[0])):
            free = slots - (nl if side > 0 else ns)
            if free <= 0 or not len(cand):
                continue
            order = cand[np.argsort(-np.abs(s[cand]), kind="stable")][:free]
            for i in order:
                tgt[i] = side * weight
                opened[i] = t
                entry_info[i] = {"date": panel.dates[t], "half_life": float(sc.half_life[t, i]), "s": float(s[i]),
                                 "p0": float(panel.P[t, i])}
        # 3. stock trades and their cost
        dw = tgt - w
        idx = np.where(np.abs(dw) > 1e-12)[0]
        c_t = 0.0
        for i in idx:
            a = abs(dw[i])
            adv = panel.adv[t, i]
            sig = SD[t, i]
            sell = dw[i] < 0
            c_t += a * C.trade_cost_bps(a * capital, None if np.isnan(adv) else adv,
                                        None if np.isnan(sig) else sig, sell) / 1e4
            trades.append((t, a, adv, sig, sell))
            if not np.isnan(adv) and adv > 0:
                participation.append(a * capital / adv)
        ts = float(np.abs(dw).sum())
        w = tgt
        # 4. hedges
        new_h = {e: 0.0 for e in h}
        new_h[D.MARKET] = -float((w * last_bm).sum())
        for k, e in enumerate(D.SECTOR_ETFS):
            sel = last_sec == k
            new_h[e] = -float((w[sel] * last_bs[sel]).sum())
        te = 0.0
        for e in h:
            d = abs(new_h[e] - h[e])
            if d > 1e-12:
                te += d
                c_t += d * (ETF_HALF_SPREAD_BPS + (C.SELL_FEE_BPS if new_h[e] < h[e] else 0.0)) / 1e4
                etf_trades.append((t, d))
        h = new_h
        # 5. earn day t+1
        r1 = np.nan_to_num(R[t + 1])
        rs = float((w * r1).sum())
        rh = sum(h[e] * (RE[e][t + 1] if not np.isnan(RE[e][t + 1]) else 0.0) for e in h)
        rc = RE[D.CASH][t + 1]
        rc = 0.0 if np.isnan(rc) else float(rc)
        short_stock = -w[w < 0]
        adv_s = panel.adv[t][w < 0]
        b_t = float(sum(x * C.borrow_bps_year(None if np.isnan(a) else a) for x, a in zip(short_stock, adv_s))) / 1e4 / 252
        b_t += sum(-x for x in h.values() if x < 0) * ETF_BORROW_BPS / 1e4 / 252
        g = rs + rh + rc
        dates.append(panel.dates[t + 1])
        gross.append(g)
        cost.append(c_t)
        borrow.append(b_t)
        net.append(g - c_t - b_t)
        turn_stock.append(ts)
        turn_etf.append(te)
        nlong.append(int((w > 0).sum()))
        nshort.append(int((w < 0).sum()))
        # drift
        tot = 1.0 + g
        w = w * (1 + r1) / tot
        h = {e: x * (1 + (0.0 if np.isnan(RE[e][t + 1]) else RE[e][t + 1])) / tot for e, x in h.items()}
    return {"dates": dates, "net": net, "gross": gross, "costs": cost, "borrow": borrow, "turnover_stock": turn_stock,
            "turnover_etf": turn_etf, "n_long": nlong, "n_short": nshort, "trades": trades, "etf_trades": etf_trades,
            "closed": closed, "participation": participation, "capital": capital, "s_open": s_open, "t0": t0}


def reprice(sim: dict, capital: float) -> List[float]:
    """The same book costed at another capital (the impact term grows with sqrt(trade size / adv))."""
    by_day: Dict[int, float] = {}
    for (t, a, adv, sig, sell) in sim["trades"]:
        bps = C.trade_cost_bps(a * capital, None if np.isnan(adv) else adv, None if np.isnan(sig) else sig, sell)
        by_day[t] = by_day.get(t, 0.0) + a * bps / 1e4
    for (t, d) in sim["etf_trades"]:
        by_day[t] = by_day.get(t, 0.0) + d * (ETF_HALF_SPREAD_BPS + C.SELL_FEE_BPS / 2) / 1e4
    # day index t trades are charged on the return dated t+1, which is position k = t - t0 in the lists
    t0 = _t0(sim)
    out = []
    for k, (g, b) in enumerate(zip(sim["gross"], sim["borrow"])):
        out.append(g - b - by_day.get(t0 + k, 0.0))
    return out


def _t0(sim: dict) -> int:
    return sim.get("t0", 0)
