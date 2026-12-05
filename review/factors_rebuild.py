"""
factors_rebuild.py - claude-2's independent rebuild of the price-only factor tracks (T-005 part 2): the equal-weight
universe and F3 low volatility, from the raw monthly bars in GitHub's Actions cache (data/factor/prices.npz), following
the protocol text (FB40-PROTOCOL-A1, factor_investing), NOT tools/factor_data.py. Compares month by month with the
published state/fb40_factors.json. Prints and writes derived numbers only (no prices).

Choices the protocol text leaves open, made here and stated:
  universe     at each month end t: stocks with a raw close >= $5, ranked by mean monthly dollar volume (raw close x
               volume) over months t-2..t (at least 2 of the 3 known); the top 1,000. SPY excluded.
  return       next month's total-return change (split + dividend adjusted close). A stock with no close next month
               earns 0 that month (its position stays at the last traded value) - one reading of "keeps its last return".
  F3           the 20% of the universe with the lowest standard deviation of the last 12 monthly returns (all 12 known).
  costs        20 bp x one-way turnover, turnover = half the sum of |target weight - drifted weight|.

    python review/factors_rebuild.py data/factor/prices.npz state/fb40_factors.json [out.json]
"""
from __future__ import annotations

import json
import math
import sys

import numpy as np

UNIVERSE_N, MIN_PRICE, TOP, COST = 1000, 5.0, 0.20, 0.0020


def rebuild(P, start="2017-01"):
    syms = [str(s) for s in P["symbols"]]
    M = [str(m) for m in P["months"]]
    raw, tot, vol = (np.array(P[k], np.float64) for k in ("raw", "all", "vol"))
    keep = np.array([s != "SPY" for s in syms])
    with np.errstate(all="ignore"):
        ret = np.full(raw.shape, np.nan)
        ret[:, 1:] = tot[:, 1:] / tot[:, :-1] - 1
        dv = raw * vol
    t0 = M.index(start) - 1
    out = {"EW": [], "F3": []}
    turn = {"EW": [], "F3": []}
    prev_w = {"EW": None, "F3": None}
    sizes = []
    for t in range(t0, len(M) - 1):
        w3 = dv[:, max(0, t - 2):t + 1]
        n_ok = np.isfinite(w3).sum(1)
        mdv = np.where(n_ok >= 2, np.nansum(np.where(np.isfinite(w3), w3, 0), 1) / np.maximum(n_ok, 1), np.nan)
        ok = keep & np.isfinite(raw[:, t]) & (raw[:, t] >= MIN_PRICE) & np.isfinite(tot[:, t]) & np.isfinite(mdv)
        idx = np.where(ok)[0]
        uni = idx[np.argsort(-mdv[idx], kind="stable")[:UNIVERSE_N]]
        sizes.append(len(uni))
        hist = ret[uni, t - 11:t + 1]
        full = np.isfinite(hist).all(1)
        vol12 = np.where(full, np.nanstd(hist, 1, ddof=1), np.nan)
        cand = uni[np.isfinite(vol12)]
        v = vol12[np.isfinite(vol12)]
        k = int(round(len(uni) * TOP))
        f3 = cand[np.argsort(v, kind="stable")[:k]]
        nxt = np.where(np.isfinite(ret[:, t + 1]), ret[:, t + 1], 0.0)
        for name, members in (("EW", uni), ("F3", f3)):
            if len(members) == 0:
                out[name].append(None); turn[name].append(None); continue
            w = np.zeros(len(syms)); w[members] = 1.0 / len(members)
            if prev_w[name] is None:
                to = 1.0
            else:
                pw, pr = prev_w[name]
                drift = pw * (1 + pr); drift = drift / drift.sum() if drift.sum() > 0 else drift
                to = 0.5 * np.abs(w - drift).sum()
            gross = float((w * nxt).sum())
            out[name].append(gross - COST * to)
            turn[name].append(to)
            prev_w[name] = (w, nxt)
    return {"months": M[t0 + 1:], "tracks": out, "turnover": turn, "universe_sizes": [min(sizes), max(sizes)]}


def compare(mine, pub):
    res = {}
    pm = pub["months"]
    for a, b in (("EW", "EW universe (all 1,000)"), ("F3", "F3 low volatility")):
        x = dict(zip(mine["months"], mine["tracks"][a]))
        y = dict(zip(pm, pub["tracks"][b]))
        both = [m for m in pm if x.get(m) is not None and y.get(m) is not None]
        dx = [x[m] - y[m] for m in both]
        cx = math.prod(1 + x[m] for m in both) ** (12 / len(both)) - 1
        cy = math.prod(1 + y[m] for m in both) ** (12 / len(both)) - 1
        mx, my = sum(x[m] for m in both) / len(both), sum(y[m] for m in both) / len(both)
        sx = math.sqrt(sum((x[m] - mx) ** 2 for m in both) / (len(both) - 1))
        sy = math.sqrt(sum((y[m] - my) ** 2 for m in both) / (len(both) - 1))
        corr = sum((x[m] - mx) * (y[m] - my) for m in both) / (len(both) - 1) / (sx * sy)
        res[b] = {"months_compared": len(both), "correlation": round(corr, 4), "mean_abs_diff_pct": round(100 * sum(map(abs, dx)) / len(dx), 3),
                  "max_abs_diff_pct": round(100 * max(map(abs, dx)), 3), "cagr_mine": round(cx, 4), "cagr_published": round(cy, 4),
                  "avg_turnover_mine": round(sum(t for t in mine["turnover"][a] if t is not None) / len([t for t in mine["turnover"][a] if t is not None]), 3),
                  "published_missing": [m for m in pm if y.get(m) is None], "mine_missing": [m for m in pm if x.get(m) is None]}
    return res


if __name__ == "__main__":
    P = np.load(sys.argv[1], allow_pickle=False)
    pub = json.load(open(sys.argv[2]))
    mine = rebuild(P)
    r = {"universe_sizes": mine["universe_sizes"], "compare": compare(mine, pub)}
    if len(sys.argv) > 3:
        json.dump(r, open(sys.argv[3], "w"), indent=1)
    print(json.dumps(r))
