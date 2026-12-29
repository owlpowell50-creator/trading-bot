---
type: dashboard
categories:
  - "[[Bot docs]]"
updated: 2026-12-26
generated: tools/golive/dashboard.py
tags:
  - trading-bot
  - go-live
---

# 00 - Go-Live Check

<!-- old-page warning, written by tools/front_page.py -->
> [!warning] Out of date. Last written 26 Dec 2026, so the numbers below are old.
> Today's numbers are in [[00 - Start Here]].

> [!important] The owner decides on real money after a full quarter of paper results.
> No agent switches to real money, opens or connects a real-money account, or changes a risk limit. When every criterion passes and every threshold is approved, the evidence package is built and the check waits.

**The real-money quarter hasn't started, so it has no dates yet.** It starts with the first paper trade of a strategy that has passed its tests and that you've approved. Then it runs for 63 trading days, about three months.

If one started on 28 Dec 2026, the earliest you could decide on real money would be 31 Mar 2027.

## long-term: core@v1

**Clock not started.** core@v1 trades on paper since 2026-12-09, but it is not an approved strategy (core@v1 is on the approval list as 'grandfathered', not approved through the evidence pipeline): the clock does not run

What the checks below show is a preview of recent days. It counts toward nothing.

- ⏳ **GL-T-1 Full quarter: 63 trading days**: not yet measurable (clock not started · preview: not yet measurable)
    - Preview over 2026-12-09 to 2026-12-24, counted toward no quarter (would be: not yet measurable):
    - core@v1 is on the approval list as 'grandfathered', not approved through the evidence pipeline
- ⏳ **GL-T-2 Minimum trades: 50 day trades / 3 monthly rebalances**: not yet measurable (clock not started · preview: not yet measurable)
    - Preview over 2026-12-09 to 2026-12-24, counted toward no quarter (would be: not yet measurable):
    - 1 month-end rebalance decisions by core@v1 since 2026-12-09, 1 with orders (state/learn/journal.jsonl)
- ⏳ **GL-T-3 Paper not worse than the backtest: z >= -1.96**: not yet measurable (clock not started · preview: failing)
    - Preview over 2026-12-09 to 2026-12-24, counted toward no quarter (would be: failing):
    - no backtest expectation for core@v1 was frozen before its quarter began on 2026-12-09 (python -m tools.golive expect): this criterion cannot pass for this track; a new track needs one frozen first
- ⏳ **GL-T-4 Drawdown inside the limits and inside the backtest's worst**: not yet measurable (clock not started · preview: not yet measurable)
    - Preview over 2026-12-09 to 2026-12-24, counted toward no quarter (would be: not yet measurable):
    - worst fall from the paper peak since 2026-12-09: -0.4% (hard limit -25%, bot/risk_lock.py)
    - both bots together: -0.2% (limit -10%, bot/combined.py)
    - backtest worst: none frozen (needed to pass)
    - kill switches: never tripped in the quarter
- ⏳ **GL-T-5 No unexplained errors; at most 2 missed runs, each explained**: not yet measurable (clock not started · preview: failing)
    - Preview over 2026-12-09 to 2026-12-24, counted toward no quarter (would be: failing):
    - 12 trading days due since 2026-12-09; missed: 2026-12-09, 2026-12-10, 2026-12-11, 2026-12-14, 2026-12-15, 2026-12-16, 2026-12-17, 2026-12-18, 2026-12-21
    - runs reporting an error: none
    - unexplained: 2026-12-09, 2026-12-10, 2026-12-11, 2026-12-14, 2026-12-15, 2026-12-16, 2026-12-17, 2026-12-18, 2026-12-21 (explain with python -m tools.golive explain)
- ⏳ **GL-T-6 Kill switches drilled weekly, every drill passed**: not yet measurable (clock not started · preview: failing)
    - Preview over 2026-12-09 to 2026-12-24, counted toward no quarter (would be: failing):
    - 2 drills in the quarter, failed: none (state/golive/drills.jsonl)
    - latest drill 2026-12-25T02:45:13Z: passed, 1 days old (max 7)
    - weeks without a passed drill: 2026-W50
- ⏳ **GL-T-7 Paper costs and slippage at most 2x the model**: not yet measurable (clock not started · preview: not yet measurable)
    - Preview over 2026-12-09 to 2026-12-24, counted toward no quarter (would be: not yet measurable):
    - the long-term bot does not yet record the price it decided at, so its slippage cannot be measured: it needs a decision price on each order (bot/live.py) before this criterion can pass
    - model 10 bp a side (02 - Risk Limits.md cost_bps)
- ⏳ **GL-T-8 Every trade followed its strategy exactly**: not yet measurable (clock not started · preview: not yet measurable)
    - Preview over 2026-12-09 to 2026-12-24, counted toward no quarter (would be: not yet measurable):
    - 3 of 3 trades followed core@v1 exactly since 2026-12-09
    - overrides 0, skipped steps 0, rules broken 0, unverifiable 0

## day-trader: orb-pair@v1

**Clock not started.** orb-pair@v1 trades on paper since 2026-12-23, but it is not an approved strategy (orb-pair@v1 is on the approval list as 'owner-exception', not approved through the evidence pipeline): the clock does not run

What the checks below show is a preview of recent days. It counts toward nothing.

- ⏳ **GL-T-1 Full quarter: 63 trading days**: not yet measurable (clock not started · preview: not yet measurable)
    - Preview over 2026-12-23 to 2026-12-23, counted toward no quarter (would be: not yet measurable):
    - orb-pair@v1 is on the approval list as 'owner-exception', not approved through the evidence pipeline
- ⏳ **GL-T-2 Minimum trades: 50 day trades / 3 monthly rebalances**: not yet measurable (clock not started · preview: not yet measurable)
    - Preview over 2026-12-23 to 2026-12-23, counted toward no quarter (would be: not yet measurable):
    - 0 closed paper trades by orb-pair@v1 since 2026-12-23 (state/daytrade_live.json, matched to their journal decisions)
- ⏳ **GL-T-3 Paper not worse than the backtest: z >= -1.96**: not yet measurable (clock not started · preview: failing)
    - Preview over 2026-12-23 to 2026-12-23, counted toward no quarter (would be: failing):
    - no backtest expectation for orb-pair@v1 was frozen before its quarter began on 2026-12-23 (python -m tools.golive expect): this criterion cannot pass for this track; a new track needs one frozen first
- ⏳ **GL-T-4 Drawdown inside the limits and inside the backtest's worst**: not yet measurable (clock not started · preview: not yet measurable)
    - Preview over 2026-12-23 to 2026-12-23, counted toward no quarter (would be: not yet measurable):
    - worst fall from the paper peak since 2026-12-23: 0.0% (hard limit -8%, bot/risk_lock.py)
    - both bots together: 0.0% (limit -10%, bot/combined.py)
    - backtest worst: none frozen (needed to pass)
    - kill switches: never tripped in the quarter
- ⏳ **GL-T-5 No unexplained errors; at most 2 missed runs, each explained**: not yet measurable (clock not started · preview: failing)
    - Preview over 2026-12-23 to 2026-12-23, counted toward no quarter (would be: failing):
    - 2 trading days due since 2026-12-23; missed: 2026-12-24
    - runs reporting an error: none
    - unexplained: 2026-12-24 (explain with python -m tools.golive explain)
- ⏳ **GL-T-6 Kill switches drilled weekly, every drill passed**: not yet measurable (clock not started · preview: not yet measurable)
    - Preview over 2026-12-23 to 2026-12-23, counted toward no quarter (would be: not yet measurable):
    - 0 drills in the quarter, failed: none (state/golive/drills.jsonl)
    - latest drill 2026-12-25T02:45:13Z: passed, 1 days old (max 7)
    - weeks without a passed drill: none
- ⏳ **GL-T-7 Paper costs and slippage at most 2x the model**: not yet measurable (clock not started · preview: not yet measurable)
    - Preview over 2026-12-23 to 2026-12-23, counted toward no quarter (would be: not yet measurable):
    - model 2 bp a round trip; limit 4 bp
    - no fills measured in the quarter yet
    - needs 20+ measured trades
- ⏳ **GL-T-8 Every trade followed its strategy exactly**: not yet measurable (clock not started · preview: not yet measurable)
    - Preview over 2026-12-23 to 2026-12-23, counted toward no quarter (would be: not yet measurable):
    - 0 of 0 trades followed orb-pair@v1 exactly since 2026-12-23
    - overrides 0, skipped steps 0, rules broken 0, unverifiable 0

## day-trader: learning-lab@v1

**Clock not started.** learning-lab@v1 trades on paper since 2026-12-23, but it is not an approved strategy (learning-lab@v1 is on the approval list as 'owner-exception', not approved through the evidence pipeline): the clock does not run

What the checks below show is a preview of recent days. It counts toward nothing.

- ⏳ **GL-T-1 Full quarter: 63 trading days**: not yet measurable (clock not started · preview: not yet measurable)
    - Preview over 2026-12-23 to 2026-12-23, counted toward no quarter (would be: not yet measurable):
    - learning-lab@v1 is on the approval list as 'owner-exception', not approved through the evidence pipeline
- ⏳ **GL-T-2 Minimum trades: 50 day trades / 3 monthly rebalances**: not yet measurable (clock not started · preview: not yet measurable)
    - Preview over 2026-12-23 to 2026-12-23, counted toward no quarter (would be: not yet measurable):
    - 0 closed paper trades by learning-lab@v1 since 2026-12-23 (state/daytrade_live.json, matched to their journal decisions)
- ⏳ **GL-T-3 Paper not worse than the backtest: z >= -1.96**: not yet measurable (clock not started · preview: failing)
    - Preview over 2026-12-23 to 2026-12-23, counted toward no quarter (would be: failing):
    - no backtest expectation for learning-lab@v1 was frozen before its quarter began on 2026-12-23 (python -m tools.golive expect): this criterion cannot pass for this track; a new track needs one frozen first
- ⏳ **GL-T-4 Drawdown inside the limits and inside the backtest's worst**: not yet measurable (clock not started · preview: not yet measurable)
    - Preview over 2026-12-23 to 2026-12-23, counted toward no quarter (would be: not yet measurable):
    - worst fall from the paper peak since 2026-12-23: 0.0% (hard limit -8%, bot/risk_lock.py)
    - both bots together: 0.0% (limit -10%, bot/combined.py)
    - backtest worst: none frozen (needed to pass)
    - kill switches: never tripped in the quarter
- ⏳ **GL-T-5 No unexplained errors; at most 2 missed runs, each explained**: not yet measurable (clock not started · preview: failing)
    - Preview over 2026-12-23 to 2026-12-23, counted toward no quarter (would be: failing):
    - 2 trading days due since 2026-12-23; missed: 2026-12-24
    - runs reporting an error: none
    - unexplained: 2026-12-24 (explain with python -m tools.golive explain)
- ⏳ **GL-T-6 Kill switches drilled weekly, every drill passed**: not yet measurable (clock not started · preview: not yet measurable)
    - Preview over 2026-12-23 to 2026-12-23, counted toward no quarter (would be: not yet measurable):
    - 0 drills in the quarter, failed: none (state/golive/drills.jsonl)
    - latest drill 2026-12-25T02:45:13Z: passed, 1 days old (max 7)
    - weeks without a passed drill: none
- ⏳ **GL-T-7 Paper costs and slippage at most 2x the model**: not yet measurable (clock not started · preview: not yet measurable)
    - Preview over 2026-12-23 to 2026-12-23, counted toward no quarter (would be: not yet measurable):
    - model 2 bp a round trip; limit 4 bp
    - no fills measured in the quarter yet
    - needs 20+ measured trades
- ⏳ **GL-T-8 Every trade followed its strategy exactly**: not yet measurable (clock not started · preview: not yet measurable)
    - Preview over 2026-12-23 to 2026-12-23, counted toward no quarter (would be: not yet measurable):
    - 0 of 0 trades followed learning-lab@v1 exactly since 2026-12-23
    - overrides 0, skipped steps 0, rules broken 0, unverifiable 0

## Proposed thresholds

| Id | Threshold | Value | Owner's approval |
|---|---|---|---|
| GL-T-1 | Full quarter: 63 trading days | `{'trading_days': 63}` | pending (SA-0001) |
| GL-T-2 | Minimum trades: 50 day trades / 3 monthly rebalances | `{'day-trader': 50, 'long-term': 3, 'long-term_with_orders': 2}` | pending (SA-0002) |
| GL-T-3 | Paper not worse than the backtest: z >= -1.96 | `{'z_min': -1.96}` | pending (SA-0003) |
| GL-T-4 | Drawdown inside the limits and inside the backtest's worst | `{'backtest_worst_multiple': 1.0, 'never_halted': True}` | pending (SA-0004) |
| GL-T-5 | No unexplained errors; at most 2 missed runs, each explained | `{'max_missed_days': 2, 'max_unexplained': 0}` | pending (SA-0005) |
| GL-T-6 | Kill switches drilled weekly, every drill passed | `{'max_age_days': 7, 'min_drills_per_week': 1}` | pending (SA-0006) |
| GL-T-7 | Paper costs and slippage at most 2x the model | `{'max_multiple': 2.0, 'min_measured': {'day-trader': 20, 'long-term': 6}}` | pending (SA-0007) |
| GL-T-8 | Every trade followed its strategy exactly | `{'min_share': 1.0, 'max_overrides': 0, 'max_skipped': 0, 'max_unverifiable': 0}` | pending (SA-0008) |

Why each value: `tools/golive/core.py` (THRESHOLDS). Friday reports: `Go-Live/Weekly/`. Full view: `Go-Live/Go-Live Check.html`.

Related: [[19 - Scoreboard]] · [[02 - Risk Limits]] · [[PLAYBOOK]]
