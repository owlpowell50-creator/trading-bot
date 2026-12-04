"""
fb40_daytrade.py - Financial Brain 40.0, day-trading strategy competition (research only; never trades).

Every candidate is judged the same way, on the same 5-minute-bar kernels (out/daytrade_kernels.npz: net daily returns
on 1x notional, entry at the next bar's open, stops and targets inside the bar or at the open when gapped through,
flat at 15:55, 2 bp a round trip on ETFs and 4 bp on stocks):

  walk-forward  at each year-end census from 2016, a family's 10 best kernel x symbol combinations by their Sharpe
                ratio on all earlier data are held, equally weighted, through the next year; the chained 2017-2026
                record is out of sample for that selection rule (fixed in the FB40-PROTOCOL record before this ran)
  combinations  the pre-listed combinations only, built from walk-forward tracks and point-in-time filters
  model         a logistic regression (Type C learning) trained each year on earlier days only, used as a filter
  baselines     no-trade (cash; the paper account pays no interest), random entries (control), and the live rules'
                exact replays as in-sample references

Statistics: Sharpe, CAGR and worst fall of the 1x-notional track, win rate and profit factor on trading days,
expectancy per trade, trades a year, cost a year, Sharpe after doubling costs, yearly Sharpe, deflated Sharpe with
N = every track compared (protocol E2). Results go to state/fb40_daytrade.json and the challengers log.

  python -m tools.fb40_daytrade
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
from evolution.daytrade import FAMILIES, NPZ, load_kernels  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "state" / "fb40_daytrade.json"
MODELS = ROOT / "state" / "learn" / "models"
ETFS = ("SPY", "QQQ", "IWM", "DIA")
TOP = 10
N_PRIOR = 11                     # the 3 Dec family ranking's tracks (protocol E2 counts them too)
TAX_ST = 0.29


# ------------------------------------------------------------------------------------------------ helpers
def year_ends(dates):
    return [i for i in range(len(dates) - 1) if dates[i + 1][:4] != dates[i][:4]]


def walk_forward(K, keep, top=TOP, start_year="2016"):
    """keep(g, s) -> bool selects the eligible kernel x symbol combinations. Returns (daily return, daily trades, picks)."""
    R, Nn, av, dates = K["R"], K["N"], K["avail"], K["dates"]
    crt = K["cost_rt"]
    cells = [(g, s) for g in range(R.shape[0]) for s in range(R.shape[1]) if av[g, s] and keep(g, s)]
    if not cells:
        return None
    X = np.stack([R[g, s].astype(np.float64) for g, s in cells])          # (C, D)
    T = np.stack([Nn[g, s].astype(np.float64) for g, s in cells])
    CR = np.array([crt[s] for _, s in cells])
    c1, c2, ct = np.cumsum(X, 1), np.cumsum(X * X, 1), np.cumsum(T, 1)
    ret, trades, costs = np.zeros(len(dates)), np.zeros(len(dates)), np.zeros(len(dates))
    picks = []
    ends = [i for i in year_ends(dates) if dates[i][:4] >= start_year]
    for k, c in enumerate(ends):
        n = c + 1
        m = c1[:, c] / n
        sd = np.sqrt(np.maximum(c2[:, c] / n - m * m, 1e-18))
        score = np.where(ct[:, c] >= 20, m / sd, -np.inf)
        best = np.argsort(-score)[:top]
        best = [b for b in best if np.isfinite(score[b])]
        a, b_ = c + 1, (ends[k + 1] + 1 if k + 1 < len(ends) else len(dates))
        if best:
            ret[a:b_] = X[best, a:b_].mean(0)
            trades[a:b_] = T[best, a:b_].mean(0)
            costs[a:b_] = (T[best, a:b_] * CR[best][:, None]).mean(0)
        picks.append({"census": dates[c], "picked": [f"g{cells[i][0]} {K['symbols'][cells[i][1]]}" for i in best[:5]],
                      "trailing_sharpe_top": round(float(score[best[0]] * math.sqrt(252)), 2) if best else None})
    first = ends[0] + 1
    return {"ret": ret, "trades": trades, "costs": costs, "picks": picks, "first": first, "cells": len(cells)}


def trailing_vol(r, n=63):
    out = np.full(len(r), np.nan)
    c1, c2 = np.cumsum(np.r_[0, r]), np.cumsum(np.r_[0, r * r])
    for i in range(n, len(r)):
        m = (c1[i] - c1[i - n]) / n
        out[i] = math.sqrt(max((c2[i] - c2[i - n]) / n - m * m, 1e-18))            # uses days before i only
    return out


def risk_weights(r):
    v = trailing_vol(r)
    return np.clip(np.where(np.isfinite(v) & (v > 0), 0.01 / np.maximum(v, 1e-6), 0.0), 0, 10)   # 1% daily vol per leg


def equal_risk(tracks, costs=None):
    """Average of the tracks, each scaled by its own trailing volatility (known the day before). With `costs`, the
    same weights are applied to each track's cost series (for the double-cost test)."""
    ws = [risk_weights(r) for r in tracks]
    if costs is not None:
        return np.mean([w * c for w, c in zip(ws, costs)], 0)
    return np.mean([w * r for w, r in zip(ws, tracks)], 0)


def spy_features(K):
    """Point-in-time daily features for day d, from SPY/QQQ closes up to d-1 only."""
    syms = K["symbols"]
    z = np.load(NPZ_PATH, allow_pickle=False)
    dcr = z["daily_close_ret"].astype(np.float64)
    spy, qqq = np.nan_to_num(dcr[syms.index("SPY")]), np.nan_to_num(dcr[syms.index("QQQ")])
    D = len(spy)
    lvl = np.cumprod(1 + spy)
    F = np.full((D, 6), np.nan)
    for d in range(260, D):
        past = spy[:d]                                   # closes up to d-1
        v20 = past[-20:].std() * math.sqrt(252)
        vols = np.array([past[k - 20:k].std() for k in range(d - 252, d)]) * math.sqrt(252)
        F[d, 0] = (vols < v20).mean()                    # volatility percentile
        F[d, 1] = 1.0 if lvl[d - 1] > lvl[d - 200:d].mean() else -1.0
        r63 = lvl[d - 1] / lvl[d - 64] - 1
        F[d, 2] = r63 / (past[-252:].std() * math.sqrt(63) + 1e-9)
        F[d, 3] = past[-1] / (past[-20:].std() + 1e-9)
        F[d, 4] = (lvl[d - 1] / lvl[d - 6] - 1) / (past[-20:].std() * math.sqrt(5) + 1e-9)
        F[d, 5] = (np.prod(1 + qqq[d - 20:d]) - np.prod(1 + spy[d - 20:d])) / (past[-20:].std() * math.sqrt(20) + 1e-9)
    return F, spy


FEATURES = ["SPY 20-day volatility percentile (252 days)", "SPY above its 200-day average (+1/-1)",
            "SPY 63-day return z-score", "SPY previous-day return / 20-day vol", "SPY 5-day return z-score",
            "QQQ minus SPY 20-day return z-score"]


def logistic_fit(X, y, l2=1.0, iters=50):
    """Newton-Raphson logistic regression with an L2 penalty (intercept unpenalised)."""
    Xb = np.c_[np.ones(len(X)), X]
    w = np.zeros(Xb.shape[1])
    P = np.eye(Xb.shape[1]) * l2
    P[0, 0] = 0
    for _ in range(iters):
        p = 1 / (1 + np.exp(-Xb @ w))
        g = Xb.T @ (p - y) + P @ w
        H = (Xb * (p * (1 - p))[:, None]).T @ Xb + P
        step = np.linalg.solve(H, g)
        w -= step
        if np.abs(step).max() < 1e-8:
            break
    return w


def model_filter(K, base, F, dates, version="v1", log=print):
    """Type C: train on earlier days only (expanding window, retrained each year), predict the next year's days.
    Label: the base track's day return > 0, on days it traded. Trade the base only when P(win) > 0.5."""
    trades = base["trades"]
    ret = base["ret"]
    mask = np.zeros(len(dates))
    fits = []
    ends = year_ends(dates)
    for k, c in enumerate(ends):
        if dates[c][:4] < "2016":
            continue
        a, b = c + 1, (ends[k + 1] + 1 if k + 1 < len(ends) else len(dates))
        tr = np.array([d for d in range(c + 1) if trades[d] > 0 and np.all(np.isfinite(F[d]))])
        if len(tr) < 150:
            mask[a:b] = 1.0                                    # not enough history to train: trade as the base does
            fits.append({"trained_through": dates[c], "n": int(len(tr)), "note": "too few days: no filter"})
            continue
        mu, sd = F[tr].mean(0), F[tr].std(0) + 1e-9
        X, y = (F[tr] - mu) / sd, (ret[tr] > 0).astype(float)
        w = logistic_fit(X, y)
        for d in range(a, b):
            if np.all(np.isfinite(F[d])):
                p = 1 / (1 + math.exp(-(w[0] + ((F[d] - mu) / sd) @ w[1:])))
                mask[d] = 1.0 if p > 0.5 else 0.0
        p_in = 1 / (1 + np.exp(-(np.c_[np.ones(len(X)), X] @ w)))
        fits.append({"trained_through": dates[c], "n": int(len(tr)), "weights": [round(float(x), 4) for x in w],
                     "feature_mean": [round(float(x), 4) for x in mu], "feature_sd": [round(float(x), 4) for x in sd],
                     "in_sample_accuracy": round(float(((p_in > 0.5) == (y > 0.5)).mean()), 3),
                     "base_rate": round(float(y.mean()), 3)})
    MODELS.mkdir(parents=True, exist_ok=True)
    store = {"model": f"orb-pair-regime-filter@{version}", "kind": "logistic regression, L2 = 1, Newton-Raphson",
             "features": FEATURES, "label": "ORB pair family walk-forward track: day return > 0 on days it traded",
             "training": "expanding window, retrained at each year-end on earlier days only; the holdout years are predicted, "
                         "never trained on", "fits": fits, "created": now_utc(), "status": "challenger (not deployed)"}
    path = MODELS / f"orb-pair-regime-filter_{version}.json"      # no at-sign in file names: the secrets scan would read them as email addresses
    if not path.exists():                                   # the model store never overwrites a version
        path.write_text(json.dumps(store, indent=1))
    return {"ret": ret * mask, "trades": trades * mask, "costs": base["costs"] * mask, "first": base["first"],
            "model_path": str(path.relative_to(ROOT)),
            "traded_share": float(mask[base["first"]:].mean())}


def vol_regime_mask(spy):
    D = len(spy)
    m = np.zeros(D)
    for d in range(272, D):
        past = spy[:d]
        v20 = past[-20:].std()
        med = np.median([past[k - 20:k].std() for k in range(d - 252, d)])
        m[d] = 1.0 if v20 > med else 0.0
    return m


def metrics(name, ret, trades, costs, dates, first, n_trials, kind, note=""):
    r = ret[first:]
    t = trades[first:]
    c = costs[first:]
    ds = dates[first:]
    rl = [float(x) for x in r]
    st = E.stats(rl)
    yrs = {}
    for d, x in zip(ds, rl):
        yrs.setdefault(d[:4], []).append(x)
    yearly = {y: (None if E.sharpe(v) is None else round(E.sharpe(v), 2)) for y, v in sorted(yrs.items())}
    yret = {y: round(E.total_return(v), 4) for y, v in sorted(yrs.items())}
    tdays = t > 0
    gains, losses = r[tdays & (r > 0)].sum(), -r[tdays & (r < 0)].sum()
    n_tr = float(t.sum())
    years = len(r) / 252
    dbl = [float(x) for x in r - c]
    after_tax = []
    for y, v in sorted(yrs.items()):
        g = E.total_return(v)
        after_tax.append(g * (1 - TAX_ST) if g > 0 else g)
    at_cagr = (np.prod([1 + x for x in after_tax]) ** (1 / max(years, 1e-9)) - 1) if after_tax else None
    hi = [x for x, d in zip(rl, range(first, len(dates))) if VOLMASK[d] > 0]
    lo = [x for x, d in zip(rl, range(first, len(dates))) if VOLMASK[d] == 0]
    return {"name": name, "kind": kind, "note": note, "period": [ds[0], ds[-1]], "days": len(rl),
            "sharpe": st["sharpe"], "cagr": st["cagr"], "total": st["total"], "maxdd": st["maxdd"],
            "win_rate_trading_days": round(float((r[tdays] > 0).mean()), 3) if tdays.any() else None,
            "profit_factor": round(float(gains / losses), 3) if losses > 0 else None,
            "expectancy_per_trade_bp": round(float(r.sum() / n_tr * 1e4), 2) if n_tr > 0 else None,
            "trades_per_year": round(n_tr / years, 1), "cost_per_year": round(float(c.sum() / years), 4),
            "sharpe_double_costs": None if E.sharpe(dbl) is None else round(E.sharpe(dbl), 3),
            "yearly_sharpe": yearly, "yearly_return": yret,
            "positive_years": sum(1 for v in yret.values() if v > 0), "years": len(yret),
            "worst_year": min(yret.values()) if yret else None,
            "after_tax_cagr_approx": None if at_cagr is None else round(float(at_cagr), 4),
            "sharpe_high_vol_days": None if E.sharpe(hi) is None else round(E.sharpe(hi), 2),
            "sharpe_low_vol_days": None if E.sharpe(lo) is None else round(E.sharpe(lo), 2),
            "deflated_sharpe": None if E.deflated_sharpe(rl, n_trials) is None else round(E.deflated_sharpe(rl, n_trials), 3),
            "n_trials": n_trials}


NPZ_PATH = NPZ
VOLMASK = None


def run(npz=NPZ, log=print):
    global NPZ_PATH, VOLMASK
    NPZ_PATH = Path(npz)
    K = load_kernels(NPZ_PATH)
    z = np.load(NPZ_PATH, allow_pickle=False)
    K["cost_rt"] = z["cost_rt"].astype(np.float64)
    dates, syms, G = K["dates"], K["symbols"], K["G"]
    fam = [f for f, _ in G]
    F, spy = spy_features(K)
    VOLMASK = vol_regime_mask(spy)
    etf = {syms.index(s) for s in ETFS}

    tracks = {}

    def add(name, wf, kind, note=""):
        if wf is None:
            return
        cst = wf["costs"] if "costs" in wf else wf["trades"] * 0.0002
        tracks[name] = {"ret": wf["ret"], "trades": wf["trades"], "costs": cst, "first": wf["first"],
                        "kind": kind, "note": note, "picks": wf.get("picks"), "cells": wf.get("cells")}

    # ---- the 11 families, walk-forward
    fam_tracks = {}
    for f in FAMILIES:
        wf = walk_forward(K, lambda g, s, f=f: fam[g] == f)
        if wf is not None:
            fam_tracks[f] = wf
            add(f"{f} (walk-forward)", wf, "family", "the family's 10 best combinations on earlier data, held a year")
            log(f"{f}: {wf['cells']} combinations")
    # ---- pre-listed combinations
    first = fam_tracks["ORB_PAIR"]["first"]
    op = fam_tracks["ORB_PAIR"]
    add("C1 ORB pair + volatility regime", {"ret": op["ret"] * VOLMASK, "trades": op["trades"] * VOLMASK,
                                            "costs": op["costs"] * VOLMASK, "first": first},
        "combination", "ORB pair walk-forward track, traded only when SPY's 20-day volatility is above its 1-year median (known the day before)")
    vt = fam_tracks["VWAP_TREND"]
    add("C2 ORB pair + VWAP trend (equal risk)", {"ret": equal_risk([op["ret"], vt["ret"]]),
        "trades": (op["trades"] + vt["trades"]) / 2, "costs": equal_risk([op["ret"], vt["ret"]], [op["costs"], vt["costs"]]), "first": first}, "combination",
        "both walk-forward tracks, each scaled by its trailing 63-day volatility")
    im = walk_forward(K, lambda g, s: fam[g] == "INTRADAY_MOMENTUM" and s in etf)
    if im:
        add("C3 intraday momentum + volatility regime + ETFs only", {"ret": im["ret"] * VOLMASK, "trades": im["trades"] * VOLMASK,
            "costs": im["costs"] * VOLMASK, "first": im["first"]}, "combination", "momentum kernels on SPY/QQQ/IWM/DIA, high-volatility days only")
    vr = walk_forward(K, lambda g, s: fam[g] == "VWAP_REVERT" and s in etf and G[g][1].get("repeats") == 1)
    add("C4 VWAP mean reversion + cost filter", vr, "combination", "ETFs only (2 bp), at most one trade a day")
    bt = walk_forward(K, lambda g, s: fam[g] == "ORB" and s in etf and G[g][1].get("trend") is True)
    add("C5 breakout + trend confirmation", bt, "combination", "single-symbol opening-range breakouts on ETFs, with the 20-day trend")
    mf = model_filter(K, op, F, dates, log=log)
    add("C6 ORB pair + trained regime filter (Type C)", mf, "model", f"logistic regression retrained yearly; trades {mf['traded_share']:.0%} of days")
    add("C7 all families, equal risk", {"ret": equal_risk([w["ret"] for w in fam_tracks.values()]),
        "trades": np.mean([w["trades"] for w in fam_tracks.values()], 0),
        "costs": equal_risk([w["ret"] for w in fam_tracks.values()], [w["costs"] for w in fam_tracks.values()]), "first": first},
        "combination",
        "every family's walk-forward track, each scaled by its trailing volatility")
    # ---- baselines and the live rules (references)
    tracks["B0 no trade (cash)"] = {"ret": np.zeros(len(dates)), "trades": np.zeros(len(dates)), "costs": np.zeros(len(dates)),
                                    "first": first, "kind": "baseline", "note": "the paper account pays no interest on cash"}
    lo = K["live_orb_pair"].astype(np.float64)
    tracks["B2 live ORB pair rule (exact replay, in-sample)"] = {"ret": lo, "trades": (lo != 0).astype(float), "costs": np.zeros(len(dates)),
        "first": first, "kind": "current", "note": "chosen on 2016-2026 from 57 variants: a reference, not out-of-sample evidence; costs inside"}
    ls = K["live_skill_core"].astype(np.float64)
    tracks["B3 live skill pack core (exact replay)"] = {"ret": ls, "trades": (ls != 0).astype(float), "costs": np.zeros(len(dates)),
        "first": first, "kind": "current", "note": "the live news filter and time machine cannot be replayed; costs inside"}

    n_trials = len([t for t in tracks.values() if t["kind"] in ("family", "combination", "model")]) + N_PRIOR
    rows = []
    for name, t in tracks.items():
        if t["kind"] == "baseline":
            rows.append({"name": name, "kind": "baseline", "note": t["note"], "sharpe": 0.0, "cagr": 0.0, "maxdd": 0.0,
                         "deflated_sharpe": None, "period": [dates[first], dates[-1]]})
            continue
        rows.append(metrics(name, t["ret"], t["trades"], t["costs"], dates, t["first"], n_trials, t["kind"], t["note"]))
    rows.sort(key=lambda x: -(x.get("sharpe") or -9))
    # ---- protocol checks E1-E5 (E6 risk review below for the leader, E7 prospective)
    for x in rows:
        if x["kind"] == "baseline":
            continue
        x["E1_out_of_sample"] = x["kind"] in ("family", "combination", "model") and x["years"] >= 10
        x["E2_luck_adjusted"] = (x["deflated_sharpe"] or 0) >= 0.95
        x["E3_beats_no_trade"] = (x["sharpe"] or 0) > 0 and (x["cagr"] or 0) > 0
        x["E4_risk_limits"] = None          # judged at live size in the risk review
        x["E5_costs_and_bad_years"] = (x["sharpe_double_costs"] or -1) > 0 and (x["worst_year"] or -1) > -0.25
        x["eligible"] = bool(x["E1_out_of_sample"] and x["E2_luck_adjusted"] and x["E3_beats_no_trade"] and x["E5_costs_and_bad_years"])
    best_oos = next((x for x in rows if x.get("E1_out_of_sample")), None)
    # independent risk review of the best out-of-sample candidate (walk-forward: no data leakage by construction)
    sp = E.splits(dates, "2020-12-31", "2022-12-31")
    bt_ = tracks[best_oos["name"]]
    rr = E.risk_review([float(v) for v in bt_["ret"]], [float(v) for v in tracks["B2 live ORB pair rule (exact replay, in-sample)"]["ret"]],
                       dates, sp, {"symbols": ["(walk-forward picks)"], "n_trials": n_trials, "selection": "predefined",
                                   "selection_note": "walk-forward selection on earlier data only",
                                   "extra_cost_series": [float(v) for v in bt_["costs"]], "declared_changes": [], "actual_changes": [],
                                   "max_drawdown_limit": -0.20})
    H = holdout_log()
    E.touch_holdout(H, f"daytrade_kernels@{dates[-1]}", sp["bounds"]["test"], "day-trader (any kernel)", "fb40-competition",
                    "Financial Brain 40.0 walk-forward tracks 2017-2026 (all families and combinations)")
    res = {"generated": now_utc(), "dataset": f"daytrade_kernels@{dates[-1]}", "protocol": "FB40-PROTOCOL", "n_trials": n_trials,
           "selection_rule": f"yearly census from 2016: the {TOP} best kernel x symbol combinations of a family by Sharpe on earlier data",
           "rows": rows, "best_out_of_sample": best_oos["name"], "risk_review_best": rr,
           "eligible": [x["name"] for x in rows if x.get("eligible")],
           "blocked": {"statistical arbitrage": "no pair-spread kernel exists; it needs a new kernel built from the raw bars in the GitHub "
                                                "research job (the bars are not in this workspace)",
                       "liquidity-aware sizing": "every symbol is a large, liquid ETF or stock; no volume-capacity model in the kernels"},
           "model_store": mf["model_path"],
           "picks": {k: v.get("picks") for k, v in tracks.items() if v.get("picks")}}
    OUT.write_text(json.dumps(res, indent=1, default=float))
    C = challengers_log()
    C.append("competition_result", f"FB40-DT@{dates[-1]}", {"bot": "day-trader", "n_trials": n_trials, "eligible": res["eligible"],
             "best_out_of_sample": res["best_out_of_sample"], "risk_review_best_pass": rr["pass"],
             "table": [{k: x.get(k) for k in ("name", "kind", "sharpe", "cagr", "maxdd", "deflated_sharpe", "sharpe_double_costs",
                                                "positive_years", "years", "eligible")} for x in rows]},
             "tools/fb40_daytrade.py", ref="FB40-PROTOCOL")
    return res


if __name__ == "__main__":
    r = run()
    for x in r["rows"]:
        print(f"{x['name'][:52]:52s} {x['kind']:11s} SR {x.get('sharpe') or 0:+.2f} CAGR {(x.get('cagr') or 0):+.3f} DD {(x.get('maxdd') or 0):.3f} "
              f"DSR {x.get('deflated_sharpe')} 2xC {x.get('sharpe_double_costs')} yrs+ {x.get('positive_years')}/{x.get('years')} "
              f"E {x.get('eligible')}")
    print("eligible:", r["eligible"], "| best OOS:", r["best_out_of_sample"], "| risk review pass:", r["risk_review_best"]["pass"])
