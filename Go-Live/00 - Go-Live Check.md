---
type: dashboard
categories:
  - "[[Bot docs]]"
updated: 2026-12-19
generated: tools/golive/dashboard.py
tags:
  - trading-bot
  - go-live
---

# 00 - Go-Live Check

> [!important] The owner decides on real money after a full quarter of paper results.
> No agent switches to real money, opens or connects a real-money account, or changes a risk limit. When every criterion passes and every threshold is approved, the evidence package is built and the check waits.

Earliest possible decision: if an approved strategy made its first paper trade on 2026-12-21, its quarter would end 2027-03-23; the decision could come from **2027-03-24**.

## long-term: core@v1

**Clock not started.** core@v1 trades on paper since 2026-12-09, but it is not an approved strategy (core@v1 is on the approval list as 'grandfathered', not approved through the evidence pipeline): the clock does not run

- ⏳ **GL-T-1 Full quarter: 63 trading days**: not yet measurable (clock not started · preview: not yet measurable)
    - core@v1 trades on paper since 2026-12-09, but it is not an approved strategy (core@v1 is on the approval list as 'grandfathered', not approved through the evidence pipeline): the clock does not run
    - Preview over 2026-12-09 to 2026-12-09, counted toward no quarter (would be: not yet measurable):
    - quarter ends 2027-03-11, owner's review from -
    - core@v1 is on the approval list as 'grandfathered', not approved through the evidence pipeline
- ⏳ **GL-T-2 Minimum trades: 50 day trades / 3 monthly rebalances**: not yet measurable (clock not started · preview: not yet measurable)
    - core@v1 trades on paper since 2026-12-09, but it is not an approved strategy (core@v1 is on the approval list as 'grandfathered', not approved through the evidence pipeline): the clock does not run
    - Preview over 2026-12-09 to 2026-12-09, counted toward no quarter (would be: not yet measurable):
    - 0 month-end rebalance decisions by core@v1 since 2026-12-09, 0 with orders (state/learn/journal.jsonl)
- ⏳ **GL-T-3 Paper not worse than the backtest: z >= -1.96**: not yet measurable (clock not started · preview: failing)
    - core@v1 trades on paper since 2026-12-09, but it is not an approved strategy (core@v1 is on the approval list as 'grandfathered', not approved through the evidence pipeline): the clock does not run
    - Preview over 2026-12-09 to 2026-12-09, counted toward no quarter (would be: failing):
    - no backtest expectation for core@v1 was frozen before its quarter began on 2026-12-09 (python -m tools.golive expect): this criterion cannot pass for this track; a new track needs one frozen first
- ⏳ **GL-T-4 Drawdown inside the limits and inside the backtest's worst**: not yet measurable (clock not started · preview: not yet measurable)
    - core@v1 trades on paper since 2026-12-09, but it is not an approved strategy (core@v1 is on the approval list as 'grandfathered', not approved through the evidence pipeline): the clock does not run
    - Preview over 2026-12-09 to 2026-12-09, counted toward no quarter (would be: not yet measurable):
    - worst fall from the paper peak since 2026-12-09: 0.0% (hard limit -25%, bot/risk_lock.py)
    - both bots together: 0.0% (limit -10%, bot/combined.py)
    - backtest worst: none frozen (needed to pass)
    - kill switches: never tripped in the quarter
- ⏳ **GL-T-5 No unexplained errors; at most 2 missed runs, each explained**: not yet measurable (clock not started · preview: failing)
    - core@v1 trades on paper since 2026-12-09, but it is not an approved strategy (core@v1 is on the approval list as 'grandfathered', not approved through the evidence pipeline): the clock does not run
    - Preview over 2026-12-09 to 2026-12-09, counted toward no quarter (would be: failing):
    - 8 trading days due since 2026-12-09; missed: 2026-12-09, 2026-12-10, 2026-12-11, 2026-12-14, 2026-12-15, 2026-12-16, 2026-12-17, 2026-12-18
    - runs reporting an error: none
    - unexplained: 2026-12-09, 2026-12-10, 2026-12-11, 2026-12-14, 2026-12-15, 2026-12-16, 2026-12-17, 2026-12-18 (explain with python -m tools.golive explain)
- ⏳ **GL-T-6 Kill switches drilled weekly, every drill passed**: not yet measurable (clock not started · preview: failing)
    - core@v1 trades on paper since 2026-12-09, but it is not an approved strategy (core@v1 is on the approval list as 'grandfathered', not approved through the evidence pipeline): the clock does not run
    - Preview over 2026-12-09 to 2026-12-09, counted toward no quarter (would be: failing):
    - 0 drills in the quarter, failed: none (state/golive/drills.jsonl)
    - latest drill 2026-12-18T01:44:06Z: passed, 1 days old (max 7)
    - weeks without a passed drill: 2026-W50
- ⏳ **GL-T-7 Paper costs and slippage at most 2x the model**: not yet measurable (clock not started · preview: not yet measurable)
    - core@v1 trades on paper since 2026-12-09, but it is not an approved strategy (core@v1 is on the approval list as 'grandfathered', not approved through the evidence pipeline): the clock does not run
    - Preview over 2026-12-09 to 2026-12-09, counted toward no quarter (would be: not yet measurable):
    - the long-term bot does not yet record the price it decided at, so its slippage cannot be measured: it needs a decision price on each order (bot/live.py) before this criterion can pass
    - model 10 bp a side (02 - Risk Limits.md cost_bps)
- ⏳ **GL-T-8 Every trade followed its strategy exactly**: not yet measurable (clock not started · preview: not yet measurable)
    - core@v1 trades on paper since 2026-12-09, but it is not an approved strategy (core@v1 is on the approval list as 'grandfathered', not approved through the evidence pipeline): the clock does not run
    - Preview over 2026-12-09 to 2026-12-09, counted toward no quarter (would be: not yet measurable):
    - 0 of 0 trades followed core@v1 exactly since 2026-12-09
    - overrides 0, skipped steps 0, rules broken 0, unverifiable 0

## day-trader: no strategy on paper

**Clock not started.** the day-trader account sits in no-trade (no strategy trading on paper): the clock does not run

- ⏳ **GL-T-1 Full quarter: 63 trading days**: not yet measurable (clock not started · preview: not yet measurable)
    - the day-trader account sits in no-trade (no strategy trading on paper): the clock does not run
    - Preview over 2026-12-01 to 2026-12-14, counted toward no quarter (would be: not yet measurable):
    - quarter ends 2027-03-03, owner's review from -
- ⏳ **GL-T-2 Minimum trades: 50 day trades / 3 monthly rebalances**: not yet measurable (clock not started · preview: not yet measurable)
    - the day-trader account sits in no-trade (no strategy trading on paper): the clock does not run
    - Preview over 2026-12-01 to 2026-12-14, counted toward no quarter (would be: not yet measurable):
    - 5 closed paper trades by any strategy since 2026-12-01 (state/daytrade_live.json, matched to their journal decisions)
- ⏳ **GL-T-3 Paper not worse than the backtest: z >= -1.96**: not yet measurable (clock not started · preview: failing)
    - the day-trader account sits in no-trade (no strategy trading on paper): the clock does not run
    - Preview over 2026-12-01 to 2026-12-14, counted toward no quarter (would be: failing):
    - no backtest expectation for any strategy was frozen before its quarter began on 2026-12-01 (python -m tools.golive expect): this criterion cannot pass for this track; a new track needs one frozen first
- ⏳ **GL-T-4 Drawdown inside the limits and inside the backtest's worst**: not yet measurable (clock not started · preview: not yet measurable)
    - the day-trader account sits in no-trade (no strategy trading on paper): the clock does not run
    - Preview over 2026-12-01 to 2026-12-14, counted toward no quarter (would be: not yet measurable):
    - worst fall from the paper peak since 2026-12-01: -0.3% (hard limit -8%, bot/risk_lock.py)
    - both bots together: -2.4% (limit -10%, bot/combined.py)
    - backtest worst: none frozen (needed to pass)
    - kill switches: never tripped in the quarter
- ⏳ **GL-T-5 No unexplained errors; at most 2 missed runs, each explained**: not yet measurable (clock not started · preview: failing)
    - the day-trader account sits in no-trade (no strategy trading on paper): the clock does not run
    - Preview over 2026-12-01 to 2026-12-14, counted toward no quarter (would be: failing):
    - 14 trading days due since 2026-12-01; missed: 2026-12-01, 2026-12-15, 2026-12-16, 2026-12-17, 2026-12-18
    - runs reporting an error: none
    - unexplained: 2026-12-01, 2026-12-15, 2026-12-16, 2026-12-17, 2026-12-18 (explain with python -m tools.golive explain)
- ⏳ **GL-T-6 Kill switches drilled weekly, every drill passed**: not yet measurable (clock not started · preview: failing)
    - the day-trader account sits in no-trade (no strategy trading on paper): the clock does not run
    - Preview over 2026-12-01 to 2026-12-14, counted toward no quarter (would be: failing):
    - 1 drills in the quarter, failed: none (state/golive/drills.jsonl)
    - latest drill 2026-12-18T01:44:06Z: passed, 1 days old (max 7)
    - weeks without a passed drill: 2026-W49, 2026-W50
- ⏳ **GL-T-7 Paper costs and slippage at most 2x the model**: not yet measurable (clock not started · preview: not yet measurable)
    - the day-trader account sits in no-trade (no strategy trading on paper): the clock does not run
    - Preview over 2026-12-01 to 2026-12-14, counted toward no quarter (would be: not yet measurable):
    - model 2 bp a round trip; limit 4 bp
    - measured 3.63 bp over 5 trades since 2026-12-01 (state/costs.json, tools/costs.py)
    - needs 20+ measured trades
- ⏳ **GL-T-8 Every trade followed its strategy exactly**: not yet measurable (clock not started · preview: not yet measurable)
    - the day-trader account sits in no-trade (no strategy trading on paper): the clock does not run
    - Preview over 2026-12-01 to 2026-12-14, counted toward no quarter (would be: not yet measurable):
    - 5 of 5 trades followed any strategy exactly since 2026-12-01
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
