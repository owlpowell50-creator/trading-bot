"""
fb40_statarb.py - Financial Brain 40.0, the statistical-arbitrage (intraday pairs) candidates (research only; never trades).

The comparison that was BLOCKED on 4 Dec (no pair-spread data). Rule, pairs and tracks were recorded before the data was
built (challengers log FB40-PROTOCOL-A1); the kernels come from tools/statarb_kernels.py on the same cached 5-minute bars,
costs and calendar as the other day-trading candidates (out/statarb_kernels.npz, research-data branch).

  S1 ETF pairs, S2 stock pairs, S3 all pairs: at each year-end census from 2016, the 10 best pair x variant combinations by
  Sharpe on all earlier data (at least 20 trades), equally weighted, held through the next year. 2017-2026 is out of sample
  for that selection rule.

Judged exactly like tools/fb40_daytrade.py: same statistics, protocol checks E1-E5, the independent risk review for the best
track, deflated Sharpe with N = every day-trading track compared so far (29) + these 3.

  python -m tools.fb40_statarb [path/to/statarb_kernels.npz]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bot.learn import evaluate as E  # noqa: E402
from bot.learn.core import challengers_log, holdout_log, now_utc  # noqa: E402
from tools import fb40_daytrade as DT  # noqa: E402
from evolution.daytrade import NPZ as DT_NPZ, load_kernels  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
NPZ = ROOT / "out" / "statarb_kernels.npz"
OUT = ROOT / "state" / "fb40_statarb.json"
TOP = 10


def load(path=NPZ):
    z = np.load(path, allow_pickle=False)
    return {"R": z["R"].astype(np.float64), "N": z["N"].astype(np.float64), "dates": [str(d) for d in z["dates"]],
            "pairs": [str(p) for p in z["pairs"]], "kinds": [str(k) for k in z["kinds"]],
            "genotypes": json.loads(str(z["genotypes"])), "cost": z["cost"].astype(np.float64)}


def walk_forward(S, keep, top=TOP, start_year="2016"):
    """keep(g, p) selects pair x variant cells. Returns ret, trades, costs (per day), picks, first out-of-sample index."""
    R, Nn, dates = S["R"], S["N"], S["dates"]
    cells = [(g, p) for g in range(R.shape[0]) for p in range(R.shape[1]) if keep(g, p)]
    X = np.stack([R[g, p] for g, p in cells])
    T = np.stack([Nn[g, p] for g, p in cells])
    CR = np.array([S["cost"][p] for _, p in cells])
    c1, c2, ct = np.cumsum(X, 1), np.cumsum(X * X, 1), np.cumsum(T, 1)
    ret, trades, costs = np.zeros(len(dates)), np.zeros(len(dates)), np.zeros(len(dates))
    picks = []
    ends = [i for i in DT.year_ends(dates) if dates[i][:4] >= start_year]
    for k, c in enumerate(ends):
        n = c + 1
        m = c1[:, c] / n
        sd = np.sqrt(np.maximum(c2[:, c] / n - m * m, 1e-18))
        score = np.where(ct[:, c] >= 20, m / sd, -np.inf)
        best = [b for b in np.argsort(-score)[:top] if np.isfinite(score[b])]
        a, b_ = c + 1, (ends[k + 1] + 1 if k + 1 < len(ends) else len(dates))
        if best:
            ret[a:b_] = X[best, a:b_].mean(0)
            trades[a:b_] = T[best, a:b_].mean(0)
            costs[a:b_] = (T[best, a:b_] * CR[best][:, None]).mean(0)
        gt = S["genotypes"]
        picks.append({"census": dates[c],
                      "picked": [f"{S['pairs'][cells[i][1]]} k={gt[cells[i][0]]['k']} L={gt[cells[i][0]]['lookback']}"
                                 f"{' stop' if gt[cells[i][0]]['stop'] else ''}" for i in best[:5]],
                      "trailing_sharpe_top": round(float(score[best[0]] * math.sqrt(252)), 2) if best else None})
    return {"ret": ret, "trades": trades, "costs": costs, "picks": picks, "first": ends[0] + 1, "cells": len(cells)}


def run(npz=NPZ, log=print, look="fb40-competition", rerun_reason=None):
    S = load(npz)
    dates = S["dates"]
    K = load_kernels(DT_NPZ)                                   # the day-trading kernels: same calendar, used for the vol regime
    if list(K["dates"]) != dates:
        raise SystemExit("calendars differ: rebuild both kernels from the same bar cache")
    DT.NPZ_PATH = Path(DT_NPZ)
    F, spy = DT.spy_features(K)
    DT.VOLMASK = DT.vol_regime_mask(spy)
    prev = json.loads((ROOT / "state" / "fb40_daytrade.json").read_text())
    n_trials = int(prev["n_trials"]) + 3                        # protocol E2: every day-trading track compared, these included
    etf = {p for p, k in enumerate(S["kinds"]) if k == "ETF"}
    tracks = {
        "S1 ETF pairs (walk-forward)": walk_forward(S, lambda g, p: p in etf),
        "S2 stock pairs (walk-forward)": walk_forward(S, lambda g, p: p not in etf),
        "S3 all pairs (walk-forward)": walk_forward(S, lambda g, p: True),
    }
    rows = []
    for name, t in tracks.items():
        x = DT.metrics(name, t["ret"], t["trades"], t["costs"], dates, t["first"], n_trials, "family",
                       "the 10 best pair x variant combinations on earlier data, held a year (FB40-PROTOCOL-A1)")
        x["E1_out_of_sample"] = x["years"] >= 10
        x["E2_luck_adjusted"] = (x["deflated_sharpe"] or 0) >= 0.95
        x["E3_beats_no_trade"] = (x["sharpe"] or 0) > 0 and (x["cagr"] or 0) > 0
        x["E4_risk_limits"] = None
        x["E5_costs_and_bad_years"] = (x["sharpe_double_costs"] or -1) > 0 and (x["worst_year"] or -1) > -0.25
        x["eligible"] = bool(x["E1_out_of_sample"] and x["E2_luck_adjusted"] and x["E3_beats_no_trade"] and x["E5_costs_and_bad_years"])
        x["cells"] = t["cells"]
        rows.append(x)
    rows.sort(key=lambda x: -(x.get("sharpe") or -9))
    best = rows[0]
    bt = tracks[best["name"]]
    lo = K["live_orb_pair"].astype(np.float64)
    sp = E.splits(dates, "2020-12-31", "2022-12-31")
    rr = E.risk_review([float(v) for v in bt["ret"]], [float(v) for v in lo], dates, sp,
                       {"symbols": ["(walk-forward pair picks)"], "n_trials": n_trials, "selection": "predefined",
                        "selection_note": "walk-forward selection on earlier data only (FB40-PROTOCOL-A1)",
                        "extra_cost_series": [float(v) for v in bt["costs"]], "declared_changes": [], "actual_changes": [],
                        "max_drawdown_limit": -0.20})
    dataset = f"statarb_kernels@{dates[-1]}"
    E.touch_holdout(holdout_log(), dataset, sp["bounds"]["test"], "day-trader (pairs)", look,
                    "Financial Brain 40.0 addendum: pairs walk-forward tracks 2017-2026 (S1-S3)"
                    + (f"; re-run: {rerun_reason}" if rerun_reason else ""))
    looks = E.holdout_touches(holdout_log(), dataset, sp["bounds"]["test"], "day-trader (pairs)")
    res = {"generated": now_utc(), "dataset": dataset, "protocol": "FB40-PROTOCOL-A1", "n_trials": n_trials, "holdout_looks": looks,
           "rerun_reason": rerun_reason,
           "pairs": S["pairs"], "variants": S["genotypes"], "rows": rows, "best": best["name"], "risk_review_best": rr,
           "eligible": [x["name"] for x in rows if x["eligible"]],
           "picks": {k: v["picks"] for k, v in tracks.items()},
           "all_cells_mean_bp_per_trade": round(float(S["R"][S["N"] > 0].mean() * 1e4), 2),
           "share_of_cells_positive_after_costs": round(float(np.mean([(S["R"][g, p].sum() > 0) for g in range(S["R"].shape[0])
                                                                      for p in range(S["R"].shape[1])])), 3)}
    OUT.write_text(json.dumps(res, indent=1, default=float))
    C = challengers_log()
    rid = dataset.replace("statarb_kernels", "FB40-SA")
    body = {"bot": "day-trader", "family": "statistical arbitrage (intraday pairs)", "n_trials": n_trials,
            "eligible": res["eligible"], "best": res["best"], "risk_review_best_pass": rr["pass"], "holdout_looks": looks,
            "table": [{k: x.get(k) for k in ("name", "sharpe", "cagr", "maxdd", "deflated_sharpe",
                                               "sharpe_double_costs", "positive_years", "years", "eligible")} for x in rows]}
    if C.get(rid) is None:
        C.append("competition_result", rid, body, "tools/fb40_statarb.py", ref="FB40-PROTOCOL-A1")
    else:                                       # a re-run never rewrites the first record: it amends it, with the reason
        C.amend(rid, body, rerun_reason or "re-run", "tools/fb40_statarb.py", by="learning system (data correction)")
    return res


if __name__ == "__main__":
    r = run(sys.argv[1] if len(sys.argv) > 1 else NPZ)
    for x in r["rows"]:
        print(f"{x['name']:32s} SR {x['sharpe']:+.2f} CAGR {x['cagr']:+.4f} DD {x['maxdd']:.3f} DSR {x['deflated_sharpe']} "
              f"2xC {x['sharpe_double_costs']} yrs+ {x['positive_years']}/{x['years']} worstY {x['worst_year']} "
              f"tr/yr {x['trades_per_year']} exp {x['expectancy_per_trade_bp']}bp E {x['eligible']}")
    print("eligible:", r["eligible"], "| best:", r["best"], "| risk review pass:", r["risk_review_best"]["pass"],
          "| N:", r["n_trials"], "| all cells:", r["all_cells_mean_bp_per_trade"], "bp/trade;",
          r["share_of_cells_positive_after_costs"], "of cells positive")
