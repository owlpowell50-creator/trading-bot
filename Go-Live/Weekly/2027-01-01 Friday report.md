---
type: weekly-report
categories:
  - "[[Trades]]"
date: 2027-01-01
generated: tools/golive/weekly.py
tags:
  - trading-bot
  - go-live
---

# Friday report 2027-01-01

Paper accounts only, week 2026-12-28 to 2027-01-01. Every number is from the bots' own records (state/), the benchmarks from state/benchmarks.json. Rule-following checks each trade against its strategy's journaled decision.

## long-term (paper: core@v1)

- **Week:** $-866 (-0.94%); S&P 500 -2.32%, Nasdaq -2.79%, Dow -2.13%; trades 0 (last record 2026-12-31)
- **Quarter:** not started. core@v1 trades on paper since 2026-12-09, but it is not an approved strategy (core@v1 is on the approval list as 'grandfathered', not approved through the evidence pipeline): the clock does not run
- **Drawdown** from the account's peak: -8.95%
- **Rule-following:** 0 of 0 trades followed their strategy exactly; overrides 0, skipped steps 0, rules broken 0, unverifiable 0

## day-trader (paper: orb-pair@v1, learning-lab@v1)

- **Week:** $-21 (-0.02%); S&P 500 -2.32%, Nasdaq -2.79%, Dow -2.13%; trades 2 (last record 2026-12-31)
- **Quarter:** not started. orb-pair@v1 trades on paper since 2026-12-23, but it is not an approved strategy (orb-pair@v1 is on the approval list as 'owner-exception', not approved through the evidence pipeline): the clock does not run learning-lab@v1 trades on paper since 2026-12-23, but it is not an approved strategy (learning-lab@v1 is on the approval list as 'owner-exception', not approved through the evidence pipeline): the clock does not run
- **Drawdown** from the account's peak: -2.39%
- **Rule-following:** 2 of 2 trades followed their strategy exactly; overrides 0, skipped steps 0, rules broken 0, unverifiable 0

## The real-money decision

No quarter is running. If an approved strategy made its first paper trade on 2027-01-04, its quarter would end 2027-04-05 and the earliest decision would be 2027-04-06.

The owner decides. No agent switches to real money or connects a real-money account.

Related: [[00 - Go-Live Check]] · [[19 - Scoreboard]] · [[PLAYBOOK]]
