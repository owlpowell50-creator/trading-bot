"""
statarb_kernels.py - intraday pairs (statistical arbitrage) returns for the Financial Brain 40.0 competition.
Research only; never trades. The rule and the pairs were written down before this ran (challengers log record
FB40-PROTOCOL-A1):

  spread   s(t) = ln(A_t / A_open) - beta * ln(B_t / B_open) on 5-minute closes, beta = covariance / variance of the
           two daily returns over the 60 earlier sessions (clipped to 0.2-5)
  scale    root mean square of the closing spread over the L earlier sessions (L = 20 or 60)
  entry    first bar closing between 10:00 and 15:00 with |s| > k x scale (k = 1.0, 1.5, 2.0): short the leader, long
           the laggard at the next bar's open, gross 1x notional, dollar weights 1 : beta
  exit     next bar's open after the spread crosses zero, or after |s| passes (k + 1.5) x scale when the stop is on,
           else the 15:55 bar's open; one trade a day
  costs    2 bp a round trip on an ETF leg, 4 bp on a stock leg, each on that leg's share of the notional

Runs where the bars are (the GitHub Actions cache; raw bars are never published). Output: out/statarb_kernels.npz with
the derived daily returns only.

  python -m tools.statarb_kernels            (in the workflow)
  python -m tools.statarb_kernels --synthetic
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.daytrade_kernels import COST_RT, NB, SYMBOLS, align, load_cache, synthetic  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out" / "statarb_kernels.npz"
PAIRS_ETF = [("SPY", "QQQ"), ("SPY", "IWM"), ("SPY", "DIA"), ("QQQ", "IWM"), ("QQQ", "DIA"), ("IWM", "DIA")]
PAIRS_STOCK = [("V", "MA"), ("JPM", "BAC"), ("AMD", "NVDA"), ("WMT", "COST"), ("GOOGL", "META"), ("QCOM", "AVGO"),
               ("ORCL", "CRM"), ("ADBE", "CRM"), ("MU", "INTC"), ("AAPL", "MSFT")]
PAIRS = PAIRS_ETF + PAIRS_STOCK
GENOTYPES = [{"k": k, "lookback": L, "stop": st} for k in (1.0, 1.5, 2.0) for L in (20, 60) for st in (False, True)]
FIRST_ENTRY, LAST_ENTRY = 5, 65          # bars closing 10:00 .. 15:00 (bar i spans 09:30 + 5i .. +5)
FLAT = 77                                # the 15:55 bar: exit at its open


EARLY_BAR = 42                         # the first bar after a 13:00 early close


def early_closes(V, dates=None, sym="SPY"):
    """Days the market closed at 13:00. From the exchange calendar (Alpaca's /v2/calendar, read-only) when the keys
    are present; otherwise from SPY's volume, which collapses at 13:00 on an early close (the bars after it hold only
    after-hours trades, which are not part of the session). Returns (bool array, source)."""
    if dates is not None:
        try:
            from bot.daytrade_live import Alpaca
            cal = Alpaca().call("GET", f"/v2/calendar?start={dates[0]}&end={dates[-1]}")
            short = {c["date"] for c in cal if c.get("close") and c["close"] < "16:00"}
            return np.array([d in short for d in dates]), "exchange calendar (Alpaca)"
        except Exception:  # noqa: BLE001 - no keys (offline): use the volume rule
            pass
    j = SYMBOLS.index(sym)
    with np.errstate(all="ignore"):
        before = np.nanmean(V[j, :, EARLY_BAR - 6:EARLY_BAR], axis=1)
        after = np.nan_to_num(np.nanmean(V[j, :, EARLY_BAR:EARLY_BAR + 6], axis=1))
    return (before > 0) & (after < 0.1 * before), "SPY volume collapse at 13:00"


def regular_session_only(O, C, early):
    """On early-close days, the bars after 13:00 hold after-hours trades: drop them so that no signal, entry or exit
    uses them (the session's last close is then the 13:00 close)."""
    O, C = O.copy(), C.copy()
    O[:, early, EARLY_BAR:] = np.nan
    C[:, early, EARLY_BAR:] = np.nan
    return O, C


def daily_close(C):
    last = np.full(C.shape[:2], np.nan)
    for j in range(C.shape[0]):
        for d in range(C.shape[1]):
            row = C[j, d]
            ok = ~np.isnan(row)
            if ok.any():
                last[j, d] = row[ok][-1]
    return last


def pair_returns(dates, O, C, ia, ib, ca, cb):
    """(len(GENOTYPES), D) returns and trade counts for one pair."""
    D = len(dates)
    dc = daily_close(C[[ia, ib]])
    rd = np.full((2, D), np.nan)
    rd[:, 1:] = dc[:, 1:] / dc[:, :-1] - 1
    R = np.zeros((len(GENOTYPES), D), np.float32)
    N = np.zeros((len(GENOTYPES), D), np.int8)
    close_spread = np.full(D, np.nan)
    betas = np.full(D, np.nan)
    for d in range(61, D):
        x, y = rd[1, d - 60:d], rd[0, d - 60:d]
        ok = ~(np.isnan(x) | np.isnan(y))
        if ok.sum() >= 40 and np.var(x[ok]) > 0:
            betas[d] = float(np.clip(np.cov(y[ok], x[ok])[0, 1] / np.var(x[ok], ddof=1), 0.2, 5.0))
    for d in range(D):
        oa, ob = O[ia, d, 0], O[ib, d, 0]
        b = betas[d]
        if not (np.isfinite(b) and np.isfinite(oa) and np.isfinite(ob)):
            continue
        with np.errstate(all="ignore"):
            s = np.log(C[ia, d] / oa) - b * np.log(C[ib, d] / ob)
        if np.isfinite(s[FLAT]):
            close_spread[d] = s[FLAT]
        for g, gt in enumerate(GENOTYPES):
            L = gt["lookback"]
            if d < L + 1:
                continue
            past = close_spread[d - L:d]
            past = past[np.isfinite(past)]
            if len(past) < L * 0.8:
                continue
            scale = float(np.sqrt(np.mean(past ** 2)))
            if scale <= 0:
                continue
            thr = gt["k"] * scale
            win = s[FIRST_ENTRY:LAST_ENTRY + 1]
            hit = np.where(np.isfinite(win) & (np.abs(win) > thr))[0]
            if not len(hit):
                continue
            t = FIRST_ENTRY + int(hit[0])
            side = 1.0 if s[t] > 0 else -1.0             # +1: A led, short A / long B
            pa_in, pb_in = O[ia, d, t + 1], O[ib, d, t + 1]
            if not (np.isfinite(pa_in) and np.isfinite(pb_in)):
                continue
            exit_bar = FLAT
            for u in range(t + 1, FLAT):
                if not np.isfinite(s[u]):
                    continue
                if np.sign(s[u]) != side or (gt["stop"] and abs(s[u]) > (gt["k"] + 1.5) * scale):
                    exit_bar = u + 1
                    break
            pa_out, pb_out = O[ia, d, exit_bar], O[ib, d, exit_bar]
            if not (np.isfinite(pa_out) and np.isfinite(pb_out)):
                # The exit bar is missing for a leg. A signal exit goes out at the next bar both legs trade (the rule says
                # the next bar's open; never an earlier price, never the end of the day). With no bar left - an early
                # 13:00 close (claude-2's review, coordination finding F-006) or a missing 15:55 bar - the trade closes
                # at the session's last close where both legs traded, instead of being dropped.
                j = exit_bar + 1
                while j < NB and not (np.isfinite(O[ia, d, j]) and np.isfinite(O[ib, d, j])):
                    j += 1
                if j < NB and exit_bar < FLAT:
                    pa_out, pb_out = O[ia, d, j], O[ib, d, j]
                else:
                    k = NB - 1
                    while k > t and not (np.isfinite(C[ia, d, k]) and np.isfinite(C[ib, d, k])):
                        k -= 1
                    if k <= t:
                        continue
                    pa_out, pb_out = C[ia, d, k], C[ib, d, k]
            wa, wb = -side / (1 + b), side * b / (1 + b)
            gross = wa * (pa_out / pa_in - 1) + wb * (pb_out / pb_in - 1)
            R[g, d] = gross - (ca * abs(wa) + cb * abs(wb))
            N[g, d] = 1
    return R, N


def build(dates, O, C, log=print):
    P, G, D = len(PAIRS), len(GENOTYPES), len(dates)
    R = np.zeros((G, P, D), np.float32)
    N = np.zeros((G, P, D), np.int8)
    cost = np.zeros(P)
    for p, (a, b) in enumerate(PAIRS):
        t0 = time.time()
        ia, ib = SYMBOLS.index(a), SYMBOLS.index(b)
        cost[p] = (COST_RT[a] + COST_RT[b]) / 2
        R[:, p], N[:, p] = pair_returns(dates, O, C, ia, ib, COST_RT[a], COST_RT[b])
        log(f"{a}/{b}: {int(N[:, p].sum())} trades over {G} variants ({time.time() - t0:.0f}s)")
    return R, N, cost


def selftest():
    """Trades still open at an early close are closed at the session's last close, not dropped; after-hours prints
    on an early-close day are never used."""
    dates, O, H, L, C, V = synthetic(D=300, seed=5)
    half = [d for d in range(len(dates)) if not np.isfinite(C[0, d, FLAT]) and np.isfinite(C[0, d, 41])]
    assert half, "the synthetic bars must contain early closes"
    early, _ = early_closes(V)
    assert set(np.where(early)[0]) == set(half), "early closes must be found from SPY's volume"
    O_ah, C_ah = O.copy(), C.copy()                     # a thin after-hours print at 15:30 on every early-close day
    for d in half:
        O_ah[:, d, 72] = O_ah[:, d, 41] * 1.05
        C_ah[:, d, 72] = C_ah[:, d, 41] * 1.05
    O_c, C_c = regular_session_only(O_ah, C_ah, early)
    assert not np.isfinite(C_c[:, half, EARLY_BAR:]).any(), "after-hours bars must be removed"
    R, N, _ = build(dates, O, C, log=lambda *a: None)
    on_half = int(N[:, :, half].sum())
    assert on_half > 0, "trades on early-close days were dropped"
    # a missing bar after an exit signal: the exit waits for the next bar both legs trade, so removing a bar can
    # only move an exit later, never earlier; the result must stay finite and the trade must be kept
    O2, C2 = O.copy(), C.copy()
    ia = SYMBOLS.index(PAIRS[0][0])
    O2[ia, :, 30:33] = np.nan
    C2[ia, :, 29:32] = np.nan
    R2, N2, _ = build(dates, O2, C2, log=lambda *a: None)
    assert np.isfinite(R2).all(), "a gap produced a non-finite return"
    print(f"selftest OK: {len(half)} early-close days, {on_half} trades on them kept; gaps handled "
          f"({int(N2[:, 0].sum())} trades on {PAIRS[0][0]}/{PAIRS[0][1]} with a 15-minute hole every day)")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--synthetic", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    t0 = time.time()
    if a.synthetic:
        dates, O, H, L, C, V = synthetic(D=300)
    else:
        dates, O, H, L, C, V = align(load_cache(None))           # the cached bars only: no download here
    early, src = early_closes(V, None if a.synthetic else dates)
    ah_days = int((np.isfinite(C[:, early, EARLY_BAR:]).any(axis=2)).any(axis=0).sum())
    O, C = regular_session_only(O, C, early)
    print(f"{len(dates)} sessions {dates[0]}..{dates[-1]}; {int(early.sum())} early closes from the {src} "
          f"({ah_days} with after-hours prints after 13:00, removed)", flush=True)
    R, N, cost = build(dates, O, C)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT, R=R, N=N, dates=np.array(dates), pairs=np.array([f"{a}/{b}" for a, b in PAIRS]),
                        kinds=np.array(["ETF"] * len(PAIRS_ETF) + ["stock"] * len(PAIRS_STOCK)),
                        genotypes=np.array(json.dumps(GENOTYPES)), cost=cost)
    per_pair = {}
    for p, (x, y) in enumerate(PAIRS):
        m = N[:, p] > 0
        per_pair[f"{x}/{y}"] = {"trades_all_variants": int(m.sum()),
                                "mean_bp_per_trade_all_variants": round(float(R[:, p][m].mean() * 1e4), 2) if m.any() else None}
    summ = {"generated": time.strftime("%Y-%m-%d"), "synthetic": bool(a.synthetic), "sessions": len(dates), "from": dates[0],
            "to": dates[-1], "pairs": len(PAIRS), "variants": len(GENOTYPES), "trades": int(N.sum()),
            "mean_bp_per_trade": round(float(R[N > 0].mean() * 1e4), 3) if N.sum() else None, "per_pair": per_pair,
            "early_closes": [dates[i] for i in np.where(early)[0]], "early_close_source": src,
            "early_close_days_with_after_hours_prints": ah_days,
            "rule": "tools/statarb_kernels.py docstring; protocol record FB40-PROTOCOL-A1", "seconds": round(time.time() - t0)}
    if not a.synthetic:
        (ROOT / "state" / "statarb_kernels.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps({k: summ[k] for k in ("sessions", "pairs", "variants", "trades", "mean_bp_per_trade", "seconds")}), flush=True)


if __name__ == "__main__":
    main()
