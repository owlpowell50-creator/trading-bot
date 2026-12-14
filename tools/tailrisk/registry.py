"""The protocol (every choice fixed before the first run) and the hash-chained log of runs and holdout looks.

state/tailrisk/log.jsonl (bot.learn.core.Log: append-only, each record carries the previous one's hash):
  protocol      the frozen choices below and their sha256; a changed choice is a new protocol id, never an edit
  holdout_look  written BEFORE the holdout numbers are computed: one look per protocol counts as the formal one;
                later looks are logged as repeats and the report says so
  run           what a run produced (file hash of state/tailrisk/latest.json, the headline numbers)
When the overfitting audit's look log exists (tools/loop/overfit.py, PR 68) the look is recorded there too.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Optional

from bot.learn.core import Log

from tools.loop import data as D

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "tailrisk"
LOG = STATE / "log.jsonl"
FAMILY = "tailrisk-portfolio"

PROTOCOL = {
    "id": "TRP-1",
    "family": FAMILY,
    "question": "Out of sample, does a minimum-CVaR (Rockafellar-Uryasev) portfolio lose less in its worst 5% of days "
                "than a mean-variance portfolio on the same assets and limits, and at what cost in return?",
    "universe_main": list(D.MULTI_ASSET),
    "universe_variant": list(D.MULTI_ASSET) + ["core@v1 sleeve (information only)"],
    "alpha": 0.95,
    "lookback_days": 756,
    "rebalance": "close of the last trading day of each month",
    "limits": "bot.risk_lock: long only, fully invested, no leverage, each ETF <= max_single_asset",
    "costs": "tools.loop.backtest.COST_BPS per unit of turnover",
    "policies": ["min-CVaR", "min-variance", "min-CVaR @ EW return", "mean-variance @ EW return"],
    "benchmarks": ["equal weight", "60/40 SPY/IEF", "SPY"],
    "primary_comparison": "CVaR95 of min-CVaR minus CVaR95 of min-variance, development+validation+holdout pooled, "
                          "paired block bootstrap (21 days, 1000 draws, seed 11)",
    "windows": {"development": "to 2020-12-31", "validation": "2021-2022", "holdout": f"2023-01-01..{D.LAST_USABLE}",
                "replay": "2025-12-01 on, shown only"},
    "frontier_window": f"{D.START}..2020-12-31 (descriptive, in sample)",
}


def protocol_hash(p: dict = PROTOCOL) -> str:
    return hashlib.sha256(json.dumps(p, sort_keys=True).encode()).hexdigest()


def log(path: Optional[Path] = None) -> Log:
    return Log(path or LOG)


def register(path: Optional[Path] = None) -> dict:
    """Write the protocol once. The same id with a different hash means a choice changed after registration:
    refuse (fail closed); a new choice needs a new id."""
    L = log(path)
    h = protocol_hash()
    old = L.get(PROTOCOL["id"])
    if old is not None and old["data"]["sha256"] != h:
        raise RuntimeError(f"{PROTOCOL['id']} was registered with hash {old['data']['sha256'][:12]}, the code now "
                           f"hashes to {h[:12]}: a frozen choice changed. Register a new protocol id instead.")
    rec, _ = L.append("protocol", PROTOCOL["id"], {"sha256": h, "protocol": PROTOCOL}, "tools/tailrisk/registry.py")
    return rec


def record_look(purpose: str, path: Optional[Path] = None) -> dict:
    L = log(path)
    n = sum(1 for r in L.load() if r["kind"] == "holdout_look" and r["data"]["protocol"] == PROTOCOL["id"])
    rid = f"{PROTOCOL['id']}-look-{n + 1}"
    rec, _ = L.append("holdout_look", rid, {"protocol": PROTOCOL["id"], "window": PROTOCOL["windows"]["holdout"],
                                             "formal": n == 0, "purpose": purpose}, "tools/tailrisk/walk.py")
    if path is None:
        try:  # pragma: no cover - only once PR 68 is merged
            from tools.loop import overfit
            overfit.record_look(FAMILY, 1, by="tools/tailrisk", purpose=purpose, formal=n == 0,
                                source="tools/tailrisk/walk.py")
        except (ImportError, AttributeError, TypeError):
            pass
    return {"id": rid, "formal": n == 0, "earlier_looks": n}


def record_run(data: dict, path: Optional[Path] = None) -> dict:
    L = log(path)
    n = sum(1 for r in L.load() if r["kind"] == "run")
    rec, _ = L.append("run", f"{PROTOCOL['id']}-run-{n + 1}", data, "tools/tailrisk/__main__.py",
                      ref=PROTOCOL["id"])
    return rec


def verify(path: Optional[Path] = None) -> list:
    L = log(path)
    problems = []
    ok, errs = L.verify()
    if not ok:
        problems += [f"log chain: {e}" for e in errs]
    reg = L.get(PROTOCOL["id"])
    if reg is None:
        problems.append(f"protocol {PROTOCOL['id']} is not registered")
    elif reg["data"]["sha256"] != protocol_hash():
        problems.append(f"protocol {PROTOCOL['id']} changed after registration")
    return problems
