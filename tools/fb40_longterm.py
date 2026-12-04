"""
fb40_longterm.py - Financial Brain 40.0, long-term strategy competition (research only; never trades).

Candidates, all on the same monthly out-of-sample window (1999-2026) as the 3 Dec family ranking:
  the 34 family walk-forward tracks of the long-term ecosystem (evolution/tracks.json: at every two-yearly census a
  family's 10 best bots on earlier data are held to the next census; rule written before the results), plus passive
  tracks built here from the same fund data (data/universe.csv): the S&P 500 fund, 60/40 and an equal-weight
  seven-asset-class mix (the live rule's universe, proxies before the ETFs existed). The live rule's own backtest is
  shown as an in-sample reference only (it was chosen on this history).

Same statistics as the ranking (Sharpe of returns above T-bills, CAGR, worst fall), the deflated Sharpe with
N = every track compared (protocol E2), and the protocol checks E1-E5. Single-stock factor strategies (quality,
value, free cash flow, return on capital, leverage, earnings quality) are BLOCKED: see BLOCKED below.

  python -m tools.fb40_longterm
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bot.learn.core import challengers_log, now_utc  # noqa: E402
from evolution.data import load  # noqa: E402
from evolution.metrics import deflated_sharpe  # noqa: E402
from evolution.ranking import track_stats  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "state" / "fb40_longterm.json"
DD_LIMIT = -0.25
BLOCKED = {
    "single-stock factor investing (quality, value, quality at a reasonable price, earnings quality, free cash flow, return on "
    "capital, leverage, revenue growth)": "the owner's point-in-time warehouse has SEC fundamentals filed since 2009 for 4,110 "
    "companies, but prices only from 4 Nov 2024 (two years), no delisted companies (survivorship bias) and no historical index "
    "membership (warehouse.db data_limitations). A two-year, survivorship-biased test cannot meet E1 and would not be comparable "
    "with the 28-year fund tracks. Fund-based proxies (value, growth, dividend, multi-factor, defensive, compounder, large-cap) "
    "are in the family tracks instead.",
}


def monthly(m, months):
    """Month returns of every asset and of T-bills between consecutive month-end dates in `months`."""
    pos = {d: i for i, d in enumerate(m.dates)}
    idx = [pos.get(d) for d in months]
    R = np.full((len(months), len(m.symbols)), np.nan)
    C = np.full(len(months), np.nan)
    for k in range(1, len(months)):
        a, b = idx[k - 1], idx[k]
        if a is None or b is None:
            continue
        R[k] = np.prod(1 + m.rets[a + 1:b + 1], 0) - 1
        R[k][~m.avail[b]] = np.nan
        C[k] = np.prod(1 + m.cash[a + 1:b + 1]) - 1
    return R, C


def mix(R, syms, weights, cost_bp=2.0):
    """Monthly rebalanced fixed mix over the assets available that month (weights renormalised)."""
    j = [syms.index(s) for s in weights]
    w0 = np.array(list(weights.values()), float)
    out = np.full(R.shape[0], np.nan)
    prev = None
    for k in range(R.shape[0]):
        r = R[k, j]
        ok = np.isfinite(r)
        if not ok.any():
            continue
        w = np.where(ok, w0, 0)
        w = w / w.sum()
        turn = 0.0 if prev is None else np.abs(w - prev).sum()
        out[k] = float(np.nansum(w * np.nan_to_num(r))) - turn * cost_bp / 1e4
        drift = w * (1 + np.nan_to_num(r))
        prev = drift / drift.sum() if drift.sum() > 0 else w
    return out


def run(log=print):
    T = json.load(open(ROOT / "evolution" / "tracks.json"))
    months = T["months"]
    m = load("1990-01-01")
    R, cash = monthly(m, months)
    fams = {k: np.array([np.nan if v is None else v for v in vals], float) for k, vals in T["pre"].items()}
    oos = np.isfinite(fams["livecore"])
    first = int(np.argmax(oos))
    window = np.zeros(len(months), bool)
    window[first:] = True
    syms = m.symbols
    passive = {
        "P1 S&P 500 fund (buy and hold)": mix(R, syms, {"VFINX": 1.0}, 0.0),
        "P2 60/40 (S&P 500 fund / 5-10y Treasuries)": mix(R, syms, {"VFINX": 0.6, "VFITX": 0.4}),
        "P3 equal-weight 7 asset classes (the live rule's universe)": mix(R, syms, {"VFINX": 1, "VGTSX": 1, "VFITX": 1, "VUSTX": 1,
                                                                                  "VGSIX": 1, "GC=F": 1, "DBC": 1}),
    }
    tracks = {f"{k} (family walk-forward)": np.where(window, v, np.nan) for k, v in fams.items()}
    tracks.update({k: np.where(window, v, np.nan) for k, v in passive.items()})
    n_trials = len(tracks)
    bench = tracks["P1 S&P 500 fund (buy and hold)"]
    bstats = track_stats(bench, cash, None)
    rows = []
    for name, r in tracks.items():
        st = track_stats(r, cash, bench)
        if st is None:
            continue
        st["deflated_sharpe"] = round(float(deflated_sharpe([st["sharpe"]], [st["months"]], n_trials)[0]), 3)
        x = r[np.isfinite(r)]
        ys = {}
        for d, v in zip([d for d, ok in zip(months, np.isfinite(r)) if ok], x):
            ys.setdefault(d[:4], []).append(v)
        yret = {y: float(np.prod(1 + np.array(v)) - 1) for y, v in ys.items()}
        row = {"name": name, "kind": "passive" if name.startswith("P") else "family", **{k: (round(v, 4) if isinstance(v, float) else v)
                                                                                     for k, v in st.items()},
               "worst_year": round(min(yret.values()), 4), "positive_years": sum(1 for v in yret.values() if v > 0), "years": len(yret)}
        row["E1_out_of_sample"] = row["kind"] == "family" or row["kind"] == "passive"     # passive mixes have nothing to fit
        row["E2_luck_adjusted"] = row["deflated_sharpe"] >= 0.95
        row["E3_beats_benchmark"] = row["sharpe"] >= bstats["sharpe"] - 1e-9
        row["E4_risk_limit"] = row["maxdd"] > DD_LIMIT
        row["E5_bad_years"] = row["worst_year"] > -0.25
        row["eligible"] = all(row[k] for k in ("E1_out_of_sample", "E2_luck_adjusted", "E3_beats_benchmark", "E4_risk_limit", "E5_bad_years"))
        rows.append(row)
    rows.sort(key=lambda x: -x["sharpe"])
    E = json.load(open(ROOT / "state" / "evolution.json"))
    ref = E["ranking"]["pre_tax"]["reference"]
    res = {"generated": now_utc(), "window": [months[first], months[-1]], "months": int(window.sum()), "n_trials": n_trials,
           "benchmark": {"name": "P1 S&P 500 fund (buy and hold)", **{k: round(v, 4) for k, v in bstats.items()}},
           "rows": rows, "in_sample_reference": ref, "blocked": BLOCKED,
           "eligible": [x["name"] for x in rows if x["eligible"]],
           "best_out_of_sample": next(x["name"] for x in rows if x["kind"] == "family"),
           "best_within_risk_limit": next((x["name"] for x in rows if x["E4_risk_limit"] and x["E3_beats_benchmark"]), None)}
    OUT.write_text(json.dumps(res, indent=1))
    C = challengers_log()
    C.append("competition_result", f"FB40-LT@{months[-1]}", {"bot": "long-term", "n_trials": n_trials, "eligible": res["eligible"],
             "best_out_of_sample": res["best_out_of_sample"], "best_within_risk_limit": res["best_within_risk_limit"],
             "table": [{k: x.get(k) for k in ("name", "kind", "sharpe", "cagr", "maxdd", "deflated_sharpe", "excess_vs_bench_pa",
                                                "p_vs_bench", "worst_year", "eligible")} for x in rows]},
             "tools/fb40_longterm.py", ref="FB40-PROTOCOL")
    return res


if __name__ == "__main__":
    r = run()
    print("window", r["window"], r["months"], "months; trials", r["n_trials"])
    for x in r["rows"][:16] + [x for x in r["rows"] if x["kind"] == "passive"]:
        print(f"{x['name'][:58]:58s} SR {x['sharpe']:+.2f} CAGR {x['cagr']:+.3f} DD {x['maxdd']:.3f} DSR {x['deflated_sharpe']:.3f} "
              f"vsSPX {x.get('excess_vs_bench_pa', 0):+.3f} p {x.get('p_vs_bench', 0):.2f} worstY {x['worst_year']:+.3f} "
              f"E3 {x['E3_beats_benchmark']} E4 {x['E4_risk_limit']} elig {x['eligible']}")
    print("eligible:", r["eligible"], "| best OOS:", r["best_out_of_sample"], "| best within risk limit:", r["best_within_risk_limit"])
