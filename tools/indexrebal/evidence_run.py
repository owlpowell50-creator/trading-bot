"""Every index-rebalancing rule goes through the research loop's evidence pipeline (tools/loop/pipeline.py, PLAYBOOK
section 29), step for step, with the loop's own functions:

  walk-forward parameter choice to 2020 only (pipeline.walk_forward, smoothed Sharpe), validation 2021-2022 and the
  holdout 2023 to 2025-11-28 never used to choose; the protocol registered on tools.evidence's registry before it is
  evaluated once (deflated Sharpe at the family and repository-wide trial counts, minimum track record, bootstrap,
  PBO over the grid, regimes, costs at 0x/1x/2x/3x, the independent risk review); the holdout look written to the
  holdout register; four market regimes; the parameter surface (a pass on a sharp peak is downgraded); Dec 2025 on
  replayed with the frozen parameters and reported only.

Differences from pipeline.run_idea, and why: the experiment goes to this study's own hash-chained log
(state/indexrebal/experiments.jsonl, same format, through tools.loop.memory.append) instead of the loop's log, and the
ledger verdict is written as a PROPOSAL (state/indexrebal/ledger_proposals.json) for the bot that owns the ledger,
because one writer per file (coordinator's note, 14 Dec 2026). Nothing is promoted; nothing trades.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, List, Optional

from tools import evidence as EV
from tools.evidence import bar
from tools.loop import backtest as B, data as D, memory as M, pipeline as P, surface as SF

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "indexrebal"
LOG = STATE / "experiments.jsonl"
PROPOSALS = STATE / "ledger_proposals.json"
RESULTS = STATE / "results"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def spec_for(name: str, family: str, hypothesis: str, rules: str, grid: dict, params: dict, n_grid: int,
             data: List[dict], symbols: List[str], cost: str, biases: List[str], source: str) -> dict:
    return {
        "hypothesis": f"{name}: {hypothesis}",
        "bot": "long-term", "benchmark": "SPY buy and hold, total return (adjusted closes), same days",
        "metric": "daily net returns; Sharpe over the cash ETF BIL; deflated Sharpe at the family and repository-wide trial counts",
        "criteria": bar.default_criteria("long-term"),
        "data": data,
        "cost_assumption": cost,
        "trial_family": {"name": family, "trials": n_grid},
        "known_biases": [
            "the 2007-2025 market history has been studied by earlier tests in this repository (not unseen for the researcher)",
        ] + biases,
        "risk_review_facts": {"symbols": symbols, "min_symbols": 1, "allowed_universe": list(D.TRADABLE),
                              "selection": "walk-forward", "selected_through": bar.DEV_END,
                              "overlap_note": "research only; no paper order; the long-term bot is on its own approved policy"},
        "rules": rules, "params_grid": grid, "source_params": params, "patches": [],
        "source": source,
        "windows": {"start": D.START, "selection_to": bar.DEV_END, "validation_to": bar.VAL_END,
                    "holdout": list(P.HOLDOUT), "replay_only_after": D.LAST_USABLE},
        "loop": "tools/indexrebal through tools/loop's pipeline functions",
    }


def evaluate(sid: str, name: str, spec: dict, T: dict, replay: dict, *, registry_path: Path = EV.REGISTRY,
             log_path: Path = LOG, holdout_path: Optional[Path] = None, global_trials: Optional[int] = None,
             bootstrap_n: Optional[int] = None, write: bool = True) -> dict:
    """T = {"days", "closes" (with BIL and SPY), "runs" {label: {"dates","returns","costs","weights"}}} on
    D.START..D.LAST_USABLE. Registers the protocol, evaluates it once, logs the experiment. Returns the record."""
    grid, params = spec["params_grid"], spec["source_params"]
    mod = SimpleNamespace(GRID=grid, PARAMS=params)
    W = P.walk_forward(mod, T)
    spy = T["closes"][D.BENCHMARK]
    cash = B.D.returns(T["closes"][D.CASH])[1:]
    bench = B.D.returns(spy)[1:]
    dates = W["dates"]
    strat = dict(zip(dates, W["returns"]))
    bmk = dict(zip(dates, bench))
    rf = dict(zip(dates, cash))
    costs = dict(zip(dates, W["costs"]))
    variants = {k: dict(zip(dates, v["returns"])) for k, v in T["runs"].items()} if len(T["runs"]) > 1 else None
    proto = EV.register(spec, registry_path)
    vix = P._series("^VIX", D.START, D.LAST_USABLE) or None
    tnx = P._series("^TNX", D.START, D.LAST_USABLE) or None
    if vix:
        vix = {d: vix.get(d) for d in dates if d in vix} or None
    ev = EV.run(proto["protocol_id"], strat, bmk, registry_path=registry_path, costs=costs, risk_free=rf,
                variants=variants, vix=vix, yield_10y=tnx, global_trials=global_trials, bootstrap_n=bootstrap_n)
    family = spec["trial_family"]["name"]
    try:
        from bot.learn import core as LC, evaluate as LE
        H = LC.Log(holdout_path or (ROOT / "state" / "learn" / "holdout.jsonl"))
        LE.touch_holdout(H, "data/history.csv and the index-rebalancing data", P.HOLDOUT, family, f"{family}@v1",
                         f"index rebalancing study: one evaluation of protocol {proto['protocol_id']}")
    except Exception as e:  # noqa: BLE001 - reported, not hidden
        ev.setdefault("loop_problems", []).append(f"holdout register not written: {e}")
    reg4 = P.regimes4(dates, W["returns"], bench, spy, T["days"])
    shape = SF.summary(grid, W["surface"])
    verdict, reasons = ev["verdict"], list(ev["reasons"])
    if verdict == "pass" and shape["shape"] == "sharp peak":
        verdict = "insufficient evidence"
        reasons.append("the parameter surface is a sharp peak (the loop prefers broad plateaus): not a pass")
    summary = {
        "verdict": verdict, "harness_verdict": ev["verdict"], "reasons": reasons[:12],
        "strategy": ev["strategy"], "benchmark": ev["benchmark"],
        "excess": {k: v for k, v in ev["excess"].items() if k != "sharpe_diff_interval"},
        "sharpe_diff_interval": ev["excess"].get("sharpe_diff_interval"),
        "deflated_sharpe": ev["deflated_sharpe"], "probabilistic_sharpe": ev["probabilistic_sharpe"],
        "min_track_record": ev["min_track_record"], "pbo": ev["pbo"], "split": ev["split"],
        "calendar_years": ev["calendar_years"], "cost_sensitivity": ev["cost_sensitivity"],
        "regimes": ev["regimes"], "regimes4": reg4, "surface": shape, "surface_scores": W["surface"],
        "walk_forward_picks": W["picks"], "frozen_params": W["frozen"], "existing_bar": ev["existing_bar"],
        "trial_counts": ev.get("trial_counts"), "replay_after_last_usable": replay,
        "missing": ev["missing"], "loop_problems": ev.get("loop_problems", []),
    }
    status = M.LOOP_STATUS.get(verdict, "inconclusive")
    rec = {"experiment_id": f"{family}@v1:{proto['protocol_id']}", "idea": f"{name} v1", "family": family, "version": 1,
           "parent": None, "patches": [], "library_id": sid, "params": W["frozen"], "period": [dates[0], dates[-1]],
           "protocol_id": proto["protocol_id"], "status": status, "verdict": verdict,
           "reason": "; ".join(reasons[:3]) if reasons else "every criterion holds", "trials": len(T["runs"]),
           "results": summary, "recorded_at": _now()}
    if write:
        STATE.mkdir(parents=True, exist_ok=True)
        M.append("experiment", {k: v for k, v in rec.items() if k != "results"} | {"results": P._slim(summary)}, log_path)
        RESULTS.mkdir(parents=True, exist_ok=True)
        (RESULTS / f"{sid}.json").write_text(json.dumps(rec, indent=1, default=str) + "\n")
        propose_ledger(name, rec)
    return rec


def propose_ledger(name: str, rec: dict, path: Path = PROPOSALS):
    """The verdict as the ledger line it should become (dead or testing, never alive), for the ledger's owner."""
    s = rec["results"]
    st = s["strategy"]
    dsr = (s["deflated_sharpe"].get("global") or {}).get("value")
    item = {"idea": f"Index rebalancing: {name}", "area": "long-term",
            "status": "dead" if rec["verdict"] == "rejected" else "testing",
            "why": f"v1 {rec['verdict']}: {rec['reason']}"[:400],
            "evidence": (f"{rec['period'][0]} to {rec['period'][1]}, protocol {rec['protocol_id']}: CAGR {st['cagr']:.1%}, "
                         f"worst fall {st['worst_fall']:.1%}, Sharpe {st['sharpe']:.2f} vs SPY {s['benchmark']['sharpe']:.2f}; "
                         f"deflated Sharpe (global count) {'n/a' if dsr is None else round(dsr, 3)}; grid {rec['trials']}"),
            "variants": rec["trials"], "experiment_id": rec["experiment_id"], "proposed_at": _now()}
    cur = json.loads(path.read_text()) if path.exists() else []
    cur = [x for x in cur if x["idea"] != item["idea"]] + [item]
    path.write_text(json.dumps(cur, indent=1) + "\n")


def window_stats(dates: List[str], r: List[float], b: List[float], start: str, end: str) -> dict:
    xs = [(x, y) for d, x, y in zip(dates, r, b) if start <= d <= end]
    if not xs:
        return {}
    tr = lambda v: math.prod(1 + a for a in v) - 1
    return {"from": start, "to": end, "days": len(xs), "strategy_return": tr([x for x, _ in xs]),
            "benchmark_return": tr([y for _, y in xs])}
