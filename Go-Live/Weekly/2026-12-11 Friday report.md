---
type: weekly-report
categories:
  - "[[Trades]]"
date: 2026-12-11
generated: tools/golive/weekly.py
tags:
  - trading-bot
  - go-live
---

# Friday report 2026-12-11

Paper accounts only, week 2026-12-07 to 2026-12-11. Every number is from the bots' own records (state/), the benchmarks from state/benchmarks.json. Rule-following checks each trade against its strategy's journaled decision.

## long-term (paper: core@v1)

- **Week:** $-154 (-0.17%); S&P 500 -3.03%, Nasdaq -2.38%, Dow -3.34%; trades 3 (last record 2026-12-08)
- **Quarter:** not started. core@v1 trades on paper since 2026-12-09, but it is not an approved strategy (the owner's approval list is not on main yet, so no strategy counts as approved): the clock does not run
- **Drawdown** from the account's peak: -8.19%
- **Rule-following:** 3 of 3 trades followed their strategy exactly; overrides 0, skipped steps 0, rules broken 0, unverifiable 0

## day-trader (no-trade)

- **Week:** $-4 (-0.00%); S&P 500 -3.03%, Nasdaq -2.38%, Dow -3.34%; trades 0 (last record 2026-12-11)
- **Quarter:** not started. the day-trader account sits in no-trade (no strategy trading on paper): the clock does not run
- **Drawdown** from the account's peak: -2.37%
- **Rule-following:** 0 of 0 trades followed their strategy exactly; overrides 0, skipped steps 0, rules broken 0, unverifiable 0

## The real-money decision

No quarter is running. If an approved strategy made its first paper trade on 2026-12-14, its quarter would end 2027-03-16 and the earliest decision would be 2027-03-17.

The owner decides. No agent switches to real money or connects a real-money account.

Related: [[00 - Go-Live Check]] · [[19 - Scoreboard]] · [[PLAYBOOK]]
