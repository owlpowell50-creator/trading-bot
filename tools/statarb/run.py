"""One registered experiment: residual mean reversion across S&P 500 stocks, through the evidence pipeline. Research only.

  1. memory check (tools.loop.memory): a dead idea is not run again
  2. s-scores for both factor models (model.compute), every day from data up to that day
  3. the grid (factor model x entry level = 6 books) back-tested on the same days, net of costs and borrow (book.py)
  4. walk-forward choice: each year from FIRST_WF_YEAR to 2020 uses the grid point with the best SMOOTHED Sharpe over
     cash on the years before it (tools.loop.surface, the research loop's rule); after 2020 the pick is frozen, so
     validation 2021-2022 and the holdout 2023 to 28 Nov 2025 choose nothing. A switch between grid points is charged
     as closing one book and opening the other.
  5. protocol registered on tools.evidence before the evaluation; evaluated once (deflated Sharpe at the family and
     repository-wide trial counts, minimum track record, bootstrap, PBO over the grid, regimes, cost sensitivity, the
     independent risk review); the holdout look goes to state/learn/holdout.jsonl
  6. the measures Oliver asked for: half-life, turnover, costs, capacity, beta to SPY and to the sector ETFs
  7. Dec 2025 onward replayed with the frozen pick, reported only (owner's rule of 9 Dec 2026)
  8. the experiment goes to the research loop's memory log and the verdict to the hypothesis ledger (dead or testing)
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

from tools import evidence as EV
from tools.evidence import bar
from tools.loop import memory as M
from tools.loop import surface as SF

from . import book as B
from . import costs as C
from . import data as D
from . import model as MD

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "state" / "statarb"
START = "2007-07-02"                 # the loop's START: every ETF and BIL trade; 18 months of warm-up before it
LAST_USABLE = "2025-11-28"
HOLDOUT = ("2023-01-01", LAST_USABLE)
FIRST_WF_YEAR = 2010
GRID = {"method": ["etf", "pca"], "s_open": [1.0, 1.25, 1.5]}
PARAMS = {"method": "pca", "s_open": 1.25}            # the paper's own (its best results were the PCA model)
FAMILY = "statarb:residual-ou"
SWITCH_BPS = 6.0                                      # closing one book and opening another: ~ spread + small impact
CAPITALS = (1e5, 1e6, 1e7, 5e7, 1e8, 2.5e8, 5e8, 1e9)
IDEA = ("Statistical arbitrage across S&P 500 stocks: residual returns after market and sector factors (ETF "
        "regressions or PCA), modelled as Ornstein-Uhlenbeck; trade the s-score long the underpriced and short the "
        "overpriced, hedged market- and sector-neutral with SPY and the sector SPDRs")
SOURCE = ("M. Avellaneda and J.-H. Lee (2010), Statistical arbitrage in the US equities market, Quantitative Finance "
          "10(7), 761-782 (SSRN 1153505)")


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sharpe(x) -> Optional[float]:
    x = np.asarray(x, float)
    if len(x) < 60 or x.std(ddof=1) == 0:
        return None
    return float(x.mean() / x.std(ddof=1) * math.sqrt(252))


def _cagr(x) -> Optional[float]:
    x = np.asarray(x, float)
    return float(np.prod(1 + x) ** (252 / len(x)) - 1) if len(x) else None


def _dd(x) -> Optional[float]:
    eq = np.cumprod(1 + np.asarray(x, float))
    return float((eq / np.maximum.accumulate(eq) - 1).min()) if len(eq) else None


def walk_forward(dates: List[str], runs: Dict[str, dict], cash: List[float]) -> dict:
    picks, scores_at = {}, {}
    last_year = int(bar.DEV_END[:4])
    for y in range(FIRST_WF_YEAR, last_year + 1):
        n = sum(1 for d in dates if d <= f"{y - 1}-12-31")
        sc = {k: SF.sharpe_excess(v["net"][:n], cash[:n]) for k, v in runs.items()}
        p, s = SF.pick(GRID, sc, PARAMS)
        picks[y] = SF.label(p)
        scores_at[y] = s
    default = SF.label(PARAMS)
    frozen = picks[last_year]
    n_dev = sum(1 for d in dates if d <= bar.DEV_END)
    surf = {k: SF.sharpe_excess(v["net"][:n_dev], cash[:n_dev]) for k, v in runs.items()}
    r, c, used, prev = [], [], [], None
    for j, d in enumerate(dates):
        y = int(d[:4])
        k = default if y < FIRST_WF_YEAR else picks.get(y, frozen)
        extra = 0.0
        if prev is not None and k != prev:
            g_old = (runs[prev]["n_long"][j - 1] + runs[prev]["n_short"][j - 1]) * B.WEIGHT
            g_new = (runs[k]["n_long"][j - 1] + runs[k]["n_short"][j - 1]) * B.WEIGHT
            extra = (g_old + g_new) * SWITCH_BPS / 1e4
        r.append(runs[k]["net"][j] - extra)
        c.append(runs[k]["costs"][j] + runs[k]["borrow"][j] + extra)
        used.append(k)
        prev = k
    return {"returns": r, "costs": c, "used": used, "picks": picks, "frozen": frozen, "default": default,
            "surface": surf, "pick_scores": scores_at}


def betas(dates: List[str], r: List[float], panel: D.Panel, idx: Dict[str, int]) -> dict:
    """Beta of the daily excess return on SPY (full period, each year, rolling 126 days) and on the nine sector ETFs
    made orthogonal to SPY (one multiple regression). Beta near zero is the design; this is the check."""
    RE = {e: D.returns(v) for e, v in panel.E.items()}
    rows = [idx[d] for d in dates]
    rf = np.nan_to_num(RE[D.CASH][rows])
    y = np.asarray(r) - rf
    m = np.nan_to_num(RE[D.MARKET][rows]) - rf

    def ols(Y, X):
        X1 = np.column_stack([np.ones(len(Y)), X])
        b, *_ = np.linalg.lstsq(X1, Y, rcond=None)
        res = Y - X1 @ b
        s2 = res @ res / (len(Y) - X1.shape[1])
        se = np.sqrt(np.diag(s2 * np.linalg.inv(X1.T @ X1)))
        return b, se

    b, se = ols(y, m[:, None])
    yearly = {}
    for yr in sorted({d[:4] for d in dates}):
        k = [i for i, d in enumerate(dates) if d[:4] == yr]
        if len(k) > 60:
            yearly[yr] = float(ols(y[k], m[k][:, None])[0][1])
    roll = []
    for j in range(126, len(y), 21):
        roll.append(float(ols(y[j - 126:j], m[j - 126:j][:, None])[0][1]))
    S = np.column_stack([np.nan_to_num(RE[e][rows]) - rf for e in D.SECTOR_ETFS])
    Sp = S - np.outer(m, (S.T @ m) / (m @ m))
    bs, ses = ols(y, np.column_stack([m, Sp]))
    corr = float(np.corrcoef(y, m)[0, 1])
    return {"beta_spy": float(b[1]), "beta_spy_se": float(se[1]), "corr_spy": corr,
            "beta_spy_by_year": yearly, "rolling_126d": {"min": min(roll), "max": max(roll),
                                                         "median": float(np.median(roll)), "n": len(roll)},
            "sector_betas": {e: {"beta": float(bs[2 + k]), "se": float(ses[2 + k])} for k, e in enumerate(D.SECTOR_ETFS)},
            "max_abs_sector_beta": float(np.max(np.abs(bs[2:]))),
            "alpha_annual": float(b[0] * 252)}


def measures(sim: dict, dates: List[str], start: str, end: str, cash: Optional[Dict[str, float]] = None) -> dict:
    k = [i for i, d in enumerate(sim["dates"]) if start <= d <= end]
    yrs = len(k) / 252
    closed = [c for c in sim["closed"] if c["entry"] and start <= c["entry"] <= end]
    hl = [c["half_life_at_entry"] for c in closed if c["half_life_at_entry"] is not None]
    hold = [c["days"] for c in closed]
    gross_exp = [(sim["n_long"][i] + sim["n_short"][i]) * B.WEIGHT for i in k]
    ts = sum(sim["turnover_stock"][i] for i in k)
    te = sum(sim["turnover_etf"][i] for i in k)
    cost = sum(sim["costs"][i] for i in k)
    borrow = sum(sim["borrow"][i] for i in k)
    win = [c for c in closed if c["price_return"] is not None]
    hit = sum(1 for c in win if (c["price_return"] > 0) == (c["side"] == "long")) / len(win) if win else None
    pq = lambda xs, q: float(np.percentile(xs, q)) if xs else None  # noqa: E731
    return {
        "period": [sim["dates"][k[0]], sim["dates"][k[-1]]], "years": yrs,
        "half_life_days_at_entry": {"p25": pq(hl, 25), "median": pq(hl, 50), "p75": pq(hl, 75), "n": len(hl)},
        "holding_days": {"p25": pq(hold, 25), "median": pq(hold, 50), "p75": pq(hold, 75), "mean": float(np.mean(hold)) if hold else None},
        "positions": {"mean_long": float(np.mean([sim["n_long"][i] for i in k])),
                      "mean_short": float(np.mean([sim["n_short"][i] for i in k])),
                      "mean_gross_stock_exposure": float(np.mean(gross_exp))},
        "round_trips": len(closed), "round_trips_per_year": len(closed) / yrs if yrs else None,
        "hit_rate_price_direction": hit,
        "turnover": {"stock_per_year_x_capital": ts / yrs, "etf_hedge_per_year_x_capital": te / yrs,
                     "stock_per_year_x_gross": (ts / yrs) / max(np.mean(gross_exp), 1e-9)},
        "costs": {"trading_bps_per_year": cost / yrs * 1e4, "borrow_bps_per_year": borrow / yrs * 1e4,
                  "gross_minus_cash_bps_per_year": (sum(sim["gross"][i] - (cash or {}).get(sim["dates"][i], 0.0)
                                                        for i in k) / yrs) * 1e4},
    }


def capacity(sim: dict, cash: Dict[str, float], start: str, end: str) -> dict:
    k = [i for i, d in enumerate(sim["dates"]) if start <= d <= end]
    rf = np.array([cash.get(sim["dates"][i], 0.0) for i in k])
    rows = {}
    for cap in CAPITALS:
        r = np.asarray(B.reprice(sim, cap))[k]
        rows[f"{cap:.0f}"] = {"capital": cap, "cagr": _cagr(r), "sharpe_over_cash": _sharpe(r - rf),
                              "excess_over_cash_per_year": float((r - rf).mean() * 252)}
    base = rows[f"{1e6:.0f}"]["sharpe_over_cash"]
    cap_half = None
    for cap in CAPITALS:
        s = rows[f"{cap:.0f}"]["sharpe_over_cash"]
        if base is not None and base > 0 and s is not None and s >= base / 2:
            cap_half = cap
    part = sorted(sim["participation"])
    pq = lambda q: float(np.percentile(part, q)) if part else None  # noqa: E731
    return {"by_capital": rows, "largest_capital_keeping_half_the_sharpe": cap_half,
            "participation_of_adv_at_base_capital": {"median": pq(50), "p95": pq(95), "max": part[-1] if part else None,
                                                    "base_capital": sim["capital"]},
            "rule": "impact = sigma x sqrt(trade / previous month's median dollar volume); capacity = the largest tested "
                    "capital whose Sharpe over cash is at least half the Sharpe at $1M (only if that is positive)"}


def _spec(n_grid: int, surv: dict) -> dict:
    return {
        "hypothesis": IDEA,
        "bot": "long-term", "benchmark": "SPY buy and hold, total return (adjusted closes), same days",
        "metric": "daily net returns of the hedged book plus the cash ETF BIL on capital; Sharpe over BIL; deflated "
                  "Sharpe at the family and repository-wide trial counts",
        "criteria": bar.default_criteria("long-term"),
        "data": [{"path": "data/statarb/closes.csv.gz", "what": "daily adjusted closes, S&P 500 members since 2006 and the ETFs (Yahoo)"},
                 {"path": "data/statarb/monthly.csv", "what": "monthly median dollar volume and last close (Yahoo)"},
                 {"path": "data/statarb/membership.csv", "what": "point-in-time S&P 500 membership (fja05680/sp500, MIT)"}],
        "cost_assumption": C.describe() + f"; ETF hedges {B.ETF_HALF_SPREAD_BPS:g} bp a side, ETF borrow "
                           f"{B.ETF_BORROW_BPS:g} bp/yr; switch between walk-forward picks {SWITCH_BPS:g} bp of both books; "
                           f"costed at ${B.CAPITAL:,.0f}; re-priced at 0x, 2x, 3x",
        "trial_family": {"name": FAMILY, "trials": n_grid},
        "known_biases": [
            f"survivorship: {surv.get('share_missing', 0) or 0:.1%} of S&P 500 member-days 2007-2025 have no prices (companies "
            "acquired or bankrupt that Yahoo no longer serves); the universe is the survivors of those member-days",
            "a ticker reused by a later company carries the later company's prices",
            "the 2007-2025 market history has been studied by earlier tests in this repository",
            "the method and its grid come from a published paper (2010) whose sample ended in 2007; 2007-2025 is after it",
            "short selling: the paper accounts' locked limits are long only (bot.risk_lock); this book cannot be run there",
            "hard-to-borrow fees and short-sale recalls are not in free data",
        ],
        "risk_review_facts": {"symbols": ["S&P 500 point-in-time members", D.MARKET] + list(D.SECTOR_ETFS),
                              "min_symbols": 1, "selection": "walk-forward", "selected_through": bar.DEV_END,
                              "needs": ["short selling of stocks and ETFs (the paper accounts are long only by the locked limits)"],
                              "overlap_note": "research only; no paper order; neither bot can short"},
        "rules": {"model": MD.__doc__.split("\n\n")[1], "book": B.__doc__.split("\n\n")[1],
                  "constants": {"W": MD.W, "K_PCA": MD.K_PCA, "close_long": B.S_CLOSE_LONG, "close_short": B.S_CLOSE_SHORT,
                                "max_tau_days": B.MAX_TAU_DAYS, "weight": B.WEIGHT, "slots": B.SLOTS,
                                "min_price": B.MIN_PRICE, "min_adv": B.MIN_ADV}},
        "params_grid": GRID, "source_params": PARAMS, "source": SOURCE,
        "windows": {"start": START, "selection_to": bar.DEV_END, "validation_to": bar.VAL_END,
                    "holdout": list(HOLDOUT), "replay_only_after": LAST_USABLE},
        "loop": "tools/statarb (statistical arbitrage, 14 Dec 2026)",
    }


def run(*, panel: Optional[D.Panel] = None, registry_path: Path = EV.REGISTRY, log_path: Path = M.LOG,
        holdout_path: Optional[Path] = None, write_ledger: bool = True, write_out: bool = True,
        bootstrap_n: Optional[int] = None, global_trials: Optional[int] = None, skip_check: bool = False,
        memory_con=None) -> dict:
    if not skip_check:
        chk = M.check(IDEA, family=f"loop:{FAMILY}", version=1, con=memory_con)
        if chk["blocked"]:
            return {"status": "skipped", "reason": chk["why"], "similar": chk["similar"][:3]}
    panel = panel or D.load()
    idx = {d: i for i, d in enumerate(panel.dates)}
    t_start = next(i for i, d in enumerate(panel.dates) if d >= START) - 1
    t_end = len(panel.dates) - 1
    scores = {m: MD.compute(panel, m, t_from=max(MD.W, t_start - MD.CORR_WIN - 30)) for m in GRID["method"]}
    runs = {}
    for p in SF.grid_points(GRID):
        runs[SF.label(p)] = B.simulate(panel, scores[p["method"]], p["s_open"], t_start, t_end)
    all_dates = runs[SF.label(PARAMS)]["dates"]
    n_use = sum(1 for d in all_dates if d <= LAST_USABLE)
    daily_fields = ("dates", "net", "gross", "costs", "borrow", "turnover_stock", "turnover_etf", "n_long", "n_short")
    use = {k: {f: (v[f][:n_use] if f in daily_fields else v[f]) for f in v} for k, v in runs.items()}
    dates = all_dates[:n_use]
    RE = {e: D.returns(v) for e, v in panel.E.items()}
    cash = [float(np.nan_to_num(RE[D.CASH][idx[d]])) for d in dates]
    spy = [float(np.nan_to_num(RE[D.MARKET][idx[d]])) for d in dates]
    Wf = walk_forward(dates, use, cash)
    surv = D.survivorship(panel.dates, set(panel.tickers), START, LAST_USABLE)
    spec = _spec(len(runs), surv)
    proto = EV.register(spec, registry_path)
    variants = {k: dict(zip(dates, v["net"])) for k, v in use.items()}
    vix = None
    ev = EV.run(proto["protocol_id"], dict(zip(dates, Wf["returns"])), dict(zip(dates, spy)), registry_path=registry_path,
                costs=dict(zip(dates, Wf["costs"])), risk_free=dict(zip(dates, cash)), variants=variants, vix=vix,
                global_trials=global_trials, bootstrap_n=bootstrap_n)
    try:
        from bot.learn import core as LC, evaluate as LE
        H = LC.Log(holdout_path or (ROOT / "state" / "learn" / "holdout.jsonl"))
        LE.touch_holdout(H, "data/statarb/closes.csv.gz (daily S&P 500 member closes)", HOLDOUT, FAMILY, f"{FAMILY}@v1",
                         f"statistical arbitrage: one evaluation of protocol {proto['protocol_id']}")
    except Exception as e:  # noqa: BLE001
        ev.setdefault("loop_problems", []).append(f"holdout register not written: {e}")
    frozen = Wf["frozen"]
    shape = SF.summary(GRID, Wf["surface"])
    verdict, reasons = ev["verdict"], list(ev["reasons"])
    if verdict == "pass" and shape["shape"] == "sharp peak":
        verdict = "insufficient evidence"
        reasons.append("the parameter surface is a sharp peak: not a pass")
    sim_f = runs[frozen]
    cash_d = dict(zip(dates, cash))
    meas = {"development_2007_2020": measures(sim_f, dates, START, bar.DEV_END, cash_d),
            "after_2020_to_last_usable": measures(sim_f, dates, "2021-01-01", LAST_USABLE, cash_d)}
    capa = capacity(sim_f, cash_d, START, LAST_USABLE)
    beta = betas(dates, Wf["returns"], panel, idx)
    beta_holdout = betas([d for d in dates if d >= HOLDOUT[0]], [r for d, r in zip(dates, Wf["returns"]) if d >= HOLDOUT[0]], panel, idx)
    grid_stats = {k: {"sharpe_over_cash_2007_2020": Wf["surface"][k],
                      "sharpe_over_cash_all": _sharpe(np.array(v["net"]) - np.array(cash)),
                      "cagr_all": _cagr(v["net"]), "worst_fall_all": _dd(v["net"]),
                      "gross_cagr_all": _cagr(np.array(v["gross"]))} for k, v in use.items()}
    rep_idx = [i for i, d in enumerate(all_dates) if d > LAST_USABLE]
    replay = {"days": len(rep_idx)}
    if rep_idx:
        rr = [runs[frozen]["net"][i] for i in rep_idx]
        bb = [float(np.nan_to_num(RE[D.MARKET][idx[all_dates[i]]])) for i in rep_idx]
        replay = {"from": all_dates[rep_idx[0]], "to": all_dates[rep_idx[-1]], "days": len(rep_idx),
                  "strategy_return": float(np.prod(1 + np.array(rr)) - 1), "benchmark_return": float(np.prod(1 + np.array(bb)) - 1),
                  "rule": "owner, 9 Dec 2026: replay and learn, no new rules; this period decides nothing"}
    status = M.LOOP_STATUS.get(verdict, "inconclusive")
    summary = {
        "verdict": verdict, "harness_verdict": ev["verdict"], "reasons": reasons[:14],
        "strategy": ev["strategy"], "benchmark": ev["benchmark"],
        "excess": {k: v for k, v in ev["excess"].items() if k != "sharpe_diff_interval"},
        "deflated_sharpe": ev["deflated_sharpe"], "probabilistic_sharpe": ev["probabilistic_sharpe"],
        "min_track_record": ev["min_track_record"], "pbo": ev["pbo"], "split": ev["split"],
        "calendar_years": ev["calendar_years"], "cost_sensitivity": ev["cost_sensitivity"], "regimes": ev["regimes"],
        "risk_review": ev.get("risk_review"), "trial_counts": ev.get("trial_counts"),
        "surface": shape, "surface_scores": Wf["surface"], "walk_forward_picks": Wf["picks"], "frozen_params": frozen,
        "grid": grid_stats, "measures": meas, "capacity": capa, "beta": beta, "beta_holdout": beta_holdout,
        "survivorship": surv, "fetch": {k: v for k, v in (panel.meta.get("fetch_report") or {}).items() if k != "failed"} |
        {"failed_count": len((panel.meta.get("fetch_report") or {}).get("failed", {}))},
        "replay_after_last_usable": replay, "missing": ev["missing"], "loop_problems": ev.get("loop_problems", []),
        "sector_check": sector_check(panel, scores["etf"]),
    }
    rec = {"experiment_id": f"loop:{FAMILY}@v1:{proto['protocol_id']}", "idea": "Statistical arbitrage (residual OU s-score) v1",
           "family": f"loop:{FAMILY}", "version": 1, "parent": None, "patches": [], "library_id": "AL2010-STATARB",
           "params": frozen, "period": [dates[0], dates[-1]], "protocol_id": proto["protocol_id"], "status": status,
           "verdict": verdict, "reason": "; ".join(reasons[:3]) if reasons else "every criterion holds",
           "trials": len(runs), "recorded_at": _now()}
    M.append("experiment", rec | {"results": {k: summary[k] for k in ("verdict", "strategy", "benchmark", "deflated_sharpe",
                                                                       "frozen_params", "walk_forward_picks", "surface",
                                                                       "replay_after_last_usable", "missing")}
                                  | {"beta_spy": beta["beta_spy"], "capacity": capa["largest_capital_keeping_half_the_sharpe"]}},
             log_path)
    if write_ledger:
        _ledger(rec, summary)
    out = rec | {"results": summary}
    if write_out:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "result.json").write_text(json.dumps(out, indent=1, sort_keys=True, default=_js) + "\n")
        daily = {"dates": dates, "walk_forward_net": Wf["returns"], "used": Wf["used"], "spy": spy, "cash": cash}
        (OUT / "daily.json").write_text(json.dumps(daily, default=_js) + "\n")
    out["_runs"] = runs
    out["_wf"] = Wf
    return out


def sector_check(panel: D.Panel, sc: MD.Scores) -> dict:
    """How often the statistical sector of today's members agrees with their GICS sector today (a check only)."""
    g = D.gics_current()
    t = len(panel.dates) - 1
    while t > 0 and (sc.sector[t] < 0).all():
        t -= 1
    agree = n = 0
    for j, tk in enumerate(panel.tickers):
        e = D.GICS_TO_ETF.get(g.get(tk, ""), None)
        if e is None or sc.sector[t, j] < 0:
            continue
        n += 1
        agree += D.SECTOR_ETFS[sc.sector[t, j]] == e
    return {"date": panel.dates[t], "stocks_compared": n, "agree": agree, "share": agree / n if n else None}


def _js(o):
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def _ledger(rec: dict, s: dict):
    from bot import ledger
    st = s["strategy"]
    status = "dead" if rec["verdict"] == "rejected" else "testing"
    dsr = (s["deflated_sharpe"].get("global") or {}).get("value")
    why = (f"v1 {rec['verdict']}: " + rec["reason"])[:400]
    evd = (f"{rec['period'][0]} to {rec['period'][1]}, protocol {rec['protocol_id']}: CAGR {st['cagr']:.1%}, worst fall "
           f"{st['worst_fall']:.1%}, Sharpe {st['sharpe']:.2f} vs SPY {s['benchmark']['sharpe']:.2f}; beta to SPY "
           f"{s['beta']['beta_spy']:.2f}; deflated Sharpe (global) {'n/a' if dsr is None else round(dsr, 3)}; grid {rec['trials']}")
    ledger.record("Statistical arbitrage: residual OU s-score across S&P 500 stocks, market- and sector-hedged",
                  "long-term", status, why, evd, variants=rec["trials"])
