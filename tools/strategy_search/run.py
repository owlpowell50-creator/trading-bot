"""Run the pre-registered strategy search (PREREG.md). Research only: reads prices, writes results, never trades.

python -m tools.strategy_search run        # both sets, writes state/strategy_search/
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import data, engine, families

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "state" / "strategy_search"

COST, COST2 = 0.0010, 0.0020
DD_USABLE, DD_KILL = -0.25, -0.08

SETS = {
    "A": {"label": "Long US history (Ken French data, 1949-2016)", "load": data.french, "build": families.set_a,
          "windows": {"selection": ("1954-01", "1989-12"), "holdout": ("1990-01", "2016-12")}},
    "B": {"label": "Tradable funds (data/universe.csv, 1988-2026)", "load": data.funds, "build": families.set_b,
          "windows": {"selection": ("1988-01", "2005-12"), "holdout": ("2006-01", "2016-12"),
                      "report_2017_2025": ("2017-01", "2025-11"), "replay_2026": ("2025-12", "2026-11")}},
}


def _win(df, a, b):
    return df.loc[pd.Period(a, "M"):pd.Period(b, "M")]


def _clean(o):
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if (o is None or math.isnan(o) or math.isinf(o)) else round(float(o), 6)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def run_set(key: str) -> dict:
    S = SETS[key]
    P = S["load"]()
    R = P["ret"]
    bench_col = P["bench"]
    trials = S["build"](P)
    bench = engine.run(pd.DataFrame({bench_col: 1.0}, index=R.index), R, P["drag"], COST)["net"]
    rows, series, series2, weights, missing = [], {}, {}, {}, {}
    for i, (fam, name, w) in enumerate(trials):
        res = engine.run(w, R, P["drag"], COST, P.get("factors"))
        res2 = engine.run(w, R, P["drag"], COST2, P.get("factors"))
        tid = f"{key}{i + 1:04d}"
        row = {"id": tid, "family": fam, "name": name}
        for wn, (a, b) in S["windows"].items():
            seg = _win(res, a, b)
            m = engine.metrics(seg["net"], seg["cash"], _win(bench, a, b))
            m["missing_frac"] = float(seg["missing"].mean()) if len(seg) else 1.0
            m["turnover_yr"] = float(seg["turnover"].mean() * 12) if len(seg) else None
            row[wn] = m
        h2 = _win(res2, *S["windows"]["holdout"])
        row["holdout_double_cost_cagr"] = engine.metrics(h2["net"], h2["cash"]).get("cagr")
        rows.append(row)
        series[tid] = res["net"]
        series2[tid] = res2["net"]
        weights[tid] = w.reindex(R.index).shift(1).fillna(0.0)
        missing[tid] = res["missing"]
        row["_family"] = fam
    sel_a, sel_b = S["windows"]["selection"]
    eligible = [r for r in rows if r["selection"].get("months", 0) >= 0.9 * len(_win(R, sel_a, sel_b))
                and r["selection"]["missing_frac"] <= 0.02]
    n = len(eligible)
    srs = np.array([r["selection"]["sr_monthly"] for r in eligible])
    var_sr = float(np.nanvar(srs, ddof=1))
    # effective number of independent trials from the average pairwise correlation
    M = pd.DataFrame({r["id"]: _win(series[r["id"]], sel_a, sel_b) for r in eligible})
    C = M.corr().to_numpy()
    rho = float((C.sum() - n) / (n * (n - 1)))
    n_eff = max(2, int(round(rho + (1 - rho) * n)))
    # reality check over all eligible trials vs the benchmark
    bsel = _win(bench, sel_a, sel_b)
    X = M.sub(bsel, axis=0).to_numpy()
    rc = engine.reality_check(X)
    rng = np.random.default_rng(7)
    T = X.shape[0]
    mu = np.nanmean(X, axis=0)
    Xc = np.nan_to_num(X - mu)
    maxdist = np.array([math.sqrt(T) * Xc[engine._stationary_idx(T, 6.0, rng)].mean(axis=0).max() for _ in range(2000)])

    def luck_p(tid):
        j = list(M.columns).index(tid)
        return float((np.sum(maxdist >= math.sqrt(T) * mu[j]) + 1) / (len(maxdist) + 1))

    def dsr(r, N):
        s = r["selection"]
        return engine.deflated_sharpe(s["sr_monthly"], N, var_sr, s["months"], s["skew"], s["kurt"])

    def rank(filter_fn, key_fn):
        return sorted([r for r in eligible if filter_fn(r)], key=key_fn, reverse=True)

    primary = rank(lambda r: r["selection"]["max_dd"] >= DD_USABLE, lambda r: r["selection"]["cagr"])
    boards = {"primary_cagr_dd25": primary[:15],
              "cagr_no_limit": rank(lambda r: True, lambda r: r["selection"]["cagr"])[:10],
              "sharpe": rank(lambda r: True, lambda r: r["selection"]["sharpe"])[:10],
              "cagr_dd8": rank(lambda r: r["selection"]["max_dd"] >= DD_KILL, lambda r: r["selection"]["cagr"])[:10]}
    ha, hb = S["windows"]["holdout"]
    bh = engine.metrics(_win(bench, ha, hb), _win(R["CASH"], ha, hb))
    bs = engine.metrics(bsel, _win(R["CASH"], sel_a, sel_b))

    def judge(r):
        h = r["holdout"]
        x = (_win(series[r["id"]], ha, hb) - _win(bench, ha, hb)).to_numpy()
        p_hold = engine.bootstrap_mean_p(x)
        d = dsr(r, n)
        de = dsr(r, n_eff)
        checks = {"1 holdout CAGR above benchmark": h["cagr"] > bh["cagr"],
                  "2 holdout worst fall within 25%": h["max_dd"] >= DD_USABLE,
                  "3 holdout edge over benchmark p<0.05": p_hold < 0.05,
                  "4 deflated Sharpe >= 0.95 (all trials)": d["dsr"] >= 0.95,
                  "5 beats benchmark CAGR at double costs": (r["holdout_double_cost_cagr"] or -1) > bh["cagr"]}
        return {"id": r["id"], "family": r["family"], "name": r["name"], "selection": r["selection"], "holdout": h,
                "holdout_double_cost_cagr": r["holdout_double_cost_cagr"], "holdout_p_vs_bench": p_hold,
                "deflated_sharpe_all_trials": d, "deflated_sharpe_effective_trials": de,
                "luck_p_reality_check": luck_p(r["id"]), "checks": checks, "passes": all(checks.values()),
                **{k: r[k] for k in r if k.startswith("report") or k.startswith("replay")}}
    top5 = [judge(r) for r in primary[:5]]
    fam_best = {}
    for r in eligible:
        f = r["family"]
        if r["selection"]["max_dd"] >= DD_USABLE and (f not in fam_best or r["selection"]["cagr"] > fam_best[f]["selection"]["cagr"]):
            fam_best[f] = r
    fam_tab = {f: {"id": r["id"], "name": r["name"], "sel_cagr": r["selection"]["cagr"], "sel_dd": r["selection"]["max_dd"],
                   "hold_cagr": r["holdout"].get("cagr"), "hold_dd": r["holdout"].get("max_dd"),
                   "trials": sum(1 for x in rows if x["family"] == f)} for f, r in fam_best.items()}
    # how much a selection-window rank tells you about the holdout (all eligible trials)
    sc = pd.Series({r["id"]: r["selection"]["cagr"] for r in eligible})
    hc = pd.Series({r["id"]: r["holdout"].get("cagr") for r in eligible})
    spearman = float(sc.rank().corr(hc.rank()))
    wf = walk_forward(rows, series, series2, weights, missing, R, S, bench, n, var_sr, bh)
    out = {"set": key, "round2_walk_forward": wf, "label": S["label"], "windows": S["windows"], "trials_total": len(rows), "trials_eligible": n,
           "avg_pairwise_corr": rho, "effective_trials": n_eff, "var_sr_monthly": var_sr,
           "benchmark": {"name": bench_col, "selection": bs, "holdout": bh,
                         **{wn: engine.metrics(_win(bench, a, b), _win(R["CASH"], a, b)) for wn, (a, b) in S["windows"].items()
                            if wn.startswith("report") or wn.startswith("replay")}},
           "reality_check_any_trial_beats_benchmark": rc, "selection_to_holdout_rank_corr": spearman,
           "pick": top5[0], "top5": top5, "family_best": fam_tab,
           "boards": {k: [{"id": r["id"], "name": r["name"], "sel_cagr": r["selection"]["cagr"], "sel_dd": r["selection"]["max_dd"],
                           "sel_sharpe": r["selection"]["sharpe"], "hold_cagr": r["holdout"].get("cagr"),
                           "hold_dd": r["holdout"].get("max_dd")} for r in v] for k, v in boards.items()},
           "best_in_holdout_posthoc": sorted([{"id": r["id"], "name": r["name"], "hold_cagr": r["holdout"].get("cagr"),
                                               "hold_dd": r["holdout"].get("max_dd"), "sel_cagr": r["selection"]["cagr"]}
                                              for r in eligible], key=lambda x: x["hold_cagr"] or -9, reverse=True)[:5]}
    for r in rows:
        r.pop("_family", None)
    trials_csv = pd.DataFrame([{"id": r["id"], "family": r["family"], "name": r["name"],
                                **{f"{wn}_{k}": r[wn].get(k) for wn in S["windows"] for k in ("cagr", "max_dd", "sharpe", "beta")},
                                "eligible": r in eligible} for r in rows])
    return _clean(out), trials_csv


def walk_forward(rows, series, series2, weights, missing, R, S, bench, n, var_sr, bh):
    """Round 2: each December pick the trial with the best trailing-120-month CAGR (worst fall within 25%), hold 12 months."""
    ids = [r["id"] for r in rows if r["_family"] != "reference"]
    N = pd.DataFrame({i: series[i] for i in ids})
    N2 = pd.DataFrame({i: series2[i] for i in ids})
    Mi = pd.DataFrame({i: missing[i] for i in ids})
    idx = R.index
    net, net2, picks, prev = pd.Series(np.nan, index=idx), pd.Series(np.nan, index=idx), [], None
    for t, per in enumerate(idx):
        if per.month != 12 or t < 120 or t + 1 >= len(idx):
            continue
        win = N.iloc[t - 119:t + 1]
        ok = (Mi.iloc[t - 119:t + 1].mean() <= 0.02) & win.notna().all()
        eq = (1 + win.loc[:, ok]).cumprod()
        dd = (eq / eq.cummax() - 1).min()
        cagr = eq.iloc[-1] ** (12 / 120) - 1
        cand = cagr[dd >= DD_USABLE]
        if cand.empty:
            continue
        best = cand.idxmax()
        hold = idx[t + 1:t + 13]
        net.loc[hold] = N.loc[hold, best]
        net2.loc[hold] = N2.loc[hold, best]
        if prev is not None and prev != best:
            sw = float((weights[best].loc[hold[0]] .reindex(weights[best].columns.union(weights[prev].columns), fill_value=0)
                        - weights[prev].loc[hold[0]].reindex(weights[best].columns.union(weights[prev].columns), fill_value=0)).abs().sum())
            net.loc[hold[0]] -= COST * sw
            net2.loc[hold[0]] -= COST2 * sw
        picks.append({"decided": str(per), "pick": best, "name": next(r["name"] for r in rows if r["id"] == best),
                      "trailing_cagr": float(cand.max())})
    out = {"picks": picks}
    for wn, (a, b) in S["windows"].items():
        seg = _win(net, a, b).dropna()
        out[wn] = engine.metrics(seg, _win(R["CASH"], a, b), _win(bench, a, b)) if len(seg) >= 12 else {}
    ha, hb = S["windows"]["holdout"]
    h = out["holdout"]
    x = (_win(net, ha, hb) - _win(bench, ha, hb)).dropna().to_numpy()
    p_hold = engine.bootstrap_mean_p(x)
    sel = out["selection"]
    d = engine.deflated_sharpe(sel["sr_monthly"], n + 1, var_sr, sel["months"], sel["skew"], sel["kurt"]) if sel else {"dsr": float("nan")}
    h2 = engine.metrics(_win(net2, ha, hb).dropna(), _win(R["CASH"], ha, hb)).get("cagr")
    out.update({"holdout_p_vs_bench": p_hold, "deflated_sharpe": d, "holdout_double_cost_cagr": h2,
                "checks": {"1 holdout CAGR above benchmark": h["cagr"] > bh["cagr"],
                           "2 holdout worst fall within 25%": h["max_dd"] >= DD_USABLE,
                           "3 holdout edge over benchmark p<0.05": p_hold < 0.05,
                           "4 deflated Sharpe >= 0.95": d["dsr"] >= 0.95,
                           "5 beats benchmark CAGR at double costs": (h2 or -1) > bh["cagr"]}})
    out["passes"] = all(out["checks"].values())
    return out


def main(argv=None):
    argv = argv or sys.argv[1:]
    cmd = argv[0] if argv else "run"
    if cmd != "run":
        print(__doc__)
        return 2
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    allres = {"generated": time.strftime("%Y-%m-%d"), "prereg": "tools/strategy_search/PREREG.md (commit 22e5d0d)",
              "costs": {"per_side": COST, "double": COST2}, "sets": {}}
    for k in SETS:
        res, csv = run_set(k)
        allres["sets"][k] = res
        csv.to_csv(OUT / f"trials_{k}.csv", index=False, float_format="%.5f")
        p = res["pick"]
        print(f"set {k}: {res['trials_total']} trials ({res['trials_eligible']} eligible, ~{res['effective_trials']} effective); "
              f"pick {p['id']} {p['name']}: sel CAGR {p['selection']['cagr']:.2%} DD {p['selection']['max_dd']:.1%}; "
              f"holdout CAGR {p['holdout']['cagr']:.2%} vs bench {res['benchmark']['holdout']['cagr']:.2%}; passes={p['passes']}")
        w = res["round2_walk_forward"]
        print(f"  round 2 walk-forward: holdout CAGR {w['holdout']['cagr']:.2%} DD {w['holdout']['max_dd']:.1%}; passes={w['passes']}")
    allres["trials_total"] = sum(s["trials_total"] for s in allres["sets"].values())
    (OUT / "results.json").write_text(json.dumps(allres, indent=1))
    print(f"done in {time.time() - t0:.0f}s -> {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
