"""
h039_kernel.py - claude-2's independent re-implementation of the H-039 pairs kernel (T-005), from the protocol text
(challengers log FB40-PROTOCOL-A1), NOT from tools/statarb_kernels.py. It reads the same raw 5-minute bars (data/dt5/<SYM>.npz,
GitHub Actions cache only: raw exchange data is never committed) and compares its daily returns with the published
research-data branch file, day by day.

Two details the protocol text leaves open are taken as written in the original's docstring and flagged:
  * beta needs at least 40 valid days of the 60; the scale needs at least 80% of its L earlier sessions.
  * a trade whose 15:55 bar does not exist (an early close) - the protocol says nothing. The original drops such a trade
    (no return, no trade). This version closes it at the session's last close and reports how many trades that adds.

    python review/h039_kernel.py --compare research_statarb_kernels.npz [--out review/h039_kernel_check.json]
    python review/h039_kernel.py --selftest      (synthetic bars: agreement with the original's code, look-ahead test)
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
NB = 78                                            # 5-minute bars 09:30 .. 15:55
ENTRY_FIRST, ENTRY_LAST, FLAT_BAR = 5, 65, 77      # bar k closes at 09:35 + 5k: bar 5 closes 10:00, bar 65 closes 15:00
PAIRS = [("SPY", "QQQ"), ("SPY", "IWM"), ("SPY", "DIA"), ("QQQ", "IWM"), ("QQQ", "DIA"), ("IWM", "DIA"),
         ("V", "MA"), ("JPM", "BAC"), ("AMD", "NVDA"), ("WMT", "COST"), ("GOOGL", "META"), ("QCOM", "AVGO"),
         ("ORCL", "CRM"), ("ADBE", "CRM"), ("MU", "INTC"), ("AAPL", "MSFT")]
ETFS = {"SPY", "QQQ", "IWM", "DIA"}
VARIANTS = [(k, L, stop) for k in (1.0, 1.5, 2.0) for L in (20, 60) for stop in (False, True)]


def leg_cost(sym):
    return 0.0002 if sym in ETFS else 0.0004


def kernel(O_a, C_a, O_b, C_b, cost_a, cost_b, close_early=True):
    """O_x, C_x: (D, 78) opens and closes on one calendar (NaN = no bar). Returns R, N (12, D) and the count of trades
    closed at an early close (only when close_early)."""
    D = O_a.shape[0]
    R = np.zeros((len(VARIANTS), D))
    N = np.zeros((len(VARIANTS), D), np.int8)
    early = 0

    def last_close(C, d):
        row = C[d][np.isfinite(C[d])]
        return row[-1] if row.size else np.nan

    close_a = np.array([last_close(C_a, d) for d in range(D)])
    close_b = np.array([last_close(C_b, d) for d in range(D)])
    ret_a = np.r_[np.nan, close_a[1:] / close_a[:-1] - 1]
    ret_b = np.r_[np.nan, close_b[1:] / close_b[:-1] - 1]
    closing_spread = np.full(D, np.nan)
    for d in range(D):
        beta = None
        if d >= 61:
            ya, xb = ret_a[d - 60:d], ret_b[d - 60:d]
            ok = np.isfinite(ya) & np.isfinite(xb)
            if ok.sum() >= 40:
                xm, ym = xb[ok].mean(), ya[ok].mean()
                var = ((xb[ok] - xm) ** 2).sum() / (ok.sum() - 1)
                if var > 0:
                    cov = ((xb[ok] - xm) * (ya[ok] - ym)).sum() / (ok.sum() - 1)
                    beta = min(5.0, max(0.2, cov / var))
        oa0, ob0 = O_a[d, 0], O_b[d, 0]
        if beta is None or not (math.isfinite(oa0) and math.isfinite(ob0)):
            continue
        with np.errstate(all="ignore"):
            s = np.log(C_a[d] / oa0) - beta * np.log(C_b[d] / ob0)
        if math.isfinite(s[FLAT_BAR]):
            closing_spread[d] = s[FLAT_BAR]
        for v, (k, L, stop) in enumerate(VARIANTS):
            if d < L + 1:
                continue
            past = closing_spread[d - L:d]
            past = past[np.isfinite(past)]
            if past.size < 0.8 * L:
                continue
            scale = math.sqrt(float((past ** 2).mean()))
            if scale <= 0:
                continue
            t = next((i for i in range(ENTRY_FIRST, ENTRY_LAST + 1) if math.isfinite(s[i]) and abs(s[i]) > k * scale), None)
            if t is None:
                continue
            side = 1.0 if s[t] > 0 else -1.0                 # A stretched up vs B: short A, long B
            ea, eb = O_a[d, t + 1], O_b[d, t + 1]
            if not (math.isfinite(ea) and math.isfinite(eb)):
                continue
            out = FLAT_BAR
            for u in range(t + 1, FLAT_BAR):
                if not math.isfinite(s[u]):
                    continue
                crossed = (s[u] <= 0) if side > 0 else (s[u] >= 0)
                if crossed or (stop and abs(s[u]) > (k + 1.5) * scale):
                    out = u + 1
                    break
            xa, xb_ = O_a[d, out], O_b[d, out]
            if not (math.isfinite(xa) and math.isfinite(xb_)):
                xa, xb_ = C_a[d, out - 1], C_b[d, out - 1]
            if not (math.isfinite(xa) and math.isfinite(xb_)):
                if not close_early:
                    continue
                xa, xb_ = last_close(C_a, d), last_close(C_b, d)     # an early close: flat at the session's last close
                if not (math.isfinite(xa) and math.isfinite(xb_)):
                    continue
                early += 1
            wa, wb = -side / (1 + beta), side * beta / (1 + beta)
            R[v, d] = wa * (xa / ea - 1) + wb * (xb_ / eb - 1) - (cost_a * abs(wa) + cost_b * abs(wb))
            N[v, d] = 1
    return R, N, early


def load_raw(sym):
    z = np.load(ROOT / "data" / "dt5" / f"{sym}.npz")
    return [str(d) for d in z["days"]], z["X"]


def on_calendar(days, X, cal):
    pos = {d: i for i, d in enumerate(days)}
    O = np.full((len(cal), NB), np.nan)
    C = np.full((len(cal), NB), np.nan)
    for j, d in enumerate(cal):
        i = pos.get(d)
        if i is not None:
            O[j], C[j] = X[i, :, 0], X[i, :, 3]
    return O, C


def compare(published, out=None):
    z = np.load(published, allow_pickle=False)
    Rp, Np, cal, names = z["R"].astype(np.float64), z["N"], [str(d) for d in z["dates"]], [str(p) for p in z["pairs"]]
    raw = {}
    res = {"calendar": [cal[0], cal[-1], len(cal)], "pairs": {}}
    mine_R = np.zeros(Rp.shape, np.float32)          # claude-2's kernel WITH early-close trades (derived returns only)
    mine_N = np.zeros(Np.shape, np.int8)
    tot = {"cells": 0, "trades_published": 0, "trades_mine_same_rule": 0, "trade_days_match": 0, "max_abs_diff": 0.0, "early_close_trades": 0}
    for p, (a, b) in enumerate(PAIRS):
        assert names[p] == f"{a}/{b}", names[p]
        for s in (a, b):
            if s not in raw:
                raw[s] = load_raw(s)
        Oa, Ca = on_calendar(*raw[a], cal)
        Ob, Cb = on_calendar(*raw[b], cal)
        R0, N0, _ = kernel(Oa, Ca, Ob, Cb, leg_cost(a), leg_cost(b), close_early=False)
        R1, N1, early = kernel(Oa, Ca, Ob, Cb, leg_cost(a), leg_cost(b), close_early=True)
        same_days = int(((N0 > 0) == (Np[:, p] > 0)).all(axis=0).sum())
        both = (N0 > 0) & (Np[:, p] > 0)
        dd = np.abs(R0[both] - Rp[:, p][both])
        diff = float(dd.max()) if both.any() else 0.0
        tot.setdefault("trades_differing_over_1e-6", 0)
        tot["trades_differing_over_1e-6"] += int((dd > 1e-6).sum())
        tot.setdefault("sum_abs_diff_bp", 0.0)
        tot["sum_abs_diff_bp"] += float(dd[dd > 1e-6].sum() * 1e4)
        mine_R[:, p], mine_N[:, p] = R1, N1
        extra = N1.sum() - N0.sum()
        r_early = R1[(N1 > 0) & (N0 == 0)]
        res["pairs"][f"{a}/{b}"] = {"trades_published": int(Np[:, p].sum()), "trades_mine": int(N0.sum()),
                                    "days_identical": f"{same_days}/{len(cal)}", "max_abs_return_diff": diff,
                                    "early_close_trades_dropped_by_original": int(extra),
                                    "dropped_trades_mean_bp": round(float(r_early.mean() * 1e4), 2) if r_early.size else None}
        tot["cells"] += 12
        tot["trades_published"] += int(Np[:, p].sum())
        tot["trades_mine_same_rule"] += int(N0.sum())
        tot["trade_days_match"] += same_days
        tot["max_abs_diff"] = max(tot["max_abs_diff"], diff)
        tot["early_close_trades"] += int(extra)
        all_r = R1[N1 > 0]
        res["pairs"][f"{a}/{b}"]["mean_bp_with_early_closes"] = round(float(all_r.mean() * 1e4), 3) if all_r.size else None
    res["totals"] = tot
    if out:
        np.savez_compressed(Path(out).with_name("h039_with_early_closes.npz"), R=mine_R, N=mine_N, dates=z["dates"], pairs=z["pairs"],
                            kinds=z["kinds"], genotypes=z["genotypes"], cost=z["cost"])
        Path(out).write_text(json.dumps(res, indent=1))
    return res


def selftest():
    """Synthetic bars only. (1) Agreement with the original's code on the same bars; (2) no look-ahead: changing every
    bar after day d leaves days <= d unchanged."""
    import sys
    sys.path.insert(0, str(ROOT))
    from tools.daytrade_kernels import COST_RT, SYMBOLS, synthetic   # the original's synthetic generator, used as input only
    from tools import statarb_kernels as orig
    dates, O, H, L, C, V = synthetic(D=260, seed=5)
    out = {}
    for a, b in (("SPY", "QQQ"), ("V", "MA")):
        ia, ib = SYMBOLS.index(a), SYMBOLS.index(b)
        R0, N0 = orig.pair_returns(dates, O, C, ia, ib, COST_RT[a], COST_RT[b])
        R1, N1, _ = kernel(O[ia].astype(float), C[ia].astype(float), O[ib].astype(float), C[ib].astype(float), leg_cost(a), leg_cost(b),
                           close_early=False)
        both = (N0 > 0) & (N1 > 0)
        out[f"{a}/{b}"] = {"trades_original": int(N0.sum()), "trades_mine": int(N1.sum()), "same_trade_days": bool(((N0 > 0) == (N1 > 0)).all()),
                           "max_abs_diff": float(np.abs(R0[both].astype(float) - R1[both]).max()) if both.any() else None}
        cut = 180
        O2, C2 = O[ia].astype(float).copy(), C[ia].astype(float).copy()
        O2[cut + 1:] *= 1.37
        C2[cut + 1:] *= 0.71
        R2, N2, _ = kernel(O2, C2, O[ib].astype(float), C[ib].astype(float), leg_cost(a), leg_cost(b), close_early=False)
        out[f"{a}/{b}"]["no_lookahead_mine"] = bool(np.array_equal(R2[:, :cut + 1], R1[:, :cut + 1]) and np.array_equal(N2[:, :cut + 1], N1[:, :cut + 1]))
        O3, C3 = O.copy(), C.copy()                                   # the same test on the original's code
        O3[ia, cut + 1:] *= 1.37
        C3[ia, cut + 1:] *= 0.71
        R3, N3 = orig.pair_returns(dates, O3, C3, ia, ib, COST_RT[a], COST_RT[b])
        out[f"{a}/{b}"]["no_lookahead_original"] = bool(np.array_equal(R3[:, :cut + 1], R0[:, :cut + 1]) and np.array_equal(N3[:, :cut + 1], N0[:, :cut + 1]))
        _, _, early = kernel(O[ia].astype(float), C[ia].astype(float), O[ib].astype(float), C[ib].astype(float), leg_cost(a), leg_cost(b))
        out[f"{a}/{b}"]["early_close_trades_the_original_drops"] = early
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--compare")
    ap.add_argument("--out")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        print(json.dumps(selftest(), indent=1))
    else:
        r = compare(a.compare, a.out)
        print(json.dumps(r["totals"], indent=1))
        for k, v in r["pairs"].items():
            print(k, v)
