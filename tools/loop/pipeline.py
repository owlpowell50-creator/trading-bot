"""The evidence pipeline: every idea, from the library, the owner's plain-English rules or a critic's patch, goes
through all of it. Research only; nothing here trades.

  1. memory.check: a dead idea, the same version twice or a family out of patches is not tested again
  2. every grid point is back-tested on the same days, net of costs (backtest.py: 10 bp per unit of turnover,
     re-priced at 0x, 2x and 3x by the harness)
  3. parameters are chosen only inside the walk-forward: each year from FIRST_WF_YEAR to the end of the development
     period (tools.evidence.bar.DEV_END, 2020-12-31) uses the grid point with the best SMOOTHED Sharpe (its own and its
     neighbours', surface.py) on the years before it; before FIRST_WF_YEAR the source's own settings; after DEV_END the
     pick made with data to DEV_END is frozen. So validation (2021-2022) and the final holdout (2023 to LAST_USABLE)
     are never used to choose anything, and the stitched track is out of sample for its parameters every day.
  4. the protocol is pre-registered on tools.evidence's registry (hypothesis, rules, data hashes, costs, trial
     family = every grid point of every version), then evaluated ONCE by tools.evidence.run: deflated Sharpe at the
     family's and the repository-wide trial count, minimum track record, block bootstrap of the Sharpe difference,
     probability of backtest overfitting (CSCV over the grid), regimes, cost sensitivity, the independent risk review
  5. the look at the holdout is written to the holdout register (state/learn/holdout.jsonl) and to the loop's look
     log (state/loop/holdout_looks.jsonl, tools/loop/overfit.py): once per idea; the same version twice is refused,
     and a later look at the same idea's holdout is one more declared trial and never a pass. The regime-change view
     (calm, crash and after every 15% fall of SPY) is computed in the same evaluation
  6. the loop's own additions: results in four market regimes (bull, bear, sideways, high volatility) and the
     parameter-stability surface; a pass on a SHARP PEAK is downgraded to "insufficient evidence" (stricter than the
     bar, never looser), and so is a pass that no longer beats SPY when it trades a day after the signal (next_day)
  7. Dec 2025 onward is replayed with the frozen parameters and REPORTED ONLY (owner's rule of 9 Dec 2026: replay and
     learn, no new rules)
  8. the experiment goes into the memory log, and its verdict into the hypothesis ledger (dead or testing; never alive)

Windows: START 2007-07-02 (every ETF and the cash ETF have prices) to LAST_USABLE 2025-11-28: 18 years with the 2008
bear market, the 2020 crash and the 2022 bear market. The historical windows are "unseen" only for the parameters:
the market history itself has been studied by many earlier tests (state/loop README), which is why every trial in the
repository is counted, and why the real unseen test is the forward shadow record after a candidate is proposed.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from tools import evidence as EV
from tools.evidence import bar

from . import backtest as B
from . import critic, data as D, library, memory as M, surface as SF
from .strategies import base as SB
from .strategies import load

ROOT = Path(__file__).resolve().parents[2]
FIRST_WF_YEAR = 2010
NOTES = ROOT / "Research Loop"
CHARTS = NOTES / "charts"
HOLDOUT = ("2023-01-01", D.LAST_USABLE)


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _series(sym: str, start: str, end: str) -> Dict[str, float]:
    """A level series from data/universe.csv (VIX, 10-year yield), for regime labels only."""
    allp = D._load(str(D.UNIVERSE))
    return {d: v for d, v in allp.get(sym, {}).items() if start <= d <= end}


def regimes4(dates: List[str], r: List[float], b: List[float], spy: List[Optional[float]], days: List[str]) -> dict:
    """Bull, bear, sideways and high-volatility days, each labelled from SPY's closes up to the PREVIOUS day:
    high volatility = SPY's 20-day volatility above 25% a year; otherwise bull = above a rising 200-day average,
    bear = below a falling one, sideways = anything else."""
    idx = {d: i for i, d in enumerate(days)}
    m200 = SB.sma(spy, 200)
    out = {k: {"days": 0, "r": [], "b": []} for k in ("bull", "bear", "sideways", "high volatility")}
    for d, x, y in zip(dates, r, b):
        i = idx[d] - 1
        if i < 220:
            continue
        v = SB.vol(spy, i, 20)
        if v is not None and v > 0.25:
            k = "high volatility"
        elif spy[i] > m200[i] and m200[i] > m200[i - 20]:
            k = "bull"
        elif spy[i] < m200[i] and m200[i] < m200[i - 20]:
            k = "bear"
        else:
            k = "sideways"
        out[k]["r"].append(x)
        out[k]["b"].append(y)
    res = {}
    for k, v in out.items():
        st, bm = B.stats(v["r"]), B.stats(v["b"])
        tr = lambda xs: math.prod(1 + x for x in xs) - 1 if xs else None
        res[k] = {"days": len(v["r"]), "strategy_return": tr(v["r"]), "benchmark_return": tr(v["b"]),
                  "strategy_sharpe": st["sharpe"], "benchmark_sharpe": bm["sharpe"]}
    return res


def _universe(m) -> List[str]:
    """What a module's back-test loads: what it may hold, its signal-only series (SIGNALS: VIX levels, OHLC
    pseudo-series), the cash ETF and the benchmark."""
    return sorted(set(m.UNIVERSE) | set(getattr(m, "SIGNALS", ())) | {D.CASH, D.BENCHMARK})


def build_tracks(m, patches: List[str], end: str = D.LAST_USABLE) -> dict:
    """Every grid point's back-test on the full window (signals are point in time, so slicing later is honest)."""
    px = D.prices(_universe(m), D.START, end)
    days = D.calendar(px)
    closes = D.aligned(px, days)
    flt = critic.filters(patches)
    runs = {}
    for p in SF.grid_points(m.GRID):
        runs[SF.label(p)] = B.run(m, p, days, closes, flt)
    return {"days": days, "closes": closes, "runs": runs, "filters": flt}


def walk_forward(m, T: dict) -> dict:
    days, runs = T["days"], T["runs"]
    dates = next(iter(runs.values()))["dates"]
    cash = B.D.returns(T["closes"][D.CASH])[1:]
    picks, scores_at = {}, {}
    last_year = int(bar.DEV_END[:4])
    for y in range(FIRST_WF_YEAR, last_year + 1):
        cut = f"{y - 1}-12-31"
        n = sum(1 for d in dates if d <= cut)
        sc = {k: SF.sharpe_excess(v["returns"][:n], cash[:n]) for k, v in runs.items()}
        p, s = SF.pick(m.GRID, sc, m.PARAMS)
        picks[y] = SF.label(p) if SF.label(p) in runs else SF.label(m.PARAMS)
        scores_at[y] = s
    default = SF.label(m.PARAMS) if SF.label(m.PARAMS) in runs else next(iter(runs))
    frozen = picks[last_year] if picks else default
    # the surface on the years the walk-forward could use (to DEV_END)
    n_dev = sum(1 for d in dates if d <= bar.DEV_END)
    surf = {k: SF.sharpe_excess(v["returns"][:n_dev], cash[:n_dev]) for k, v in runs.items()}
    # stitch, charging the switch between parameter sets as turnover
    r, c, used, w_prev, k_prev = [], [], [], {}, None
    for j, d in enumerate(dates):
        y = int(d[:4])
        k = default if y < FIRST_WF_YEAR else picks.get(y, frozen)
        extra = 0.0
        if k_prev is not None and k != k_prev and j > 0:
            wa, wb = runs[k_prev]["weights"][j - 1], runs[k]["weights"][j - 1]
            extra = sum(abs(wa.get(s, 0) - wb.get(s, 0)) for s in set(wa) | set(wb)) * B.COST_BPS / 1e4
        r.append(runs[k]["returns"][j] - extra)
        c.append(runs[k]["costs"][j] + extra)
        used.append(k)
        k_prev = k
    return {"dates": dates, "returns": r, "costs": c, "used": used, "picks": picks, "frozen": frozen, "default": default,
            "surface": surf, "pick_scores": scores_at}


def next_day(m, T: dict, frozen: str) -> dict:
    """The frozen parameters traded at the signal's own close and one day later, as the bots trade (Sharpe over cash,
    development years only, so it is no look at the holdout). A rule that needs the close it is computed from is not
    tradable: found 22 Dec 2026, when IBS fell from 0.59 to 0.17."""
    p = next(x for x in SF.grid_points(m.GRID) if SF.label(x) == frozen)
    late = B.run(m, p, T["days"], T["closes"], T["filters"], delay=1)
    n = sum(1 for d in late["dates"] if d <= bar.DEV_END)
    cash = B.D.returns(T["closes"][D.CASH])[1:]
    spy = B.D.returns(T["closes"][D.BENCHMARK])[1:]
    sh = lambda r: SF.sharpe_excess(r[:n], cash[:n])  # noqa: E731
    out = {"through": bar.DEV_END, "same_close": sh(T["runs"][frozen]["returns"]), "next_day": sh(late["returns"]), "benchmark": sh(spy)}
    out["holds"] = out["next_day"] is not None and out["benchmark"] is not None and out["next_day"] > out["benchmark"]
    return out


def _spec(m, entry: dict, version: int, patches: List[str], n_grid: int, family: str) -> dict:
    return {
        "hypothesis": f"{entry['name']} (v{version}): {entry['hypothesis']}",
        "bot": "long-term", "benchmark": "SPY buy and hold, total return (adjusted closes), same days",
        "metric": "daily net returns; Sharpe over the cash ETF BIL; deflated Sharpe at the family and repository-wide trial counts",
        "criteria": bar.default_criteria("long-term"),
        "data": D.file_hash_inputs(),
        "cost_assumption": f"{B.COST_BPS:g} bp per unit of turnover (bot.config cost_bps), charged on the trade day, "
                           "including the switch between walk-forward parameter sets; re-priced at 0x, 2x, 3x",
        "trial_family": {"name": family, "trials": n_grid},
        "known_biases": [
            "the 2007-2025 market history has been studied by earlier tests in this repository (not unseen for the researcher)",
            "the strategy and its grid come from a published paper, chosen because it fits our accounts and data",
            "ETF universe fixed in advance: survivors of today's ETF market",
        ] + ([f"patched version: the patch ({', '.join(patches)}) was chosen from trades that ended by {bar.VAL_END}, "
              "so the validation years are not clean for the patch; the holdout is"] if patches else []),
        "risk_review_facts": {"symbols": sorted(m.UNIVERSE), "min_symbols": 1, "allowed_universe": list(D.TRADABLE) + list(D.stocks()),
                              "selection": "walk-forward", "selected_through": bar.DEV_END,
                              "overlap_note": "research only; no paper order; the long-term bot is on its own approved policy"},
        "rules": m.RULES, "params_grid": m.GRID, "source_params": m.PARAMS, "patches": patches,
        "library_id": m.LIBRARY_ID, "source": entry.get("source"),
        "windows": {"start": D.START, "selection_to": bar.DEV_END, "validation_to": bar.VAL_END,
                    "holdout": list(HOLDOUT), "replay_only_after": D.LAST_USABLE},
        "loop": "tools/loop (Financial Brain 73.0)",
    }


def _entry_for(m) -> dict:
    e = library.by_id().get(m.LIBRARY_ID)
    if e:
        return e
    return {"id": m.LIBRARY_ID, "name": getattr(m, "NAME", m.ID), "hypothesis": getattr(m, "HYPOTHESIS", m.RULES)}


def run_idea(sid: str, patches: Optional[List[str]] = None, parent: Optional[str] = None, *,
             registry_path: Path = EV.REGISTRY, log_path: Path = M.LOG, holdout_path: Optional[Path] = None,
             write_ledger: bool = True, write_notes: bool = True, global_trials: Optional[int] = None,
             memory_con=None, skip_check: bool = False, bootstrap_n: Optional[int] = None) -> dict:
    """Run one version of one idea through the whole pipeline. Returns the experiment record (also appended to the
    memory log). `patches` = the critic's filters so far (v1 has none)."""
    patches = list(patches or [])
    m = load(sid)
    entry = _entry_for(m)
    version = len(patches) + 1
    family = f"loop:{sid}"
    idea = f"{entry['name']} v{version}" + (f" (patched: {', '.join(patches)})" if patches else "")
    if not skip_check:
        chk = M.check(f"{entry['name']}: {entry.get('hypothesis', '')}", family=family, version=version, con=memory_con)
        owner_rule = sid.startswith("user_") and not (chk["why"] or "").startswith(family)
        if chk["blocked"] and not owner_rule:   # the owner's confirmed rule is tested even if it resembles a dead idea
            rec = {"experiment_id": f"{family}@v{version}:skipped:{_now()}", "idea": idea, "family": family, "version": version,
                   "status": "skipped", "verdict": None, "reason": chk["why"], "trials": 0, "recorded_at": _now(),
                   "results": {"similar": chk["similar"][:3]}}
            return rec
    # rule 2 of the overfitting audit (tools/loop/overfit.py): the holdout is looked at once per idea. The same version
    # twice is refused; any later look at this idea's holdout is one more declared trial and can never be a pass.
    from . import overfit as OF
    looks_path = OF.looks_path_for(log_path)
    look = OF.before_look(family, version, looks_path)
    T = build_tracks(m, patches)
    W = walk_forward(m, T)
    spy = T["closes"][D.BENCHMARK]
    cash = B.D.returns(T["closes"][D.CASH])[1:]
    bench = B.D.returns(spy)[1:]
    dates = W["dates"]
    strat = dict(zip(dates, W["returns"]))
    bmk = dict(zip(dates, bench))
    rf = dict(zip(dates, cash))
    costs = dict(zip(dates, W["costs"]))
    variants = {k: dict(zip(dates, v["returns"])) for k, v in T["runs"].items()} if len(T["runs"]) > 1 else None
    n_grid = len(T["runs"])
    spec = _spec(m, entry, version, patches, n_grid + look["extra_trial"], family)
    if look["burned"]:
        spec["known_biases"].append(f"the holdout was looked at {look['prior']} time(s) before this test for this idea: "
                                    "this look is not out of sample and counts as one more trial (overfitting audit rule 2)")
    proto = EV.register(spec, registry_path)
    vix = _series("^VIX", D.START, D.LAST_USABLE) or None
    tnx = _series("^TNX", D.START, D.LAST_USABLE) or None
    irx = _series("^IRX", D.START, D.LAST_USABLE) or None
    if vix:
        vix = {d: vix.get(d) for d in dates if d in vix} or None
    ev = EV.run(proto["protocol_id"], strat, bmk, registry_path=registry_path, costs=costs, risk_free=rf,
                variants=variants, vix=vix, yield_10y=tnx, yield_3m=irx, global_trials=global_trials, bootstrap_n=bootstrap_n)
    # the holdout look, on the register every look goes to
    try:
        from bot.learn import core as LC, evaluate as LE
        H = LC.Log(holdout_path or (ROOT / "state" / "learn" / "holdout.jsonl"))
        LE.touch_holdout(H, "data/history.csv (daily ETF closes)", HOLDOUT, family, f"{family}@v{version}",
                         f"research loop: one evaluation of protocol {proto['protocol_id']}")
    except Exception as e:  # noqa: BLE001 - a missing register entry is reported, not hidden
        ev.setdefault("loop_problems", []).append(f"holdout register not written: {e}")
    lk = OF.record_look(family, version, by=f"{family}@v{version}", protocol_id=proto["protocol_id"],
                        purpose=f"research loop: one evaluation of protocol {proto['protocol_id']}",
                        declared=bool(look["extra_trial"]), path=looks_path)
    reg4 = regimes4(dates, W["returns"], bench, spy, T["days"])
    shape = SF.summary(m.GRID, W["surface"])
    verdict, reasons = ev["verdict"], list(ev["reasons"])
    if verdict == "pass" and shape["shape"] == "sharp peak":
        verdict = "insufficient evidence"
        reasons.append("the parameter surface is a sharp peak (the loop prefers broad plateaus): not a pass")
    late = next_day(m, T, W["frozen"])
    if verdict == "pass" and not late["holds"]:
        verdict = "insufficient evidence"
        reasons.append("traded one day after the signal, as the bots trade, it no longer beats SPY on the development years")
    if look["burned"] and verdict == "pass":
        verdict = "insufficient evidence"
        reasons.append(f"holdout already used ({look['prior']} earlier look(s) at this idea's holdout): this result is not "
                       "out of sample, so it cannot pass; it needs fresh data (forward shadow record)")
    replay = replay_after(m, patches, W["frozen"])
    trades = B.episodes(T["runs"][W["frozen"]], T["closes"], T["days"])
    status = M.LOOP_STATUS.get(verdict, "inconclusive")
    summary = {
        "verdict": verdict, "harness_verdict": ev["verdict"], "reasons": reasons[:12],
        "strategy": ev["strategy"], "benchmark": ev["benchmark"], "excess": {k: v for k, v in ev["excess"].items() if k != "sharpe_diff_interval"},
        "sharpe_diff_interval": ev["excess"].get("sharpe_diff_interval"),
        "deflated_sharpe": ev["deflated_sharpe"], "probabilistic_sharpe": ev["probabilistic_sharpe"],
        "min_track_record": ev["min_track_record"], "pbo": ev["pbo"], "split": ev["split"],
        "calendar_years": ev["calendar_years"], "cost_sensitivity": ev["cost_sensitivity"],
        "regimes": ev["regimes"], "regimes4": reg4, "surface": shape, "surface_scores": W["surface"],
        "walk_forward_picks": W["picks"], "frozen_params": W["frozen"], "existing_bar": ev["existing_bar"],
        "trial_counts": ev.get("trial_counts"), "replay_after_last_usable": replay, "next_day_trading": late, "trades": len(trades),
        "missing": ev["missing"], "loop_problems": ev.get("loop_problems", []),
        "holdout_look": {k: lk[k] for k in ("look_number", "counts_as_new_trial", "declared_in_protocol", "at")},
        "regime_change": OF.regime_change(dates, W["returns"], spy, T["days"]),
        "error_bars": _error_bars_slim(ev.get("error_bars")),
    }
    rec = {"experiment_id": f"{family}@v{version}:{proto['protocol_id']}", "idea": idea, "family": family,
           "version": version, "parent": parent, "patches": patches, "library_id": m.LIBRARY_ID, "params": W["frozen"],
           "period": [dates[0], dates[-1]], "protocol_id": proto["protocol_id"], "status": status, "verdict": verdict,
           "reason": "; ".join(reasons[:3]) if reasons else "every criterion holds", "trials": n_grid,
           "results": summary, "recorded_at": _now()}
    M.append("experiment", {k: v for k, v in rec.items() if k != "results"} | {"results": _slim(summary)}, log_path)
    if write_notes:
        CHARTS.mkdir(parents=True, exist_ok=True)
        (CHARTS / f"{sid}-v{version}-surface.svg").write_text(
            SF.svg(m.GRID, W["surface"], f"{entry['name']} v{version}: Sharpe by parameters, 2007-2020", W["frozen"]))
    if write_ledger:
        _ledger(entry, version, patches, rec)
    rec["_tracks"] = {"T": T, "W": W, "trades": trades, "evaluation": ev}
    return rec


def _error_bars_slim(eb: Optional[dict]) -> Optional[dict]:
    """The strategy's 95% bootstrap ranges, autocorrelation and drag (tools.evidence.errorbars), small enough for the log."""
    st = (eb or {}).get("strategy")
    if not st:
        return None
    b = st.get("bootstrap") or {}
    pick = lambda k: None if not b.get(k) else {x: b[k][x] for x in ("value", "lo", "hi", "includes_zero")}  # noqa: E731
    return {"sharpe": pick("sharpe"), "cagr": pick("cagr"), "autocorrelated": st.get("autocorrelated"),
            "ljung_box_p": (st.get("ljung_box") or {}).get("p"), "sharpe_lo": (st.get("lo") or {}).get("sharpe_lo"),
            "drag": (st.get("volatility_drag") or {}).get("drag")}


def _slim(s: dict) -> dict:
    """What the memory log keeps (the registry has the full evaluation)."""
    keep = ("verdict", "harness_verdict", "reasons", "strategy", "benchmark", "excess", "deflated_sharpe", "min_track_record",
            "regimes4", "surface", "walk_forward_picks", "frozen_params", "replay_after_last_usable", "trades", "missing",
            "trial_counts", "loop_problems", "holdout_look", "error_bars",
            "next_day_trading")
    out = {k: s.get(k) for k in keep}
    out["pbo"] = None if not s.get("pbo") else {k: s["pbo"].get(k) for k in ("pbo", "n_combinations") if k in s["pbo"]}
    out["split"] = {k: s["split"].get(k) for k in ("development", "validation", "holdout", "out_of_sample", "sharpe_kept_out_of_sample")}
    out["worst_year"] = (s.get("calendar_years") or {}).get("worst_year")
    cs = s.get("cost_sensitivity") or {}
    out["cost_sensitivity"] = cs.get("multiples")
    rc = s.get("regime_change") or {}
    out["regime_change"] = {"average_gap_vs_spy": rc.get("average_gap_vs_spy"),
                            "lost_less_than_spy_in_crash": rc.get("lost_less_than_spy_in_crash")} if rc else None
    return out


def replay_after(m, patches: List[str], frozen: str) -> dict:
    """Dec 2025 to the latest close with the frozen parameters: reported, never used to choose or judge."""
    try:
        px = D.prices(_universe(m), D.START, "2099-12-31")
    except KeyError as e:
        return {"error": str(e)}
    days = D.calendar(px)
    closes = D.aligned(px, days)
    p = dict(x.split("=") for x in frozen.split(","))
    p = {k: type(m.PARAMS[k])(float(v)) if isinstance(m.PARAMS[k], (int, float)) else v for k, v in p.items()}
    bt = B.run(m, p, days, closes, critic.filters(patches))
    idx = [i for i, d in enumerate(bt["dates"]) if d > D.LAST_USABLE]
    if not idx:
        return {"days": 0}
    r = [bt["returns"][i] for i in idx]
    spy = B.D.returns(closes[D.BENCHMARK])[1:]
    b = [spy[i] for i in idx]
    return {"from": bt["dates"][idx[0]], "to": bt["dates"][idx[-1]], "days": len(idx),
            "strategy_return": math.prod(1 + x for x in r) - 1, "benchmark_return": math.prod(1 + x for x in b) - 1,
            "rule": "owner, 9 Dec 2026: replay and learn, no new rules; this period decides nothing"}


def _ledger(entry: dict, version: int, patches: List[str], rec: dict):
    """The verdict goes to the hypothesis ledger: dead, or testing. Never alive (only the owner)."""
    from bot import ledger
    s = rec["results"]
    st = s["strategy"]
    idea = f"Research loop: {entry['name']} ({entry['id']})"
    status = "dead" if rec["verdict"] == "rejected" else "testing"
    why = (f"v{version} {rec['verdict']}" + (f" after patch {patches[-1]}" if patches else "") + ": " + rec["reason"])[:400]
    dsr = (s["deflated_sharpe"].get("global") or {}).get("value")
    ev = (f"{rec['period'][0]} to {rec['period'][1]}, protocol {rec['protocol_id']}: CAGR {st['cagr']:.1%}, worst fall "
          f"{st['worst_fall']:.1%}, Sharpe {st['sharpe']:.2f} vs SPY {s['benchmark']['sharpe']:.2f}; deflated Sharpe "
          f"(global count) {'n/a' if dsr is None else round(dsr, 3)}; grid {rec['trials']} per version")
    ledger.record(idea, "long-term", status, why, ev, rewrite=version > 1, variants=rec["trials"] * version)


def critique(rec: dict, *, log_path: Path = M.LOG, **kw) -> List[dict]:
    """The critic's loop for one tested version: while the version lost money and the family has patches left, write
    the post-mortem, and if a failure pattern qualifies, run the patched version through the whole pipeline.
    Returns the post-mortems (each with the patched experiment, if any)."""
    out = []
    while rec.get("_tracks") and rec["version"] < critic.MAX_VERSION:
        ev = rec["_tracks"]["evaluation"]
        if not critic.lost_money(dict(ev, verdict=rec["verdict"])):
            break
        T = rec["_tracks"]["T"]
        an = critic.analyse(rec["_tracks"]["trades"], T["closes"], T["days"], rec.get("patches", []))
        breaks = critic.regime_breaks(ev, rec["results"].get("regimes4"))
        sid = rec["family"].split(":", 1)[1]
        text = critic.postmortem_text(rec["idea"], rec["version"], an, an["pattern"], breaks, dict(ev, verdict=rec["verdict"]))
        pm_id = f"PM-{rec['family']}@v{rec['version']}"
        patch = None if not an["pattern"] else {"name": an["pattern"], "text": critic.PATCH_TEXT[an["pattern"]],
                                                "new_version": rec["version"] + 1}
        M.append("postmortem", {"postmortem_id": pm_id, "family": rec["family"], "version": rec["version"],
                                "experiment_id": rec["experiment_id"], "losing_trades": an["losing_trades"],
                                "trades_studied": an["trades_studied"], "pattern": an["pattern"], "patch": patch,
                                "tags": an["tags"], "rule": an["rule"], "regime_breaks": breaks, "text": text,
                                "recorded_at": _now()}, log_path)
        pm = {"postmortem_id": pm_id, "family": rec["family"], "version": rec["version"], "text": text, "analysis": an,
              "patch": patch, "regime_breaks": breaks, "patched": None}
        out.append(pm)
        if not patch:
            break
        new = run_idea(sid, rec.get("patches", []) + [an["pattern"]], parent=rec["experiment_id"], log_path=log_path, **kw)
        old_val = ((rec["results"].get("split") or {}).get("validation") or {}).get("strategy_sharpe")
        new_val = ((new.get("results") or {}).get("split") or {}).get("validation", {}).get("strategy_sharpe") if new.get("results") else None
        improved = old_val is not None and new_val is not None and new_val > old_val
        survived = new.get("verdict") == "pass"
        M.append("patch_outcome", {"postmortem_id": pm_id, "family": rec["family"], "version": new.get("version"),
                                   "pattern": an["pattern"], "patch": patch, "survived": survived, "improved": improved,
                                   "validation_sharpe_before": old_val, "validation_sharpe_after": new_val,
                                   "verdict_after": new.get("verdict"), "experiment_id": new.get("experiment_id"),
                                   "recorded_at": _now()}, log_path)
        pm["patched"] = {"experiment_id": new.get("experiment_id"), "verdict": new.get("verdict"), "survived": survived,
                         "improved_validation": improved, "validation_sharpe_before": old_val,
                         "validation_sharpe_after": new_val, "status": new.get("status"), "reason": new.get("reason")}
        if new.get("status") == "skipped" or survived:
            break
        rec = new
    return out


def loop_runnable(family: str) -> bool:
    """True for a family the loop can rebuild itself (a module in tools/loop/strategies). Pairs, stat arb and merger
    arb file their results in the same experiment log, but their tracks live in their own tools, not here."""
    from .strategies import all_ids
    return str(family).split(":", 1)[-1] in set(all_ids())


def track_for(sid: str, patches: List[str], frozen: str, end: str = D.LAST_USABLE) -> dict:
    """One version's frozen-parameter back-test (for the portfolio and the dashboard; registers nothing)."""
    m = load(sid)
    px = D.prices(_universe(m), D.START, end)
    days = D.calendar(px)
    closes = D.aligned(px, days)
    p = dict(x.split("=") for x in frozen.split(","))
    p = {k: type(m.PARAMS[k])(float(v)) for k, v in p.items()}
    bt = B.run(m, p, days, closes, critic.filters(patches))
    return {"returns": dict(zip(bt["dates"], bt["returns"])), "weights": dict(zip(bt["dates"], bt["weights"])),
            "stats": B.stats(bt["returns"])}
