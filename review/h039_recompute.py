"""
h039_recompute.py - claude-2's independent re-scoring of H-039 (intraday pairs / statistical arbitrage), T-005.

Written from the protocol text (challengers log FB40-PROTOCOL-A1) and the H-039 claims, WITHOUT importing the code under
review (tools/fb40_statarb.py, tools/fb40_daytrade.py, bot/learn/evaluate.py). Input: the published derived returns,
research-data branch statarb_kernels.npz (R = net daily return per variant x pair x day, N = 1 on a trade day).

Re-computes: the summary (trades, mean bp a trade, per pair), the three walk-forward tracks S1-S3, their statistics and
double-cost versions, and probes the original did not report: returns before costs, year by year, every cell out of
sample, and what a trade would have to cost to break even.

    python review/h039_recompute.py /path/to/statarb_kernels.npz [out.json]
"""
from __future__ import annotations

import json
import math
import sys

import numpy as np

COST = {"ETF": 0.0002, "stock": 0.0004}      # protocol: 2 bp a round trip per ETF leg, 4 bp per stock leg (legs' weights sum to 1)
TOP, MIN_TRADES = 10, 20                      # protocol: the 10 best pair x variant cells by Sharpe on earlier data, >= 20 trades


def load(path):
    z = np.load(path, allow_pickle=False)
    return {"R": z["R"].astype(np.float64), "N": z["N"].astype(np.float64), "dates": [str(d) for d in z["dates"]],
            "pairs": [str(p) for p in z["pairs"]], "kinds": [str(k) for k in z["kinds"]], "geno": json.loads(str(z["genotypes"]))}


def year_end_indices(dates):
    return [i for i in range(len(dates) - 1) if dates[i][:4] != dates[i + 1][:4]]


def stats(r, dates, cost=None):
    """Annualised Sharpe (sample sd), compound annual growth, worst fall, positive years, worst year."""
    r = np.asarray(r, float)
    out = {"days": len(r), "from": dates[0], "to": dates[-1]}
    sd = r.std(ddof=1)
    out["sharpe"] = round(float(r.mean() / sd * math.sqrt(252)), 4) if sd > 0 else None
    eq = np.cumprod(1 + r)
    out["cagr"] = round(float(eq[-1] ** (252 / len(r)) - 1), 5)
    out["maxdd"] = round(float((eq / np.maximum.accumulate(eq) - 1).min()), 4)
    yrs = {}
    for x, d in zip(r, dates):
        yrs.setdefault(d[:4], []).append(x)
    yr = {y: float(np.prod(1 + np.array(v)) - 1) for y, v in yrs.items()}
    out["years"] = {y: round(v, 4) for y, v in yr.items()}
    out["positive_years"] = sum(v > 0 for v in yr.values())
    out["worst_year"] = round(min(yr.values()), 4)
    if cost is not None:
        r2 = r - np.asarray(cost, float)
        sd2 = r2.std(ddof=1)
        out["sharpe_double_costs"] = round(float(r2.mean() / sd2 * math.sqrt(252)), 4) if sd2 > 0 else None
    return out


def walk_forward(S, cells, R=None):
    """Each year-end census from 2016: rank cells by mean/sd of ALL earlier daily returns (cells with >= 20 trades),
    hold the top 10 equally weighted through the next year. Returns daily ret, cost, trades and the picks."""
    R = S["R"] if R is None else R
    N, dates = S["N"], S["dates"]
    ends = [c for c in year_end_indices(dates) if dates[c][:4] >= "2016"]
    D = len(dates)
    ret, cst, trd = np.zeros(D), np.zeros(D), np.zeros(D)
    picks = []
    for j, c in enumerate(ends):
        hist = np.array([R[g, p, :c + 1] for g, p in cells])
        ntr = np.array([N[g, p, :c + 1].sum() for g, p in cells])
        sd = hist.std(axis=1)                                  # population sd over all earlier days (zeros included)
        score = np.where((ntr >= MIN_TRADES) & (sd > 0), hist.mean(axis=1) / np.where(sd > 0, sd, 1), -np.inf)
        order = sorted(range(len(cells)), key=lambda i: (-score[i], i))[:TOP]
        order = [i for i in order if np.isfinite(score[i])]
        a, b = c + 1, (ends[j + 1] + 1 if j + 1 < len(ends) else D)
        sel = [cells[i] for i in order]
        if sel:
            ret[a:b] = np.mean([R[g, p, a:b] for g, p in sel], axis=0)
            trd[a:b] = np.mean([N[g, p, a:b] for g, p in sel], axis=0)
            cst[a:b] = np.mean([N[g, p, a:b] * COST[S["kinds"][p]] for g, p in sel], axis=0)
        picks.append({"census": dates[c], "top3": [f"{S['pairs'][p]} k={S['geno'][g]['k']} L={S['geno'][g]['lookback']}"
                                                   f"{' stop' if S['geno'][g]['stop'] else ''}" for g, p in sel[:3]]})
    first = ends[0] + 1
    return {"ret": ret[first:], "cost": cst[first:], "trades": trd[first:], "dates": dates[first:], "picks": picks}


def main(path, out=None):
    S = load(path)
    R, N, dates, pairs, kinds = S["R"], S["N"], S["dates"], S["pairs"], S["kinds"]
    G, P, D = R.shape
    cpt = np.array([COST[k] for k in kinds])                    # cost of one trade per pair
    gross = R + N * cpt[None, :, None]
    m = N > 0
    res = {"input": path, "shape": [G, P, D], "sessions": D, "from": dates[0], "to": dates[-1]}
    res["summary"] = {"trades": int(N.sum()), "mean_bp_per_trade_net": round(float(R[m].mean() * 1e4), 3),
                      "mean_bp_per_trade_gross": round(float(gross[m].mean() * 1e4), 3),
                      "per_pair": {pairs[p]: {"trades": int(N[:, p].sum()), "net_bp": round(float(R[:, p][m[:, p]].mean() * 1e4), 2),
                                              "gross_bp": round(float(gross[:, p][m[:, p]].mean() * 1e4), 2),
                                              "cost_bp": round(cpt[p] * 1e4, 1)} for p in range(P)}}
    etf = [p for p in range(P) if kinds[p] == "ETF"]
    tracks = {"S1 ETF pairs": [(g, p) for g in range(G) for p in etf], "S2 stock pairs": [(g, p) for g in range(G) for p in range(P) if p not in etf],
              "S3 all pairs": [(g, p) for g in range(G) for p in range(P)]}
    res["tracks"] = {}
    for name, cells in tracks.items():
        wf = walk_forward(S, cells)
        st = stats(wf["ret"], wf["dates"], wf["cost"])
        st["trades_per_year"] = round(float(wf["trades"].sum() / (len(wf["dates"]) / 252)), 1)
        nt = wf["trades"].sum()
        st["expectancy_bp_per_trade"] = round(float(wf["ret"].sum() / nt * 1e4), 2) if nt else None
        wfg = walk_forward(S, cells, R=gross)                    # the same rule judged before costs (selection on gross too)
        st["before_costs"] = {k: v for k, v in stats(wfg["ret"], wfg["dates"]).items() if k in ("sharpe", "cagr", "maxdd", "positive_years")}
        st["picks"] = wf["picks"]
        res["tracks"][name] = st
    # every cell out of sample (2017-2026), and the in-sample winner's fate
    first = year_end_indices(dates)[0] + 1
    oos = [(g, p, float(R[g, p, first:].sum()), float(gross[g, p, first:].sum())) for g in range(G) for p in range(P)]
    res["cells_oos_2017_2026"] = {"cells": len(oos), "positive_net": sum(x[2] > 0 for x in oos), "positive_gross": sum(x[3] > 0 for x in oos)}
    ins = [(g, p, R[g, p, :first].mean() / (R[g, p, :first].std() or 1)) for g in range(G) for p in range(P)]
    g0, p0, _ = max(ins, key=lambda x: x[2])
    res["best_2016_cell"] = {"cell": f"{pairs[p0]} k={S['geno'][g0]['k']} L={S['geno'][g0]['lookback']}{' stop' if S['geno'][g0]['stop'] else ''}",
                             "in_sample_2016": stats(R[g0, p0, :first], dates[:first]),
                             "out_of_sample": {k: v for k, v in stats(R[g0, p0, first:], dates[first:]).items() if k != "years"}}
    # break-even cost: the gross mean per trade of each pair (all variants) is the most a round trip could cost
    res["break_even_cost_bp"] = {pairs[p]: round(float(gross[:, p][m[:, p]].mean() * 1e4), 2) for p in range(P)}
    if out:
        with open(out, "w") as f:
            json.dump(res, f, indent=1)
    return res


if __name__ == "__main__":
    r = main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    s = r["summary"]
    print(f"trades {s['trades']}  net {s['mean_bp_per_trade_net']} bp  gross {s['mean_bp_per_trade_gross']} bp a trade")
    for k, t in r["tracks"].items():
        print(f"{k:15s} SR {t['sharpe']:+.3f}  CAGR {t['cagr']:+.4f}  DD {t['maxdd']:.4f}  2xC {t['sharpe_double_costs']:+.3f}  "
              f"yrs+ {t['positive_years']}/10  worstY {t['worst_year']}  tr/yr {t['trades_per_year']}  exp {t['expectancy_bp_per_trade']} bp  "
              f"| before costs SR {t['before_costs']['sharpe']:+.3f}")
    print("cells out of sample:", r["cells_oos_2017_2026"], "| best 2016 cell:", r["best_2016_cell"]["cell"],
          r["best_2016_cell"]["out_of_sample"]["sharpe"])
