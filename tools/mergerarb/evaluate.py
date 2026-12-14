"""Evaluate the merger-arbitrage rules with the research loop's evidence pipeline (tools.evidence, the loop's windows,
memory log and ledger rules). Research only.

  1. the variant tracks (data/mergerarb/tracks.json, built in GitHub from Alpaca bars) are the 16 grid points of
     rules.GRID; each is a counted trial
  2. walk-forward choice like tools/loop/pipeline.py: each year from FIRST_WF_YEAR to 2020 uses the grid point with the
     best smoothed excess Sharpe on the years before it (before FIRST_WF_YEAR: the default rule); the 2020 pick is frozen
     for validation (2021-2022) and the holdout (2023 to 28 Nov 2025), which choose nothing
  3. one protocol registered, evaluated once (tools.evidence): deflated Sharpe at the family and repository-wide trial
     counts, bootstrap, PBO over the grid, regimes, costs 0x/2x/3x, the independent risk review
  4. Dec 2025 onward is reported only (owner's rule of 9 Dec 2026)
  5. the experiment goes into the loop's memory log, the holdout look into the holdout register, the verdict into the
     ledger (dead or testing, never alive)
The hedged stock-deal variant goes through the same steps as its own family, marked research only (it needs a short).
"""
from __future__ import annotations

import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from tools import evidence as EV
from tools.evidence import bar
from tools.loop import data as D
from tools.loop import memory as M
from tools.loop import pipeline as PL
from tools.loop import surface as SF

from . import rules as R
from . import sim as SIM

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "mergerarb"
TRACKS = DATA / "tracks.json"
RESULT = DATA / "evaluation.json"
FIRST_WF_YEAR = 2018
FAMILIES = {
    "cash": {"family": "loop:merger_arb_cash", "name": "Merger arbitrage, cash deals, long target only",
             "account_fit": True},
    "hedged": {"family": "loop:merger_arb_hedged", "name": "Merger arbitrage, stock deals, long target short acquirer",
               "account_fit": False},
}


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def bench(dates: List[str]) -> (Dict[str, float], Dict[str, float], list, list):
    px = D.prices([D.BENCHMARK, D.CASH], "2015-01-01", "2099-12-31")
    days = D.calendar(px)
    cl = D.aligned(px, days)
    spy_r = dict(zip(days[1:], D.returns(cl[D.BENCHMARK])[1:]))
    bil_r = dict(zip(days[1:], D.returns(cl[D.CASH])[1:]))
    return spy_r, bil_r, days, cl[D.BENCHMARK]


def walk_forward(dates: List[str], variants: Dict[str, Dict], cash: List[float]) -> dict:
    """Same rule as tools/loop/pipeline.walk_forward, on precomputed variant tracks."""
    pts = SF.grid_points(R.GRID)
    key = {SF.label(p): R.label(p) for p in pts}
    runs = {SF.label(p): variants[key[SF.label(p)]] for p in pts}
    default = SF.label({k: R.PARAMS[k] for k in R.GRID})
    picks, scores_at = {}, {}
    last_year = int(bar.DEV_END[:4])
    for y in range(FIRST_WF_YEAR, last_year + 1):
        n = sum(1 for d in dates if d <= f"{y - 1}-12-31")
        sc = {k: SF.sharpe_excess(v["returns"][:n], cash[:n]) for k, v in runs.items()}
        p, s = SF.pick(R.GRID, sc, {k: R.PARAMS[k] for k in R.GRID})
        picks[y] = SF.label(p)
        scores_at[y] = s
    frozen = picks.get(last_year, default)
    n_dev = sum(1 for d in dates if d <= bar.DEV_END)
    surf = {k: SF.sharpe_excess(v["returns"][:n_dev], cash[:n_dev]) for k, v in runs.items()}
    r, c, used = [], [], []
    for j, d in enumerate(dates):
        y = int(d[:4])
        k = default if y < FIRST_WF_YEAR else picks.get(y, frozen)
        r.append(runs[k]["returns"][j])
        c.append(runs[k]["costs"][j])
        used.append(k)
    return {"returns": r, "costs": c, "used": used, "picks": picks, "frozen": frozen, "default": default,
            "surface": surf, "pick_scores": scores_at, "runs": runs}


def _spec(kind: str, n_grid: int, extra_bias: List[str], data_files: Optional[List[str]] = None) -> dict:
    f = FAMILIES[kind]
    return {
        "hypothesis": (f"{f['name']}: buying the target after its first deal filing (and, for stock deals, shorting the "
                       "acquirer at the exchange ratio) earns the deal spread; the rules in tools/mergerarb/rules.py "
                       "decide which deals qualify and how much each may hold so a break costs at most 1% of equity"),
        "bot": "long-term", "benchmark": "SPY buy and hold, total return (adjusted closes), same days",
        "metric": "daily net returns; Sharpe over the cash ETF BIL; deflated Sharpe at the family and repository-wide trial counts",
        "criteria": bar.default_criteria("long-term"),
        "data": data_files or ["data/mergerarb/tracks.json", "data/mergerarb/deals.jsonl"],
        "cost_assumption": f"{R.COST_BPS:g} bp per side on every buy and every sale before completion, none on the cash "
                           f"payout at completion; short borrow {R.BORROW_BPS_YEAR:g} bp a year (hedged only); "
                           "re-priced at 0x, 2x, 3x",
        "trial_family": {"name": f["family"], "trials": n_grid},
        "known_biases": [
            "deals enter the sample when the target first files a deal document; deals that broke before any filing are "
            "invisible to the rule (it could not have entered them either), so the break rate is for filed deals",
            "target symbols come from the filing text or Alpaca's asset names; deals whose symbol or price check failed "
            "are left out (counted in data/mergerarb/prices_summary.json), not at random",
            "deal terms and outcomes are parsed from SEC text with regular expressions; a wrong parse is removed only by "
            "the price check (60%-115% of the cash price)",
            "Alpaca SIP daily bars start in 2016, so the development period is 2016-2020 only (five years)",
            "the rules were written by a researcher who knows merger arbitrage's published history (Mitchell and "
            "Pulvino 2001: returns like selling index puts)",
        ] + extra_bias,
        "risk_review_facts": {"symbols": ["many single stocks (deal targets)"], "min_symbols": 1,
                              "allowed_universe": ["US-listed deal targets"], "selection": "walk-forward",
                              "selected_through": bar.DEV_END,
                              "overlap_note": "research only; no paper order; " +
                                              ("fits the long-only accounts" if f["account_fit"] else
                                               "NOT eligible for either account: needs a short sale")},
        "rules": R.__doc__, "params_grid": R.GRID, "source_params": R.PARAMS,
        "windows": {"start": "2016-03-01", "selection_to": bar.DEV_END, "validation_to": bar.VAL_END,
                    "holdout": list(PL.HOLDOUT), "replay_only_after": D.LAST_USABLE},
        "loop": "tools/mergerarb (merger arbitrage, owner request 14 Dec 2026) on tools/loop's windows",
    }


def evaluate_family(kind: str, T: dict, *, registry_path: Path = EV.REGISTRY, log_path: Path = M.LOG,
                    holdout_path: Optional[Path] = None, write_ledger: bool = True, bootstrap_n: Optional[int] = None,
                    global_trials: Optional[int] = None, data_files: Optional[List[str]] = None) -> dict:
    variants = T["variants"] if kind == "cash" else T["hedged"]
    all_dates = T["dates"]
    spy_r, bil_r, sdays, spy_cl = bench(all_dates)
    keep = [i for i, d in enumerate(all_dates) if d in spy_r and d <= D.LAST_USABLE]
    dates = [all_dates[i] for i in keep]
    vv = {k: {"returns": [v["returns"][i] for i in keep], "costs": [v["costs"][i] for i in keep]} for k, v in variants.items()}
    cash = [bil_r[d] or 0.0 for d in dates]
    W = walk_forward(dates, vv, cash)
    strat = dict(zip(dates, W["returns"]))
    bmk = {d: spy_r[d] for d in dates}
    rf = {d: bil_r[d] or 0.0 for d in dates}
    costs = dict(zip(dates, W["costs"]))
    var = {k: dict(zip(dates, v["returns"])) for k, v in W["runs"].items()}
    spec = _spec(kind, len(variants), [], data_files)
    proto = EV.register(spec, registry_path)
    ev = EV.run(proto["protocol_id"], strat, bmk, registry_path=registry_path, costs=costs, risk_free=rf, variants=var,
                bootstrap_n=bootstrap_n, global_trials=global_trials)
    try:
        from bot.learn import core as LC, evaluate as LE
        H = LC.Log(holdout_path or (ROOT / "state" / "learn" / "holdout.jsonl"))
        LE.touch_holdout(H, "data/mergerarb/tracks.json (derived daily returns)", PL.HOLDOUT, FAMILIES[kind]["family"],
                         f"{FAMILIES[kind]['family']}@v1", f"merger arbitrage: one evaluation of protocol {proto['protocol_id']}")
    except Exception as e:  # noqa: BLE001
        ev.setdefault("loop_problems", []).append(f"holdout register not written: {e}")
    reg4 = PL.regimes4(dates, W["returns"], [bmk[d] for d in dates], spy_cl, sdays)
    shape = SF.summary(R.GRID, W["surface"])
    verdict, reasons = ev["verdict"], list(ev["reasons"])
    if verdict == "pass" and shape["shape"] == "sharp peak":
        verdict, reasons = "insufficient evidence", reasons + ["the parameter surface is a sharp peak: not a pass"]
    if verdict == "pass" and not FAMILIES[kind]["account_fit"]:
        verdict, reasons = "insufficient evidence", reasons + ["needs a short sale: not eligible for the long-only accounts"]
    frozen_key = dict(zip([SF.label(p) for p in SF.grid_points(R.GRID)], [R.label(p) for p in SF.grid_points(R.GRID)]))[W["frozen"]]
    fz = variants[frozen_key]
    after = [i for i, d in enumerate(all_dates) if d > D.LAST_USABLE]
    replay = None
    if after:
        rr = [fz["returns"][i] for i in after]
        bb = [spy_r.get(all_dates[i]) or 0.0 for i in after]
        replay = {"from": all_dates[after[0]], "to": all_dates[after[-1]], "days": len(after),
                  "strategy_return": math.prod(1 + x for x in rr) - 1, "benchmark_return": math.prod(1 + x for x in bb) - 1,
                  "rule": "owner, 9 Dec 2026: replay and learn, no new rules; this period decides nothing"}
    trades_frozen = [t for t in fz["trades"] if t["entry"] <= D.LAST_USABLE]
    exposure = [fz["exposure"][i] for i in keep]
    summary = {
        "verdict": verdict, "harness_verdict": ev["verdict"], "reasons": reasons[:12], "strategy": ev["strategy"],
        "benchmark": ev["benchmark"], "excess": {k: v for k, v in ev["excess"].items() if k != "sharpe_diff_interval"},
        "deflated_sharpe": ev["deflated_sharpe"], "min_track_record": ev["min_track_record"], "pbo": ev["pbo"],
        "split": ev["split"], "calendar_years": ev["calendar_years"], "cost_sensitivity": ev["cost_sensitivity"],
        "regimes4": reg4, "surface": shape, "surface_scores": W["surface"], "walk_forward_picks": W["picks"],
        "frozen_params": frozen_key, "existing_bar": ev["existing_bar"], "trial_counts": ev.get("trial_counts"),
        "replay_after_last_usable": replay, "deal_stats_frozen": SIM.deal_stats(trades_frozen),
        "mean_exposure": sum(exposure) / len(exposure) if exposure else None,
        "beta_to_spy": _beta(W["returns"], [bmk[d] for d in dates]),
        "missing": ev["missing"], "loop_problems": ev.get("loop_problems", []),
    }
    rec = {"experiment_id": f"{FAMILIES[kind]['family']}@v1:{proto['protocol_id']}", "idea": FAMILIES[kind]["name"],
           "family": FAMILIES[kind]["family"], "version": 1, "parent": None, "patches": [], "library_id": "MERGER-ARB",
           "params": frozen_key, "period": [dates[0], dates[-1]], "protocol_id": proto["protocol_id"],
           "status": M.LOOP_STATUS.get(verdict, "inconclusive"), "verdict": verdict,
           "reason": "; ".join(reasons[:3]) if reasons else "every criterion holds", "trials": len(variants),
           "recorded_at": _now()}
    M.append("experiment", dict(rec, results=PL._slim(dict(summary, harness_verdict=ev["verdict"]))), log_path)
    if write_ledger:
        _ledger(kind, rec, summary)
    rec["results"] = summary
    return rec


def _beta(r: List[float], b: List[float]) -> Optional[float]:
    n = len(r)
    if n < 60:
        return None
    mr, mb = sum(r) / n, sum(b) / n
    vb = sum((x - mb) ** 2 for x in b)
    return sum((x - mr) * (y - mb) for x, y in zip(r, b)) / vb if vb > 0 else None


def _ledger(kind: str, rec: dict, s: dict):
    from bot import ledger
    st = s["strategy"]
    dsr = (s["deflated_sharpe"].get("global") or {}).get("value")
    status = "dead" if rec["verdict"] == "rejected" else "testing"
    why = (f"v1 {rec['verdict']}: " + rec["reason"])[:400]
    evn = (f"{rec['period'][0]} to {rec['period'][1]}, protocol {rec['protocol_id']}: CAGR {st['cagr']:.1%}, worst fall "
           f"{st['worst_fall']:.1%}, Sharpe {st['sharpe']:.2f} vs SPY {s['benchmark']['sharpe']:.2f}; deflated Sharpe "
           f"(global count) {'n/a' if dsr is None else round(dsr, 3)}; grid {rec['trials']}; "
           f"{'fits the long-only accounts' if FAMILIES[kind]['account_fit'] else 'research only (needs a short)'}")
    ledger.record(f"Merger arbitrage: {FAMILIES[kind]['name']}", "long-term", status, why, evn, variants=rec["trials"])


def main(argv=None) -> int:
    argv = list(argv or [])
    T = json.loads(TRACKS.read_text())
    out = {"evaluated_at": _now(), "families": {}}
    for kind in ("cash", "hedged"):
        if not T.get("variants" if kind == "cash" else "hedged"):
            continue
        rec = evaluate_family(kind, T, write_ledger="--no-ledger" not in argv)
        out["families"][kind] = rec
        r = rec["results"]
        print(f"{kind}: {rec['verdict']} ({rec['reason'][:160]}); CAGR {r['strategy']['cagr']:.2%}, Sharpe "
              f"{r['strategy']['sharpe']:.2f} vs SPY {r['benchmark']['sharpe']:.2f}; frozen {rec['params']}")
    RESULT.write_text(json.dumps(out, indent=1, sort_keys=True, default=str))
    from . import report
    report.write()
    return 0


def status() -> int:
    for name in ("deals.jsonl", "deals_summary.json", "deal_metrics.jsonl", "tracks.json", "event_study.json",
                 "prices_summary.json", "evaluation.json"):
        p = DATA / name
        print(f"{name:24s} {'present' if p.exists() else 'missing'}" + (f" ({p.stat().st_size // 1024} KB)" if p.exists() else ""))
    if (DATA / "deals_summary.json").exists():
        s = json.loads((DATA / "deals_summary.json").read_text())
        print(f"deals: {s['target_deals']} target deals of {s['records']} records; break rate {s['break_rate']}")
    if RESULT.exists():
        for k, v in json.loads(RESULT.read_text())["families"].items():
            print(f"{k}: {v['verdict']} - {v['reason'][:120]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
