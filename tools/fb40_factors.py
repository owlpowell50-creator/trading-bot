"""
fb40_factors.py - Financial Brain 40.0 addendum: the stock-factor candidates, judged like the long-term candidates
(research only; never trades).

The comparison that was BLOCKED on 4 Dec. Rules recorded before any data was built (challengers log FB40-PROTOCOL-A1);
data from tools/factor_data.py in GitHub (state/fb40_factors.json: derived monthly returns only, no prices):
  F1 quality + value + free cash flow, F2 growth + profitability + resilience, F3 low volatility: the top 20% of the
  1,000 most traded US common stocks (delisted ones included where matched to an SEC filer), equal weight, monthly,
  20 bp per unit of turnover, January 2017 - November 2026. Nothing is fitted, so the whole window is out of sample for
  the rules; but it is 10 years, not the 28 of the fund tracks, and survivorship is reduced, not removed.

Same statistics as tools/fb40_longterm.py (Sharpe of returns above T-bills, CAGR, worst fall, worst calendar year),
deflated Sharpe with N = the 37 long-term tracks compared on 4 Dec + these 3, and checks E1-E5 against the S&P 500 fund
over the SAME months. Every look at the window is registered in the holdout log, including the first run that had the
tag-merge bug.

  python -m tools.fb40_factors
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bot.learn import evaluate as E  # noqa: E402
from bot.learn.core import challengers_log, holdout_log, now_utc  # noqa: E402
from evolution.data import load  # noqa: E402
from evolution.metrics import deflated_sharpe  # noqa: E402
from evolution.ranking import track_stats  # noqa: E402
from tools.fb40_longterm import mix, monthly  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "state" / "fb40_factors.json"
OUT = ROOT / "state" / "fb40_factors_eval.json"
DD_LIMIT = -0.25
FACTORS = ["F1 quality + value + free cash flow", "F2 growth + profitability + resilience", "F3 low volatility"]


def run(log=print, prior_looks=None):
    F = json.loads(DATA.read_text())
    T = json.load(open(ROOT / "evolution" / "tracks.json"))
    months = T["months"]
    m = load("1990-01-01")
    R, cash = monthly(m, months)
    lab = {mm[:7]: i for i, mm in enumerate(months) if len(mm) == 10 and mm[8:] != "01"}   # month-end rows only
    win = np.zeros(len(months), bool)
    tracks = {}
    for name, vals in F["tracks"].items():
        a = np.full(len(months), np.nan)
        for mo, v in zip(F["months"], vals):
            if mo in lab and v is not None:
                a[lab[mo]] = v
                win[lab[mo]] = True
        tracks[name] = a
    first, last = F["months"][0], F["months"][-1]
    cut = lambda x: np.where(win, x, np.nan)  # noqa: E731
    fams = {k: np.array([np.nan if v is None else v for v in vals], float) for k, vals in T["pre"].items()}
    syms = m.symbols
    refs = {
        "P1 S&P 500 fund (buy and hold)": cut(mix(R, syms, {"VFINX": 1.0}, 0.0)),
        "P2 60/40 (S&P 500 fund / 5-10y Treasuries)": cut(mix(R, syms, {"VFINX": 0.6, "VFITX": 0.4})),
        "livecore (family walk-forward): the long-term rule's family": cut(fams["livecore"]),
        "tech (family walk-forward): best long-term family on 4 Dec": cut(fams["tech"]),
        "EW universe (all 1,000)": tracks["EW universe (all 1,000)"],
        "SPY (Alpaca, dividends reinvested)": tracks["SPY"],
    }
    prev = json.loads((ROOT / "state" / "fb40_longterm.json").read_text())
    n_trials = int(prev["n_trials"]) + len(FACTORS)
    bench = refs["P1 S&P 500 fund (buy and hold)"]
    bstats = track_stats(bench, cash, None)
    H = holdout_log()
    dataset, period = f"fb40_factors@{last}", (first, last)
    for who, purpose in (prior_looks or []):                     # earlier looks at this window, registered first
        E.touch_holdout(H, dataset, period, "long-term (stock factors)", who, purpose)
    E.touch_holdout(H, dataset, period, "long-term (stock factors)", "fb40-competition",
                    "Financial Brain 40.0 addendum: F1-F3 stock-factor tracks, 2017-2026 (corrected data)")
    looks = E.holdout_touches(H, dataset, period, "long-term (stock factors)")
    rows = []
    for name, r in list({k: tracks[k] for k in FACTORS}.items()) + list(refs.items()):
        st = track_stats(r, cash, bench)
        if st is None:
            continue
        x = r[np.isfinite(r)]
        ys = {}
        for d, v in zip([months[i] for i in np.where(np.isfinite(r))[0]], x):
            ys.setdefault(d[:4], []).append(v)
        yret = {y: float(np.prod(1 + np.array(v)) - 1) for y, v in ys.items()}
        row = {"name": name, "kind": "factor" if name in FACTORS else "reference",
               **{k: (round(v, 4) if isinstance(v, float) else v) for k, v in st.items()},
               "deflated_sharpe": round(float(deflated_sharpe([st["sharpe"]], [st["months"]], n_trials)[0]), 3),
               "worst_year": round(min(yret.values()), 4), "positive_years": sum(1 for v in yret.values() if v > 0),
               "years": len(yret), "yearly_return": {y: round(v, 4) for y, v in sorted(yret.items())}}
        if row["kind"] == "factor":
            row["E1_out_of_sample"] = True          # fixed rules, nothing fitted; 10 years only (see caveats)
            row["E2_luck_adjusted"] = row["deflated_sharpe"] >= 0.95
            row["E3_beats_benchmark"] = row["sharpe"] >= bstats["sharpe"] - 1e-9
            row["E4_risk_limit"] = row["maxdd"] > DD_LIMIT
            row["E5_bad_years"] = row["worst_year"] > -0.25
            row["eligible"] = all(row[k] for k in ("E1_out_of_sample", "E2_luck_adjusted", "E3_beats_benchmark",
                                                    "E4_risk_limit", "E5_bad_years"))
            row["holdout_looks"] = looks
            row["recommendable"] = row["eligible"] and looks <= 1
        rows.append(row)
    d = F["diagnostics"]
    mt = F["matching"]
    caveats = [
        f"10 years ({first} to {last}), not the 28 years of the fund tracks: a shorter test, dominated by one long rally "
        "led by the largest US companies",
        f"survivorship reduced, not removed: {mt['matched_name']} delisted stocks matched an SEC filer by name; "
        f"{mt['unmatched_inactive']} delisted listings did not match and are missing; delisted stocks in the universe in "
        f"January 2017: {d['inactive_in_universe'].get('2017')} of 1,000",
        "delisting returns are only what the last trades show (no CRSP-style delisting returns)",
        "dividends enter through Alpaca's adjusted prices; SPY is the same adjusted series",
        f"market value needs shares outstanding from SEC filings; {d['value_inputs_dropped_turnover_check']} stock-months had a "
        "share count inconsistent with trading volume (often a second share class) and lost their value inputs",
        "banks and others without gross profit cannot be scored on F1 or F2 (they stay in the universe)",
    ]
    res = {"generated": now_utc(), "protocol": "FB40-PROTOCOL-A1", "dataset": dataset, "window": [first, last],
           "n_trials": n_trials, "holdout_looks": looks,
           "benchmark": {"name": "P1 S&P 500 fund (buy and hold)", **{k: round(v, 4) for k, v in bstats.items()}},
           "rows": rows, "eligible": [x["name"] for x in rows if x.get("eligible")],
           "recommendable": [x["name"] for x in rows if x.get("recommendable")],
           "scored_per_year": d["scored"], "universe_per_year": d["universe"], "turnover": d["turnover"],
           "matching": mt, "caveats": caveats, "data_generated": F.get("generated")}
    OUT.write_text(json.dumps(res, indent=1))
    challengers_log().append("competition_result", f"FB40-FACTORS@{last}",
                             {"bot": "long-term", "family": "single-stock factors (F1-F3)", "n_trials": n_trials,
                              "eligible": res["eligible"], "holdout_looks": looks,
                              "table": [{k: x.get(k) for k in ("name", "kind", "sharpe", "cagr", "maxdd", "deflated_sharpe",
                                                                 "excess_vs_bench_pa", "p_vs_bench", "worst_year", "eligible")}
                                        for x in rows]},
                             "tools/fb40_factors.py", ref="FB40-PROTOCOL-A1")
    return res


if __name__ == "__main__":
    r = run()
    print("window", r["window"], "N", r["n_trials"], "looks", r["holdout_looks"])
    for x in r["rows"]:
        print(f"{x['name'][:58]:58s} SR {x['sharpe']:+.2f} CAGR {x['cagr']:+.3f} vol {x['vol']:.3f} DD {x['maxdd']:.3f} "
              f"DSR {x['deflated_sharpe']:.3f} vsSPX {x.get('excess_vs_bench_pa', 0):+.3f} worstY {x['worst_year']:+.3f} "
              f"E {x.get('eligible', '-')}")
    print("eligible:", r["eligible"])
