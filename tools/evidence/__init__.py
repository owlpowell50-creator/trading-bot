"""tools.evidence - one validation engine for every new strategy test (research only; it never trades).

A test is registered before it runs, evaluated one way, and judged against the bar the project already has.

    from tools import evidence as EV
    spec = {"hypothesis": "...", "bot": "long-term", "benchmark": "...", "metric": "...",
            "criteria": EV.default_criteria("long-term"), "data": ["data/history.csv"], "cost_assumption": "...",
            "trial_family": {"name": "...", "trials": 4}, "known_biases": ["universe chosen with hindsight"],
            "risk_review_facts": {"symbols": [...], "selection": "predefined"}}
    protocol = EV.register(spec)                       # appended to state/evidence/registry.jsonl; commit it, then test
    result = EV.run(protocol["protocol_id"], strategy_returns, benchmark_returns, costs=daily_costs)
    result["verdict"]                                  # "pass" | "rejected" | "insufficient evidence"
    EV.verify()                                        # recompute the chain; names the first broken record

Public functions
    default_criteria(bot)            the pass criteria of the existing bar for "day-trader" or "long-term"
    register(spec, registry_path)    pre-register a protocol; refuses incomplete, looser-than-the-bar or duplicate ones
    run(protocol_id, strat, bench)   evaluate a registered protocol and record its result (data hashes checked first)
    evaluate(strat, bench, ...)      every statistic and the verdict, without the registry (dry runs, synthetic data)
    record_result(id, result, path)  append a result; refuses unregistered protocols, changed data, a second result
    verify(registry_path)            {"ok", "records", "first_broken"}
    truncation_check(fn, data, dts)  look-ahead test: signals on data cut at each date must equal the full-data signals
    global_trial_count(path)         trials in tools.research_index plus those registered here (None if incomplete)
    family_trials(path, family)      trials registered so far in one trial family

Which implementation is canonical for each statistic, and why

  Sharpe ratio, worst fall, total return, CAGR, skew and kurtosis
      bot.learn.evaluate (sharpe, max_drawdown, total_return, cagr, moments). Daily returns, standard library, and the
      functions the FB40 day-trading competition and the independent risk review already use. evolution/metrics.py and
      tools/fb46/lab.py compute the same things on monthly equity (numpy, or private helpers inside one function).
  Deflated Sharpe ratio
      bot.learn.evaluate.deflated_sharpe (with expected_max_sharpe). It takes daily returns and a trial count, uses the
      sample's skew and kurtosis, and is the one the risk review's 0.95 check calls. Not chosen:
      evolution.metrics.deflated_sharpe (monthly, assumes normal returns, needs numpy, which this Mac's Python lacks);
      tools.fb46.lab._deflated (private, monthly, needs the variance of the trial Sharpe ratios).
  Probabilistic Sharpe ratio, Sharpe standard error
      Nothing by that name exists. Written in stats.py with the variance formula deflated_sharpe has inside it; a test
      checks probabilistic_sharpe(r) equals deflated_sharpe(r, 1) and that the standard error reproduces it.
  Minimum track-record length
      Nothing exists. Written in stats.py (Bailey and Lopez de Prado 2012, with the expected maximum of N trials added);
      a test checks the sample is at least that long exactly when deflated_sharpe reaches the bar.
  Block bootstrap
      bot.learn.evaluate.block_bootstrap_p for the p value of the mean daily difference (moving blocks of 20 days, 2,000
      draws, seed 7). The interval for the Sharpe DIFFERENCE is written in stats.py with the same draws, block and seed:
      the only existing one is inline in tools.fb46.lab.validate_example (monthly, cannot be called).
      bot.backtest.block_bootstrap_beat needs the backtest's Result objects; tools.fb70.crossmarket.bootstrap resamples a
      regression slope.
  Holm correction
      bot.technical.history.holm (a list of tests with p values, any alpha, standard library). tools.fb70.crossmarket.holm
      and tools.fb71.fb72review.holm give the same adjusted p values but are tied to their own row formats.
  Purged and embargoed out-of-sample split
      bot.learn.evaluate.splits with the dates of tools/learn_challengers.py (development to 2020-12-31, validation to
      2022-12-31, the rest is the holdout, embargo 5): the split FB40's risk reviews used.
  Walk-forward evaluation
      bot.learn.evaluate.walk_forward_folds (yearly, expanding) and walk_forward_select. The walk_forward functions in
      tools/fb40_daytrade.py and tools/fb40_statarb.py work on the 5-minute kernel arrays only.
  Cost model
      The FB40 convention: the track is net of the stated cost, a daily cost series says what was charged, and k times
      the cost is net - (k - 1) * cost (tools/fb40_daytrade.py "dbl", bot.learn.evaluate.risk_review "transaction costs
      (double)"). Stated costs to cite: bar.COSTS (tools.costs.ASSUMED_BP, bot.config.DEFAULTS["cost_bps"],
      bot.reality.execution.DEFAULT_COSTS). bot.backtest and bot.reality.execution price orders; they are for building a
      track, not for judging one.
  Pre-registration and the hash chain
      tools.fb46.common (chain_append, chain_read, chain_verify): a generic chained JSONL file with a verifier, frozen.
      tools.titan.lab.register and tools.fb64.protocol.register are bound to their own protocols; bot.learn.core.Log to
      the learning journal's record types.
  Probability of backtest overfitting (CSCV)
      Nothing exists. Written in stats.py. No threshold for it exists either, so it is reported, not judged.
  Market regimes
      The 200-day rule of bot.learn.regime.classify, rewritten on the benchmark's returns (same label on the same input,
      tested); VIX and 10-year yield rules described in regimes.py.
  The acceptance bar
      bar.py: imported where a constant has a name, read from the applying code's syntax tree where it does not.

Standard library only. Python 3.9.
"""
from __future__ import annotations

from .bar import check_criteria, default_criteria
from .engine import evaluate, global_trial_count, run
from .lookahead import truncation_check
from .registry import (REGISTRY, VERDICTS, BrokenRegistry, DataChanged, DuplicateProtocol, InvalidProtocol,
                       ResultAlreadyRecorded, UnregisteredProtocol, family_trials, get_protocol, protocols, record_result,
                       register, registered_trials, results, verify)

__all__ = ["REGISTRY", "VERDICTS", "BrokenRegistry", "DataChanged", "DuplicateProtocol", "InvalidProtocol",
           "ResultAlreadyRecorded", "UnregisteredProtocol", "check_criteria", "default_criteria", "evaluate", "family_trials",
           "get_protocol", "global_trial_count", "protocols", "record_result", "register", "registered_trials", "results",
           "run", "truncation_check", "verify"]
