"""The project's acceptance bar, read from the code that already applies it. Nothing here is a new threshold.

Standard S40 (record FB40-PROTOCOL in state/learn/challengers.jsonl, written 4 Dec 2026) with the 39.0 criteria
(bot.learn.evaluate.DEFAULT_CRITERIA) and the FB46 lab's promotion rule (tools/fb46/lab.py SPEC). Where a value has
a name it is imported. Where the existing code only holds it as a literal, it is read from that code's own source
with `ast` (no second copy to drift), and the import fails loudly if the source no longer says it:

  value                 source                                                                   how
  DSR_MIN               bot.learn.evaluate.risk_review, meta.get("dsr_min", ...)                 ast (no named constant)
  WORST_YEAR_LIMIT      bot.learn.evaluate.risk_review, meta.get("worst_year_limit", ...)        ast (no named constant)
  MIN_TRACK_YEARS       tools/fb40_daytrade.py, check E1 (x["years"] >= ...)                     ast (no named constant)
  MIN_SHARPE_GAIN       bot.learn.evaluate.DEFAULT_CRITERIA["min_validation_sharpe_gain"]        import
  MAX_BOOTSTRAP_P       bot.learn.evaluate.DEFAULT_CRITERIA["max_bootstrap_p"]                   import
  MIN_TEST_DAYS         bot.learn.evaluate.DEFAULT_CRITERIA["min_test_days"]                     import
  WORST_FALL_LIMIT      long-term: tools/fb40_longterm.py DD_LIMIT; day-trader: bot.killswitch   ast (needs numpy) / import
  DEV_END, VAL_END,     tools/learn_challengers.py                                               ast (needs numpy)
  EMBARGO
  BOOTSTRAP             defaults of bot.learn.evaluate.block_bootstrap_p (n, block, seed)        inspect.signature
  COSTS                 tools.costs.ASSUMED_BP, bot.config.DEFAULTS["cost_bps"],                 import
                        bot.reality.execution.DEFAULT_COSTS

Modules that import numpy cannot be imported where only the standard library is installed (this Mac), so their
module-level constants are read from the file's syntax tree; tests/test_evidence_bar.py checks the two agree
wherever numpy is present.

Not in this bar because no threshold for it exists anywhere in the repository: the probability of backtest
overfitting (CSCV). The engine reports it; it is not a pass criterion.
"""
from __future__ import annotations

import ast
import inspect
from pathlib import Path
from typing import Dict, List

from bot import config as _config
from bot import killswitch as _killswitch
from bot.learn import evaluate as _E
from bot.reality import execution as _execution
from tools import costs as _costs

ROOT = Path(__file__).resolve().parents[2]


class BarSourceChanged(ImportError):
    """The existing code no longer states a value where this module reads it. Fix the reader; do not guess the value."""


def _module_literal(rel: str, name: str):
    """The literal assigned to `name` at the top level of a repository file, without importing the file."""
    tree = ast.parse((ROOT / rel).read_text())
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        for tgt in node.targets:
            if isinstance(tgt, ast.Name) and tgt.id == name:
                return ast.literal_eval(node.value)
            if isinstance(tgt, ast.Tuple) and isinstance(node.value, ast.Tuple):
                for t, v in zip(tgt.elts, node.value.elts):
                    if isinstance(t, ast.Name) and t.id == name:
                        return ast.literal_eval(v)
    raise BarSourceChanged(f"{rel}: no top-level literal named {name}")


def risk_review_defaults() -> Dict[str, float]:
    """Every default `risk_review` applies when the caller's `meta` does not override it: {key: default}."""
    src = inspect.getsource(_E.risk_review)
    out = {}
    for node in ast.walk(ast.parse(src)):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "get"
                and isinstance(node.func.value, ast.Name) and node.func.value.id == "meta" and len(node.args) == 2
                and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
            try:
                val = ast.literal_eval(node.args[1])
            except ValueError:
                continue
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                out[node.args[0].value] = val
    return out


def _fb40_min_years() -> int:
    """Check E1 in tools/fb40_daytrade.py: x["E1_out_of_sample"] = ... and x["years"] >= N."""
    rel = "tools/fb40_daytrade.py"
    for node in ast.walk(ast.parse((ROOT / rel).read_text())):
        if not (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Subscript)):
            continue
        key = node.targets[0].slice
        if not (isinstance(key, ast.Constant) and key.value == "E1_out_of_sample"):
            continue
        for cmp_ in ast.walk(node.value):
            if (isinstance(cmp_, ast.Compare) and isinstance(cmp_.left, ast.Subscript)
                    and isinstance(cmp_.left.slice, ast.Constant) and cmp_.left.slice.value == "years"
                    and len(cmp_.ops) == 1 and isinstance(cmp_.ops[0], ast.GtE)):
                return ast.literal_eval(cmp_.comparators[0])
    raise BarSourceChanged(f"{rel}: check E1 no longer compares x['years'] with a literal")


def _need(d: dict, key: str, where: str):
    if key not in d:
        raise BarSourceChanged(f"{where}: no default for {key!r}")
    return d[key]


_RR = risk_review_defaults()
_SIG = inspect.signature(_E.block_bootstrap_p).parameters

DSR_MIN = _need(_RR, "dsr_min", "bot.learn.evaluate.risk_review")                    # S40 E2
WORST_YEAR_LIMIT = _need(_RR, "worst_year_limit", "bot.learn.evaluate.risk_review")  # S40 E5
MIN_TRACK_YEARS = _fb40_min_years()                                                  # S40 E1
MIN_SHARPE_GAIN = _E.DEFAULT_CRITERIA["min_validation_sharpe_gain"]                  # 39.0 criteria, FB46 promotion rule
MAX_BOOTSTRAP_P = _E.DEFAULT_CRITERIA["max_bootstrap_p"]                             # 39.0 criteria
MIN_TEST_DAYS = _E.DEFAULT_CRITERIA["min_test_days"]                                 # 39.0 criteria
WORST_FALL_LIMIT = {"long-term": _module_literal("tools/fb40_longterm.py", "DD_LIMIT"),   # S40 E4: 25% halt
                    "day-trader": -_killswitch.MAX_DRAWDOWN}                              # S40 E4: kill switch, at live size
DEV_END = _module_literal("tools/learn_challengers.py", "DEV_END")                   # development ends
VAL_END = _module_literal("tools/learn_challengers.py", "VAL_END")                   # validation ends; the rest is the holdout
EMBARGO = _module_literal("tools/learn_challengers.py", "EMBARGO")
BOOTSTRAP = {k: _SIG[k].default for k in ("n", "block", "seed")}
CI_LEVEL = 1 - MAX_BOOTSTRAP_P            # "the 95% bootstrap interval of the difference excludes zero" (FB46 SPEC)
COSTS = {"day-trader round trip, bp (tools.costs.ASSUMED_BP)": _costs.ASSUMED_BP,
         "long-term per unit of turnover, bp (bot.config.DEFAULTS['cost_bps'])": _config.DEFAULTS["cost_bps"],
         "order-level simulator (bot.reality.execution.DEFAULT_COSTS)": dict(_execution.DEFAULT_COSTS)}
BOTS = tuple(WORST_FALL_LIMIT)

# name -> (bar value, where the bar comes from). For every one of them a LARGER value is stricter.
_SOURCES = {
    "min_track_years": "S40 E1: an out-of-sample track of at least this many calendar years (tools/fb40_daytrade.py)",
    "dsr_family_min": "S40 E2: deflated Sharpe at the trial family's count (bot.learn.evaluate.risk_review default)",
    "dsr_global_min": "S40 E2 at the repository-wide trial count (tools.research_index)",
    "min_track_record_confidence": "the confidence of S40 E2, applied to the minimum track-record length",
    "sharpe_gain_vs_benchmark_min": "S40 decision rule / FB46 promotion rule (DEFAULT_CRITERIA min_validation_sharpe_gain)",
    "sharpe_diff_ci_level": "FB46 promotion rule: the interval of the Sharpe difference excludes zero (1 - max_bootstrap_p)",
    "worst_fall_limit": "S40 E4: the bot's existing limit (tools/fb40_longterm.py DD_LIMIT, bot.killswitch.MAX_DRAWDOWN)",
    "worst_year_limit": "S40 E5: no calendar year worse than this (bot.learn.evaluate.risk_review default)",
    "sharpe_at_double_costs_above": "S40 E5: positive after doubling costs (risk_review 'transaction costs (double)')",
    "risk_review_must_pass": "S40 E6: every check of bot.learn.evaluate.risk_review",
}


def default_criteria(bot: str) -> dict:
    """The pass criteria a protocol states. Copy them into the protocol; a protocol may be stricter, never looser."""
    if bot not in WORST_FALL_LIMIT:
        raise ValueError(f"bot must be one of {BOTS}, not {bot!r}")
    return {"min_track_years": MIN_TRACK_YEARS, "dsr_family_min": DSR_MIN, "dsr_global_min": DSR_MIN,
            "min_track_record_confidence": DSR_MIN, "sharpe_gain_vs_benchmark_min": MIN_SHARPE_GAIN,
            "sharpe_diff_ci_level": CI_LEVEL, "worst_fall_limit": WORST_FALL_LIMIT[bot],
            "worst_year_limit": WORST_YEAR_LIMIT, "sharpe_at_double_costs_above": 0.0, "risk_review_must_pass": True}


def criteria_sources() -> Dict[str, str]:
    return dict(_SOURCES)


def check_criteria(criteria: dict, bot: str) -> List[str]:
    """Problems with a protocol's criteria: one missing, one the engine cannot compute, or one looser than the bar."""
    base = default_criteria(bot)
    problems = []
    if not isinstance(criteria, dict):
        return ["criteria must be a dict (start from tools.evidence.bar.default_criteria)"]
    for k, v in base.items():
        if k not in criteria:
            problems.append(f"criterion {k} is missing (the bar: {v})")
            continue
        got = criteria[k]
        if isinstance(v, bool):
            if got is not True:
                problems.append(f"criterion {k} is looser than the bar ({got!r}; the bar: {v})")
        elif isinstance(got, bool) or not isinstance(got, (int, float)) or got != got:
            problems.append(f"criterion {k} must be a number (the bar: {v})")
        elif got < v:
            problems.append(f"criterion {k} is looser than the bar ({got}; the bar: {v})")
        elif k in ("dsr_family_min", "dsr_global_min", "min_track_record_confidence", "sharpe_diff_ci_level") and not got < 1:
            problems.append(f"criterion {k} must be below 1 ({got})")
    for k in criteria:
        if k not in base:
            problems.append(f"criterion {k} is unknown to the engine: it could not be checked, so it cannot be registered")
    return problems
