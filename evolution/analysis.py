"""
The laboratory: studies every bot after a run and writes the database, the summary and the numbers for the notes.

  python -m evolution.analysis [--seed 7]

Outputs: evolution/ecosystem.db (SQLite, every bot), evolution/equity_monthly.npz (monthly equity of every bot),
state/evolution.json (summary for the dashboard). Nothing here changes the simulation; regime labels are used for
research only and never reach a bot.
"""
from __future__ import annotations

import argparse
import json
import os
import resource
import sqlite3
import time
from pathlib import Path

import numpy as np

from . import data, features
from .engine import CAUSES, CRITICAL, START_CAPITAL, TAX_LT, TAX_OFFSET, TAX_ST, Ecosystem
from .metrics import bh_fdr, bot_metrics, deflated_sharpe, score_bots
from .species import NOT_SIMULATED, SPECIES

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
COLORS = {"Elite": "gold", "Thriving": "green", "Stable": "green", "Newborn": "blue", "Hybrid": "purple", "Experimental": "cyan",
          "Struggling": "yellow", "Critical": "orange", "Bankrupt": "red", "Eliminated": "gray"}

# research-only regime labels (month 'YYYY-MM'), documented in the notes
NBER = [("2001-03", "2001-11"), ("2007-12", "2009-06"), ("2020-02", "2020-04")]
INFLATION = [("2008-05", "2008-09"), ("2021-05", "2023-05")]                    # US CPI above 4% a year
TECH_BUBBLE = [("1998-10", "2000-03")]
LIQUIDITY = [("1998-08", "1998-10"), ("2008-09", "2009-03"), ("2020-03", "2020-04")]
FIN_CRISIS = [("2007-08", "2009-06"), ("2011-07", "2011-12"), ("2023-03", "2023-05")]


def _in(ym, spans):
    return any(a <= ym <= b for a, b in spans)


def regime_labels(m, mes):
    a = m.symbols.index("VFINX")
    P = m.prices[:, a]
    out = []
    peak = -np.inf
    tnx, vix = m.signals["^TNX"], m.signals["^VIX"]
    prev = None
    for t in mes:
        ym = m.dates[t][:7]
        peak = max(peak, np.nanmax(P[: t + 1]))
        dd = P[t] / peak - 1
        r12 = P[t] / P[max(t - 252, 0)] - 1
        r1 = P[t] / P[prev] - 1 if prev is not None else 0
        dtnx = tnx[t] - tnx[max(t - 252, 0)]
        vix_m = np.nanmean(vix[max(t - 21, 0): t + 1])
        labs = set()
        labs.add("Bear market" if dd <= -0.2 else "Bull market" if (r12 > 0.10 and dd > -0.10) else "Sideways market" if abs(r12) < 0.05 else "Normal market")
        if r1 <= -0.08:
            labs.add("Market crash")
        if vix_m > 25:
            labs.add("High volatility")
        if dtnx > 0.75:
            labs.add("Rising rates")
        if dtnx < -0.75:
            labs.add("Falling rates")
        if _in(ym, NBER):
            labs.add("Recession")
        if _in(ym, INFLATION):
            labs.add("Inflation")
        if _in(ym, TECH_BUBBLE):
            labs.add("Technology bubble")
        if _in(ym, LIQUIDITY):
            labs.add("Liquidity crisis")
        if _in(ym, FIN_CRISIS):
            labs.add("Financial crisis")
        out.append(labs)
        prev = t
    return out


def life_matrix(e, after_tax=False):
    """Monthly equity of every bot over its life, with the equity at death added as its final month."""
    B = e.bots
    ids = np.arange(B.n)
    mes, M = e.monthly(ids, e.t_end, after_tax=after_tax)
    for i in np.flatnonzero(B.died[:B.n] >= 0):
        k = np.searchsorted(mes, B.died[i])
        if k < len(mes):
            M[k, i] = B.equity[i] * (B.tx_rho[i] if after_tax else 1.0)
            M[k + 1:, i] = np.nan
    return mes, M


def account_returns(r, exp_month, start=100_000.0):
    """Monthly returns of an account that earns r and pays a fixed dollar expense every month (NaN until r starts)."""
    out = np.full(len(r), np.nan)
    a = None
    for k, x in enumerate(r):
        if not np.isfinite(x):
            continue
        if a is None:
            a = start
        b = a * (1 + x) - exp_month
        out[k] = b / a - 1 if a > 0 else np.nan
        a = max(b, 0.0)
    return out


def live_core_tracks(m, mes):
    """The long-term bot's own backtest (its real instruments, bot/backtest.py) as monthly returns on these month-ends,
    before and after its US tax model. In-sample for its rules, so shown for reference only, never picked."""
    from bot import backtest as bbt, config as bcfg, data as bdata, strategies as bst
    cfg = bcfg.load(); s = bdata.build_series()
    core = bst.by_name(cfg["strategy"], vol_cap=cfg["vol_cap"], max_weight=cfg["max_single_asset"])
    dates_m = np.array([m.dates[t] for t in mes])
    out = {}
    for tag, tax in (("pre", None), ("after", bbt.USTax(cfg["us_short_term_rate"], cfg["us_long_term_rate"]))):
        r = bbt.run(s, core, cost_bps=cfg["cost_bps"], band=cfg["no_trade_band"], tax=tax)
        d = np.array(r.dates); eq = np.array(r.equity, float)
        ix = np.searchsorted(d, dates_m, side="right") - 1
        lv = np.where(ix >= 0, eq[np.maximum(ix, 0)], np.nan)
        lv[dates_m < d[0]] = np.nan
        ret = np.full(len(mes), np.nan)
        with np.errstate(all="ignore"):
            ret[1:] = lv[1:] / lv[:-1] - 1
        out[tag] = ret
    return out


def cash_monthly(m, mes):
    out = np.zeros(len(mes))
    for k in range(1, len(mes)):
        out[k] = np.prod(1 + m.cash[mes[k - 1] + 1: mes[k] + 1]) - 1
    return out


def benchmark(m, mes, weights, exp_month=0.0, a=None, b=None):
    """Buy-and-hold mix rebalanced monthly, optionally paying a bot's monthly expenses."""
    idx = {s: m.symbols.index(s) for s in weights}
    eq = START_CAPITAL
    out = []
    for k, t in enumerate(mes):
        if k:
            t0 = mes[k - 1]
            r = sum(w * (m.prices[t, idx[s]] / m.prices[t0, idx[s]] - 1) for s, w in weights.items())
            eq = eq * (1 + r) - exp_month
        out.append(eq)
    out = np.array(out)
    if a is not None:
        sl = (mes >= a) & (mes <= b)
        out = out[sl] / out[sl][0] * START_CAPITAL
    return out


def analyze(seed=7, side=False):
    """side=True: write the database, equity and summary into runs/<seed>/ (for extra runs), not the main files."""
    t_start = time.time()
    m = data.load(); F = features.Features(m); features.build_ml(F)
    run = HERE / "runs" / str(seed)
    e = Ecosystem.load(run / "checkpoint.pkl", m, F)
    null = Ecosystem.load(run / "null.pkl", m, F) if (run / "null.pkl").exists() else None
    B, n = e.bots, e.bots.n
    mes, M = life_matrix(e)
    cm = cash_monthly(m, mes)
    days = np.maximum(B.days[:n], 1)
    extra = dict(gross=B.gross_sum[:n] / days, hhi=B.hhi_sum[:n] / days, short=B.short_sum[:n] / days)
    life = bot_metrics(M, cm, extra)
    sc = score_bots(life)
    alive = B.died[:n] < 0
    sp_key = np.array(["hybrid" if s < 0 else e.sp[s].key for s in B.species[:n]])
    sp_title = {s.key: s.title for s in SPECIES} | {"hybrid": "Hybrids"}
    # ---------------------------------------------------------------- categories
    t_last_birth = max([c["t"] for c in e.census_log if c.get("parents")] or [e.t0])
    elite_pool = np.flatnonzero(alive & (life["months"] >= 48))
    sig = np.zeros(n, bool)
    sig[elite_pool] = bh_fdr(life["p"][elite_pool], 0.10)
    dsr = deflated_sharpe(life["sharpe"], life["months"], n)
    elite = np.zeros(n, bool)
    if len(elite_pool):
        cut = np.quantile(sc[elite_pool], 0.99)
        elite[elite_pool] = (sc[elite_pool] >= cut) & sig[elite_pool] & (dsr[elite_pool] > 0.95)
    cat = np.empty(n, object)
    eq = B.equity[:n]
    cat[:] = "Stable"
    cat[eq >= 1.25 * START_CAPITAL] = "Thriving"
    cat[(eq < 0.9 * START_CAPITAL)] = "Struggling"
    cat[(eq < CRITICAL * START_CAPITAL)] = "Critical"
    cat[elite] = "Elite"
    cat[~alive & np.isin(B.cause[:n], (1, 2))] = "Bankrupt"
    cat[~alive & (B.cause[:n] == 3)] = "Eliminated"
    cats = {k: int((cat == k).sum()) for k in ["Elite", "Thriving", "Stable", "Struggling", "Critical", "Bankrupt", "Eliminated"]}
    groups = {"All active": int(alive.sum()), "Elite": int(elite.sum()),
              "Newborn (last generation)": int((alive & (B.born[:n] == t_last_birth)).sum()),
              "Hybrid": int((alive & (B.kind[:n] == 1)).sum()), "Experimental": int((alive & (B.kind[:n] == 2)).sum()),
              "Endangered (struggling or critical)": int((alive & np.isin(cat, ["Struggling", "Critical"])).sum()), "Dead": int((~alive).sum())}
    # ---------------------------------------------------------------- population over time
    pop = []
    for k, t in enumerate(mes):
        if k % 3:
            continue
        al = (B.born[:n] <= t) & ((B.died[:n] < 0) | (B.died[:n] > t))
        pop.append({"date": m.dates[t], "alive": int(al.sum()), "dead": int(((B.died[:n] >= 0) & (B.died[:n] <= t)).sum()),
                    "ever": int((B.born[:n] <= t).sum()), "capital": float(np.nansum(np.where(al, M[k], 0)))})
    gens = []
    for g in range(int(B.gen[:n].max()) + 1):
        s = B.gen[:n] == g
        if not s.any():
            continue
        t_b = int(B.born[:n][s].min())
        nxt = t_b + 504
        k0, k1 = np.searchsorted(mes, t_b), np.searchsorted(mes, min(nxt, mes[-1]))
        coh = np.flatnonzero(s)
        inc = np.flatnonzero((B.born[:n] < t_b) & ((B.died[:n] < 0) | (B.died[:n] > t_b)))
        def win(ix):
            if k1 <= k0 or len(ix) == 0:
                return None
            a_, b_ = M[k0, ix], M[k1, ix]
            b_ = np.where(np.isfinite(b_), b_, 0)
            ok = np.isfinite(a_) & (a_ > 0)
            return float(np.median(b_[ok] / a_[ok] - 1)) if ok.any() else None
        gens.append({"generation": g, "born": m.dates[t_b], "bots": int(s.sum()), "alive_now": int((s & alive).sum()),
                     "survival_rate": float((s & alive).sum() / max(int(s.sum()), 1)), "hybrids": int((s & (B.kind[:n] == 1)).sum()),
                     "experimental": int((s & (B.kind[:n] == 2)).sum()),
                     "first_2y_median_return": win(coh), "incumbents_same_2y": win(inc) if g else None,
                     "median_life_cagr": float(np.median(life["cagr"][s]))})
    # ---------------------------------------------------------------- species
    species = []
    for key in list(dict.fromkeys(sp_key)):
        s = sp_key == key
        species.append({"key": key, "title": sp_title.get(key, key), "ever": int(s.sum()), "alive": int((s & alive).sum()),
                        "dead": int((s & ~alive).sum()), "survival_rate": float((s & alive).sum() / max(int(s.sum()), 1)), "elite": int((s & elite).sum()),
                        "median_cagr": float(np.median(life["cagr"][s])), "median_sharpe": float(np.median(life["sharpe"][s])),
                        "median_maxdd": float(np.median(life["maxdd"][s])), "median_score": float(np.median(sc[s])),
                        "best_bot": int(np.flatnonzero(s)[np.argmax(sc[s])])})
    for k_, why in NOT_SIMULATED.items():
        species.append({"key": k_, "title": why.split(":")[0], "ever": 0, "alive": 0, "dead": 0, "not_simulated": why})
    # ---------------------------------------------------------------- regimes
    labels = regime_labels(m, mes)
    R = M[1:] / M[:-1] - 1
    regimes = {}
    allr = sorted({l for s in labels for l in s})
    sp_list = [s["key"] for s in species if s.get("ever")]
    for lab in allr:
        rows = np.array([lab in labels[k + 1] for k in range(len(R))])
        if rows.sum() == 0:
            continue
        ent = {"months": int(rows.sum()), "species": {}}
        for key in sp_list:
            cols = sp_key == key
            v = R[rows][:, cols]
            ent["species"][key] = float(np.nanmean(v)) if np.isfinite(v).any() else None
        bm = benchmark(m, mes, {"VFINX": 1.0})
        ent["sp500"] = float(np.mean((bm[1:] / bm[:-1] - 1)[rows]))
        regimes[lab] = ent
    # ---------------------------------------------------------------- genetics
    ml = [x for x in e.mutation_log if x.get("child_ret") is not None and x.get("parent_ret") is not None]
    genes = {}
    for x in ml:
        for g in set(x["genes"]) or {"(none)"}:
            d = genes.setdefault(g, {"n": 0, "better": 0, "diff": []})
            d["n"] += 1; d["better"] += x["child_ret"] > x["parent_ret"]; d["diff"].append(x["child_ret"] - x["parent_ret"])
    mutations = sorted([{"gene": g, "children": d["n"], "beat_parent": d["better"] / d["n"], "median_diff": float(np.median(d["diff"]))}
                        for g, d in genes.items() if d["n"] >= 20], key=lambda r: -r["beat_parent"])
    pr, cr = np.array([x["parent_ret"] for x in ml]), np.array([x["child_ret"] for x in ml])
    heritability = float(np.corrcoef(pr, cr)[0, 1]) if len(ml) > 10 else None
    hyb = [x for x in ml if "hybrid" in x["genes"]]
    # ---------------------------------------------------------------- overfitting: does a high score predict the next 2 years?
    persistence = []
    cts = [c["t"] for c in e.census_log]
    for c0, c1 in zip(cts[:-1], cts[1:]):
        k0, k1 = np.searchsorted(mes, c0) - 1, np.searchsorted(mes, c1) - 1
        if k0 < 24:
            continue
        el = np.flatnonzero((B.born[:n] <= mes[k0] - 504) & ((B.died[:n] < 0) | (B.died[:n] > c0)))
        if len(el) < 50:
            continue
        sub = M[: k0 + 1, el]
        met = bot_metrics(sub, cm[: k0 + 1], None)
        s_is = score_bots(met)
        a_, b_ = M[k0, el], np.where(np.isfinite(M[k1, el]), M[k1, el], 0)
        oos = b_ / a_ - 1
        rk = lambda x: np.argsort(np.argsort(x))  # noqa: E731
        rho = float(np.corrcoef(rk(s_is), rk(oos))[0, 1])
        top = s_is >= np.quantile(s_is, 0.9)
        persistence.append({"from": m.dates[c0], "to": m.dates[c1], "bots": int(len(el)), "rank_corr": rho,
                            "top_decile_below_median_next": float((oos[top] < np.median(oos)).mean())})
    # ---------------------------------------------------------------- false intelligence audit and the sealed test
    fr = getattr(e, "frozen", None) or {}
    cands = np.array(fr.get("candidates", []), int)
    hold = {}
    k_h0 = np.searchsorted(mes, e.t_hold) - 1
    tier = "strict"
    pre_map = {int(k): v for k, v in fr.get("pre", {}).items()}
    if not len(cands):
        # No bot passed the strict test. Fallback fixed before looking at 2017+: the 20 best-scoring bots that pass
        # Benjamini-Hochberg (but not the deflated Sharpe bar), chosen with data up to the freeze only.
        tier = "watchlist"
        el = np.flatnonzero((B.born[:n] <= mes[k_h0] - 1008) & ((B.died[:n] < 0) | (B.died[:n] > mes[k_h0])))
        wm = bot_metrics(M[: k_h0 + 1, el], cm[: k_h0 + 1], None)
        wsc = score_bots(wm)
        ok = bh_fdr(wm["p"], 0.10) & (wm["luck"] <= 0.5) & (wm["maxdd"] > -0.5) & (wm["months"] >= 48)
        wd = deflated_sharpe(wm["sharpe"], wm["months"], max(fr.get("trials") or n, 2))
        order = [j for j in np.argsort(-wsc) if ok[j]][:20]
        cands = el[order].astype(int)
        pre_map = {int(el[j]): {k: float(v[j]) for k, v in wm.items()} | {"score": float(wsc[j]), "dsr": float(wd[j])} for j in order}
    if len(cands):
        Mh = M[k_h0:, cands]
        mh = bot_metrics(Mh, cm[k_h0:], None)
        spx = benchmark(m, mes, {"VFINX": 1.0}, 0, mes[k_h0], mes[-1])
        spx_e = benchmark(m, mes, {"VFINX": 1.0}, float(np.median(B.exp_m[:n])), mes[k_h0], mes[-1])
        yrs = (len(mes) - k_h0 - 1) / 12
        bm_cagr = (spx[-1] / spx[0]) ** (1 / yrs) - 1
        bm_cagr_e = (spx_e[-1] / spx_e[0]) ** (1 / yrs) - 1
        survived = np.isfinite(M[-1, cands])
        hold = {"from": m.dates[mes[k_h0]], "to": m.dates[mes[-1]], "candidates": int(len(cands)), "survived": int(survived.sum()),
                "median_cagr": float(np.median(mh["cagr"])), "median_sharpe": float(np.median(mh["sharpe"])), "median_maxdd": float(np.median(mh["maxdd"])),
                "beat_sp500": int((mh["cagr"] > bm_cagr).sum()), "beat_sp500_with_same_costs": int((mh["cagr"] > bm_cagr_e).sum()),
                "positive": int((mh["cagr"] > 0).sum()), "sp500_cagr": float(bm_cagr), "sp500_cagr_with_costs": float(bm_cagr_e),
                "pre_median_cagr": float(np.median([pre_map[int(c)]["cagr"] for c in cands if int(c) in pre_map])), "tier": tier,
                "rows": []}
        order = np.argsort(-mh["sharpe"])
        for j in order:
            c = int(cands[j]); pre = pre_map.get(c, {})
            hold["rows"].append({"id": c, "species": sp_key[c], "pre_cagr": pre.get("cagr"), "pre_sharpe": pre.get("sharpe"), "dsr": pre.get("dsr"),
                                 "hold_cagr": float(mh["cagr"][j]), "hold_sharpe": float(mh["sharpe"][j]), "hold_maxdd": float(mh["maxdd"][j]),
                                 "alive": bool(survived[j])})
        # diversification: greedy low-correlation set of candidates (chosen on pre-holdout data only)
        Rpre = (M[1:k_h0 + 1, cands] / M[:k_h0, cands] - 1)
        C = np.ma.corrcoef(np.ma.masked_invalid(Rpre).T).filled(0)
        chosen = [int(np.argmax([pre_map.get(int(c), {}).get("score", 0) for c in cands]))]
        while len(chosen) < min(10, len(cands)):
            avg = np.abs(C[:, chosen]).mean(1); avg[chosen] = 9
            chosen.append(int(np.argmin(avg)))
        def port(ix, k_a, k_b):
            r = np.nanmean(M[k_a + 1:k_b + 1, ix] / M[k_a:k_b, ix] - 1, 1)
            ex = r - cm[k_a + 1:k_b + 1]
            return {"cagr": float(np.prod(1 + r) ** (12 / max(len(r), 1)) - 1), "sharpe": float(ex.mean() / (ex.std() + 1e-12) * np.sqrt(12))}
        hold["diversified10"] = {"ids": [int(cands[i]) for i in chosen], "avg_abs_corr": float(np.abs(C[np.ix_(chosen, chosen)]).mean()),
                                 "pre": port(cands[chosen], 0, k_h0), "holdout": port(cands[chosen], k_h0, len(mes) - 1)}
        dup = (np.abs(C) > 0.9).sum(1) - 1
        hold["near_duplicates"] = int((dup > 0).sum())
        # Monte Carlo: 12-month block bootstrap of the diversified set's pre-holdout returns, 10-year paths
        r = np.nanmean(M[1:k_h0 + 1, cands[chosen]] / M[:k_h0, cands[chosen]] - 1, 1)
        r = r[np.isfinite(r)]
        rng = np.random.default_rng(seed)
        paths = []
        for _ in range(5000):
            starts = rng.integers(0, len(r) - 12, 10)
            paths.append(np.prod(1 + np.concatenate([r[s:s + 12] for s in starts])))
        paths = np.array(paths)
        hold["monte_carlo"] = {"paths": 5000, "block_months": 12, "p_loss_10y": float((paths < 1).mean()), "median_10y_multiple": float(np.median(paths)),
                               "p5_10y_multiple": float(np.quantile(paths, 0.05))}
    audit = {"evaluated_at_freeze": fr.get("evaluated"), "trials": fr.get("trials"), "bh_significant": fr.get("significant"),
             "dsr_above_95": fr.get("dsr95"), "candidates": int(len(fr.get("candidates", []))), "watchlist": int(len(cands)) if tier == "watchlist" else 0,
             "max_dsr_at_freeze": float(max([v.get("dsr", 0) for v in fr.get("pre", {}).values()] or [0])), "freeze_date": fr.get("date")}
    if null is not None:
        Nn = null.bots.n
        mn, Mn = null.monthly(np.arange(Nn), null.t_end)
        for i in np.flatnonzero(null.bots.died[:Nn] >= 0):
            k = np.searchsorted(mn, null.bots.died[i])
            if k < len(mn):
                Mn[k, i] = null.bots.equity[i]; Mn[k + 1:, i] = np.nan
        nm = bot_metrics(Mn, cash_monthly(m, mn), None)
        nsig = bh_fdr(nm["p"], 0.10)
        ndsr = deflated_sharpe(nm["sharpe"], nm["months"], max(fr.get("trials") or Nn, 2))
        npass = nsig & (ndsr > 0.95) & (nm["luck"] <= 0.5) & (nm["maxdd"] > -0.5)
        audit["control_group"] = {"random_traders": int(Nn), "died": int((null.bots.died[:Nn] >= 0).sum()), "pass_candidate_test": int(npass.sum()),
                                  "pass_rate": float(npass.mean()), "best_sharpe": float(nm["sharpe"].max()), "median_sharpe": float(np.median(nm["sharpe"])),
                                  "share_significant_uncorrected": float((nm["p"] < 0.05).mean()), "share_bh_significant": float(nsig.mean()),
                                  "best_dsr": float(ndsr.max())}
    # ---------------------------------------------------------------- graveyard
    dead = np.flatnonzero(~alive)
    market_pnl = B.equity[:n] - START_CAPITAL + B.expenses[:n] + B.trade_cost[:n]
    grave = []
    for i in dead:
        loss = START_CAPITAL - B.equity[i]
        why = []
        if market_pnl[i] >= 0:
            why.append("markets were not the problem: costs and expenses ate it")
        else:
            why.append("lost money in the markets")
        if B.trade_cost[i] > 0.3 * max(loss, 1):
            why.append("trading costs")
        if B.expenses[i] > 0.5 * max(loss, 1):
            why.append("operating expenses")
        if extra["gross"][i] > 1.3:
            why.append("leverage")
        if extra["hhi"][i] > 0.6:
            why.append("concentration")
        if extra["short"][i] > 0.3:
            why.append("short exposure")
        k = np.searchsorted(mes, B.died[i])
        reg = sorted(labels[min(k, len(labels) - 1)])
        grave.append((i, why, reg))
    why_counts = {}
    for _, w, _ in grave:
        for x in w:
            why_counts[x] = why_counts.get(x, 0) + 1
    death_regimes = {}
    for _, _, rg in grave:
        for x in rg:
            death_regimes[x] = death_regimes.get(x, 0) + 1
    # ---------------------------------------------------------------- leaderboards
    def row(i):
        return {"id": int(i), "species": sp_key[i], "title": sp_title.get(sp_key[i], sp_key[i]), "generation": int(B.gen[i]), "kind": int(B.kind[i]),
                "category": cat[i], "born": m.dates[B.born[i]], "died": m.dates[B.died[i]] if B.died[i] >= 0 else None,
                "equity": float(B.equity[i]), "cagr": float(life["cagr"][i]), "sharpe": float(life["sharpe"][i]), "sortino": float(life["sortino"][i]),
                "maxdd": float(life["maxdd"][i]), "winrate": float(life["winrate"][i]), "profit_factor": float(life["profit_factor"][i]),
                "consistency": float(life["consistency"][i]), "exposure": float(extra["gross"][i]), "luck": float(life["luck"][i]),
                "score": float(sc[i]), "dsr": float(dsr[i]), "months": int(life["months"][i]), "parents": [int(B.p1[i]), int(B.p2[i])]}
    alive_ix = np.flatnonzero(alive & (life["months"] >= 48))
    best = [row(i) for i in alive_ix[np.argsort(-sc[alive_ix])][:25]]
    worst = [row(i) for i in np.flatnonzero(life["months"] >= 24)[np.argsort(sc[life["months"] >= 24])][:15]]
    richest = [row(i) for i in np.argsort(-B.equity[:n])[:10]]
    # ---------------------------------------------------------------- database + equity
    OUT = run if side else HERE
    db = OUT / "ecosystem.db"
    if db.exists():
        db.unlink()
    con = sqlite3.connect(db)
    con.execute("""create table bots(id integer primary key, species text, kind text, generation int, parent1 int, parent2 int, born text, died text,
        cause text, category text, color text, equity real, cagr real, sharpe real, sortino real, maxdd real, winrate real, profit_factor real,
        consistency real, exposure real, concentration real, luck real, score real, dsr real, months int, expenses_month real, trading_costs real,
        expenses_paid real, turnover real, rebalance_days int, gross_cap real, vol_target real, dd_stop real, max_position real, band real,
        universe text, dna text, mutations text)""")
    kinds = {0: "bred", 1: "hybrid", 2: "experimental"}
    rows = []
    for i in range(n):
        if B.species[i] >= 0:
            tab = e.tables[e.sp[B.species[i]].key]
            dna = {g: (v[B.row[i]].item() if hasattr(v[B.row[i]], "item") else v[B.row[i]]) for g, v in tab.items() if g != "state"}
        else:
            a_k, a_r, b_k, b_r, al = B.hyb[i]
            dna = {"a": a_k, "b": b_k, "alpha": al, "a_dna": {g: v[a_r].item() for g, v in e.tables[a_k].items() if g != "state"},
                   "b_dna": {g: v[b_r].item() for g, v in e.tables[b_k].items() if g != "state"}}
        rows.append((i, sp_key[i], kinds[int(B.kind[i])], int(B.gen[i]), int(B.p1[i]), int(B.p2[i]), m.dates[B.born[i]],
                     m.dates[B.died[i]] if B.died[i] >= 0 else None, CAUSES.get(int(B.cause[i])) if B.died[i] >= 0 else None, cat[i], COLORS[cat[i]],
                     float(B.equity[i]), float(life["cagr"][i]), float(life["sharpe"][i]), float(life["sortino"][i]), float(life["maxdd"][i]),
                     float(life["winrate"][i]), float(life["profit_factor"][i]), float(life["consistency"][i]), float(extra["gross"][i]),
                     float(extra["hhi"][i]), float(life["luck"][i]), float(sc[i]), float(dsr[i]), int(life["months"][i]), float(B.exp_m[i]),
                     float(B.trade_cost[i]), float(B.expenses[i]), float(B.turnover[i]), int(B.P[i]), float(B.gross[i]), float(B.vt[i]),
                     float(B.ds[i]), float(B.maxpos[i]), float(B.band[i]), ",".join(np.array(m.symbols)[B.umask[i]]), json.dumps(dna),
                     json.dumps(B.mut[i]) if B.mut[i] else None))
    con.executemany("insert into bots values (" + ",".join("?" * 38) + ")", rows)
    con.execute("create table graveyard(id integer primary key, species text, died text, cause text, reasons text, regimes text, age_years real)")
    con.executemany("insert into graveyard values (?,?,?,?,?,?,?)", [(int(i), sp_key[i], m.dates[B.died[i]], CAUSES[int(B.cause[i])], "; ".join(w),
                                                                     ", ".join(r), float((B.died[i] - B.born[i]) / 252)) for i, w, r in grave])
    con.execute("create table mutations(child int, parent int, parent2 int, species text, genes text, born text, child_ret real, parent_ret real)")
    con.executemany("insert into mutations values (?,?,?,?,?,?,?,?)", [(x["child"], x["parent"], x.get("parent2"), x["species"], ",".join(x["genes"]),
                                                                      m.dates[x["t_born"]], x.get("child_ret"), x.get("parent_ret")) for x in e.mutation_log])
    con.execute("create table census(date text, generation int, alive int, born int, died int, total_ever int, capital real, eligible int, json text)")
    con.executemany("insert into census values (?,?,?,?,?,?,?,?,?)", [(c["date"], c["generation"], c["alive"], c["born"], c["died"], c["total_ever"],
                                                                     c["capital"], c["eligible"], json.dumps(c)) for c in e.census_log])
    con.commit(); con.close()
    np.savez_compressed(OUT / "equity_monthly.npz", months=np.array([m.dates[t] for t in mes]), equity=M.astype(np.float32))
    # ---------------------------------------------------------------- summary
    totals = {"bots_created": int(n), "initial_population": int((B.gen[:n] == 0).sum()), "alive": int(alive.sum()), "dead": int((~alive).sum()),
              "bankrupt": cats["Bankrupt"], "eliminated": cats["Eliminated"], "generations": int(B.gen[:n].max()), "species_simulated": len(set(sp_key)) - (1 if "hybrid" in sp_key else 0),
              "species_not_simulated": len(NOT_SIMULATED), "hybrids_ever": int((B.kind[:n] == 1).sum()), "experimental_ever": int((B.kind[:n] == 2).sum()),
              "capital_alive": float(B.equity[:n][alive].sum()), "start": m.dates[e.t0], "end": m.dates[e.t_end],
              "bot_days_simulated": int(B.days[:n].sum()), "survival_rate": float(alive.mean())}
    yrs = (e.t_end - e.t0) / 252
    totals["birth_rate_per_year"] = float((n - totals["initial_population"]) / yrs)
    totals["death_rate_per_year"] = float(totals["dead"] / yrs)
    runinfo = json.loads((run / "run.json").read_text()) if (run / "run.json").exists() else {}
    compute = {"simulation_wall_s": runinfo.get("wall_s"), "analysis_wall_s": round(time.time() - t_start), "cpu_cores": os.cpu_count(),
               "peak_rss_gb_analysis": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2),
               "db_mb": round(db.stat().st_size / 1e6, 1), "equity_npz_mb": round((OUT / "equity_monthly.npz").stat().st_size / 1e6, 1),
               "llm_calls": 0, "api_cost_usd": 0, "limits": runinfo.get("limits"),
               "run_rss_gb": max([c.get("rss_gb", 0) for c in e.census_log] or [0])}
    resil = sorted([s for s in species if s.get("ever")], key=lambda s: -s["survival_rate"])
    prof = sorted([s for s in species if s.get("ever")], key=lambda s: -s["median_cagr"])
    summary = {"generated": time.strftime("%Y-%m-%d"), "seed": seed, "totals": totals, "categories": cats, "groups": groups, "population": pop,
               "generations": gens, "census": [{k: c[k] for k in ("date", "generation", "alive", "born", "died", "total_ever", "capital")} for c in e.census_log],
               "species": species, "most_profitable_species": [s["key"] for s in prof[:5]], "most_resilient_species": [s["key"] for s in resil[:5]],
               "regimes": regimes, "mutations": mutations, "heritability": heritability, "hybrid_children": len(hyb),
               "hybrids_beat_parent": float(np.mean([x["child_ret"] > x["parent_ret"] for x in hyb])) if hyb else None,
               "persistence": persistence, "audit": audit, "holdout": hold, "graveyard": {"reasons": why_counts, "regimes": death_regimes},
               "best": best, "worst": worst, "richest": richest, "compute": compute, "colors": COLORS,
               "benchmarks": {"sp500_1995_2016_cagr": None}}
    # ---------------------------------------------------------------- after tax, walk-forward ranking
    from .ranking import family_tracks, rank
    mes_dates = [m.dates[t] for t in mes]
    _, M_at = life_matrix(e, after_tax=True)
    life_at = bot_metrics(M_at, cm, extra)
    alive_ix = np.flatnonzero(alive)
    liq = np.full(n, np.nan)
    liq[alive_ix] = e.liquidation_value(alive_ix)
    yrs_life = np.maximum((e.t_end - B.born[:n]) / 252, 1e-9)
    liq_cagr = np.where(np.isfinite(liq) & (liq > 0), (liq / START_CAPITAL) ** (1 / yrs_life) - 1, np.nan)
    for sp_row in species:
        if sp_row.get("not_simulated"):
            continue
        sel = sp_key == sp_row["key"]
        old_alive = sel & alive & (yrs_life >= 4)
        sp_row.update(median_cagr_after_tax=float(np.median(life_at["cagr"][sel])),
                      median_liquidated_cagr_alive4y=float(np.nanmedian(liq_cagr[old_alive])) if old_alive.any() else None,
                      median_taxes_paid=float(np.median(B.tx_paid[:n][sel])), median_harvested=float(np.median(B.tx_harv[:n][sel])),
                      median_wash_disallowed=float(np.median(B.tx_wash[:n][sel])))
    census_k = [int(np.searchsorted(mes, t, side="right") - 1) for t in e.census_t if t < e.t_hold]
    titles = sp_title | {"live_core_backtest": "Live long-term bot (CORE), its own backtest",
                         "live_core_backtest_with_expenses": "Live long-term bot (CORE), its own backtest, paying the ecosystem's expenses"}
    exp_med = float(np.median(B.exp_m[:n]))
    spm = benchmark(m, mes, {"VFINX": 1.0})
    sp_r = np.r_[np.nan, spm[1:] / spm[:-1] - 1]
    j_sp = m.symbols.index("VFINX")
    dist_m = np.r_[0.0, [m.dist[mes[k - 1] + 1: mes[k] + 1, j_sp].sum() for k in range(1, len(mes))]]
    bench_pre = account_returns(sp_r, exp_med)
    bench_at = account_returns(sp_r - TAX_LT * dist_m, exp_med)
    tr_pre, picks = family_tracks(M, sp_key, census_k, cm, families=[s_["key"] for s_ in species if not s_.get("not_simulated")])
    tr_at, _ = family_tracks(M_at, sp_key, census_k, cm, fixed_picks=picks)
    live = {}
    try:
        lc = live_core_tracks(m, mes)
        live = {"pre": {"live_core_backtest": lc["pre"], "live_core_backtest_with_expenses": account_returns(lc["pre"], exp_med)},
                "after": {"live_core_backtest": lc["after"], "live_core_backtest_with_expenses": account_returns(lc["after"], exp_med)}}
    except Exception as ex:  # noqa: BLE001
        print("live CORE backtest unavailable:", ex)
    ranking = {"pre_tax": rank(tr_pre, cm, mes_dates, bench_pre, "2017-01-01", titles, live.get("pre")),
               "after_tax": rank(tr_at, cm, mes_dates, bench_at, "2017-01-01", titles, live.get("after")),
               "selection": "each census up to 2016, 10 best bots per family by the survival score on data up to that day",
               "benchmark": "S&P 500 fund bought and held, paying the median bot's operating expenses (after tax: its dividends taxed at 20%)",
               "picks_bots": {f: [[mes_dates[k0], ids[:10]] for k0, ids in v] for f, v in picks.items()}}
    tracks_out = {"months": mes_dates, "pre": {f: [None if not np.isfinite(x) else round(float(x), 6) for x in v] for f, v in tr_pre.items()},
                  "after": {f: [None if not np.isfinite(x) else round(float(x), 6) for x in v] for f, v in tr_at.items()},
                  "bench_pre": [None if not np.isfinite(x) else round(float(x), 6) for x in bench_pre]}
    (OUT / ("tracks.json")).write_text(json.dumps(tracks_out))
    tax_summary = {"rates": {"short_term": TAX_ST, "long_term": TAX_LT, "salary_offset_usd": TAX_OFFSET, "wash_sale_days": 30},
                   "taxes_paid_all_bots": float(B.tx_paid[:n].sum()), "losses_harvested_all_bots": float(B.tx_harv[:n].sum()),
                   "wash_sale_disallowed_all_bots": float(B.tx_wash[:n].sum()),
                   "bots_with_wash_sales": int((B.tx_wash[:n] > 0).sum()),
                   "median_life_cagr_pre": float(np.median(life["cagr"])), "median_life_cagr_after": float(np.median(life_at["cagr"]))}
    summary["tax"] = tax_summary
    summary["ranking"] = ranking
    sp_bm = benchmark(m, mes, {"VFINX": 1.0})
    y_all = (len(mes) - 1) / 12
    summary["benchmarks"] = {"sp500_cagr_full": float((sp_bm[-1] / sp_bm[0]) ** (1 / y_all) - 1),
                             "sp500_with_median_expenses_final": float(benchmark(m, mes, {"VFINX": 1.0}, float(np.median(B.exp_m[:n])))[-1]),
                             "median_bot_expense_month": float(np.median(B.exp_m[:n]))}
    (run / "summary.json" if side else ROOT / "state" / "evolution.json").write_text(json.dumps(summary, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    return summary, e, sp_key, cat, life, sc


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--seed", type=int, default=7); ap.add_argument("--side", action="store_true")
    a = ap.parse_args(); s = analyze(a.seed, a.side)[0]
    print(json.dumps(s["totals"], indent=1)); print(json.dumps(s["audit"], indent=1))
