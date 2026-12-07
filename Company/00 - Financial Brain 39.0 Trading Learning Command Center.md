---
type: dashboard
categories:
  - "[[Research]]"
  - "[[Bot docs]]"
updated: 2026-12-07
tags:
  - financial-brain-39
  - learning
---

# 00 - Financial Brain 39.0 Trading Learning Command Center

Paper money only. Every figure below comes from the bots' own records through the learning journal (`state/learn/journal.jsonl`, 539 records, hash chain intact). Nothing here is a forecast of profit, and no lesson changes a rule without the owner's approval.

> [!warning] Too early for performance verdicts
> 21 trades: far too few to tell skill from luck (a +0.03R edge needs thousands of trades). Process numbers (mistakes, rule compliance, lessons) are meaningful sooner and are kept separate.

## The two bots

| Bot | Since | Result | Worst fall | Notes |
|---|---|---|---|---|
| Long-term (cash paper policy; CORE as shadow) | 2026-11-12 | **-2.30% counting the fund payouts the paper account never credited**; broker equity -8.05% on 2026-12-04 | -7.0% counting payouts; -8.3% broker (to 2026-12-04) | S&P 500 -3.89% to 2026-12-04 (price index) |
| Day trader | 2026-11-17 | 21 closed trades, -$1,701, average -0.03R (95% range -0.65 to +0.60) | -3.2% | 52% winners |

## Strategies: champions, trials and challengers

| Version | Role | Hypothesis | Live from | Validation |
|---|---|---|---|---|
| [[Strategy cash v1\|cash@v1]] | active paper policy | — | 2026-12-07 |  |
| [[Strategy core v1\|core@v1]] | experimental shadow trial | H-008 | 2026-11-12 | cagr_1987_2026 0.096 |
| [[Strategy no-trade v1\|no-trade@v1]] | active paper policy | — | 2026-12-07 |  |
| [[Strategy orb-pair v1\|orb-pair@v1]] | experimental shadow trial | H-006 | 2026-11-30 | deflated_avg_r 0.027 |
| [[Strategy orb-pair v2a\|orb-pair@v2a]] | rejected | H-006 | — | validation Sharpe 1.18 vs 1.33 (live rule): REJECT |
| [[Strategy orb-pair v2b\|orb-pair@v2b]] | rejected | H-006 | — | validation Sharpe 0.85 vs 1.33 (live rule): REJECT |
| [[Strategy orb-pair v2c\|orb-pair@v2c]] | rejected | H-006 | — | validation Sharpe 1.42 vs 1.33 (live rule): REJECT |
| [[Strategy orb v0\|orb@v0]] | retired | H-001 | 2026-11-16 | avg_r -0.021 |
| [[Strategy search-gap-aapl c4\|search-gap-aapl@c4]] | rejected | — | — | validation Sharpe 0.30 vs 1.33 (live rule): REJECT |
| [[Strategy skill-pack v1\|skill-pack@v1]] | experimental shadow trial | H-007 | 2026-11-18 | mechanical_core_avg_r -0.054 |

Challengers evaluated: 4 (4 rejected, 0 recommended to the owner). See [[Champion vs Challenger]].

## Recent completed trades (post-trade reviews)

| Date | Trade | Version | R | Decision | Execution | Classification |
|---|---|---|---|---|---|---|
| 2026-12-04 | COST | skill-pack@v1 | -1.18 | sound | flawed | execution: slippage |
| 2026-12-04 | SPY | orb-pair@v1 | +0.35 | sound | clean | non-error: ordinary randomness |
| 2026-12-04 | QQQ | orb-pair@v1 | +0.17 | sound | clean | non-error: ordinary randomness |
| 2026-12-03 | V | skill-pack@v1 | +1.98 | sound | clean | non-error: ordinary randomness |
| 2026-12-03 | QQQ | orb-pair@v1 | +0.72 | sound | clean | non-error: ordinary randomness |
| 2026-11-30 | SPY | orb-pair@v1 | -1.01 | sound | clean | non-error: valid thesis, unfavourable outcome |
| 2026-11-30 | QQQ | orb-pair@v1 | -1.05 | sound | clean | non-error: valid thesis, unfavourable outcome |
| 2026-11-25 | SPY | orb@v0 | +1.50 | sound | clean | non-error: ordinary randomness |
| 2026-11-25 | QQQ | orb@v0 | +1.48 | sound | clean | non-error: ordinary randomness |
| 2026-11-24 | SPY | orb@v0 | -3.60 | sound | flawed | execution: position carried overnight, risk: risk-limit violation |

## Open positions

- Long-term: PDBC 1,280.76, SGOV 386.38, VNQ 366.01 (from the last snapshot; theses are judged at the next month-end, not daily)
- Day trader: flat every night by rule (open trades during the session are closed at 15:55)

## Mistakes identified (from real records)

- 5 of 21 trades had a recorded mistake; rule compliance 76%
- By category: execution 5, risk 2
- Positions carried overnight: 4 of 14 trades before the 27 Nov close fixes, 0 of 7 since
- Repeated mistakes: 57% of mistakes repeated an earlier kind

## Lessons

| Lesson | Status | Category | Scope | Bots |
|---|---|---|---|---|
| [[L-001]] An open day trade must be closed, and checked, before 16:00: four were carried overnight | HYPOTHESIS PROPOSED | execution | general | day-trader |
| [[L-002]] A queued scheduled run must read the newest state | PAPER VALIDATED | process | general | day-trader |
| [[L-003]] Alpaca's paper account omits fund payouts: compare like with like | PAPER VALIDATED | research | asset | long-term |
| [[L-004]] A leftover cash weight must add to the cash fund, not replace it | HYPOTHESIS PROPOSED | research | general | long-term |
| [[L-005]] The skill pack's mechanical core loses money on history; its filters are unproven | BACKTESTED | strategy | strategy | day-trader |
| [[L-006]] Intraday RSI, stochastic and MACD signals lose after costs | OUT-OF-SAMPLE TESTED | strategy | horizon | day-trader |
| [[L-007]] Only the ORB pair beat cash out of sample in day trading, and nothing did after tax | OUT-OF-SAMPLE TESTED | strategy | strategy | day-trader |
| [[L-008]] Day-trading decisions must store their evidence at decision time | HYPOTHESIS PROPOSED | process | general | day-trader |
| [[L-009]] The live ORB pair rule has no untouched history left: only new sessions can validate it | UNDER INVESTIGATION | strategy | strategy | day-trader |
| [[L-010]] The best of a large search mostly fades out of sample | OUT-OF-SAMPLE TESTED | strategy | general | day-trader, long-term |
| [[L-011]] A regime filter trained on past days made the ORB pair worse out of sample | OUT-OF-SAMPLE TESTED | strategy | strategy | day-trader |
| [[L-012]] No day-trading or long-term candidate cleared the 95% luck-adjusted bar | OUT-OF-SAMPLE TESTED | strategy | general | day-trader, long-term |

Improvements proposed: 3 · validated on paper: 2 · tested out of sample: 5 · rejected: 0 · approved by the owner: 0

## Risk violations

- 2026-11-23 QQQ: risk-limit violation - lost -1.38R, beyond the planned 1R: the stop did not hold (the position was carried overnight)
- 2026-11-24 SPY: risk-limit violation - lost -3.60R, beyond the planned 1R: the stop did not hold (the position was carried overnight)
- Kill switch: not tripped

## Market regimes (method R1, point-in-time)

| Regime at entry | Trades | Average R | 95% range |
|---|---|---|---|
| high vol / down / range / rates flat / calm | 8 | -0.73 | too few |
| high vol / down / strong trend / rates flat / stress | 2 | -1.21 | too few |
| high vol / up / range / rates flat / calm | 9 | +0.71 | too few |
| high vol / up / range / rates rising / calm | 2 | +0.63 | too few |

Groups below 20 trades show no verdict. The regime classification is described in `bot/learn/regime.py`.

## Performance by strategy version

| Version | Trades | Average R | Winners | Enough to judge |
|---|---|---|---|---|
| orb-pair@v1 | 5 | -0.164 | 60% | no (needs 20) |
| orb@v0 | 14 | -0.040 | 50% | no (needs 20) |
| skill-pack@v1 | 2 | +0.400 | 50% | no (needs 20) |

## Other cuts (counts only until a group reaches 20 trades)

| Cut | Group | Trades | Average R | Winners |
|---|---|---|---|---|
| symbol | COST | 1 | -1.18 | 0% |
| symbol | QQQ | 10 | -0.10 | 50% |
| symbol | SPY | 9 | -0.04 | 56% |
| symbol | V | 1 | +1.98 | 100% |
| side | LONG | 11 | -0.42 | 36% |
| side | SHORT | 10 | +0.41 | 70% |
| entry hour (UTC) | 14:00 | 7 | -0.14 | 57% |
| entry hour (UTC) | 15:00 | 13 | +0.10 | 54% |
| entry hour (UTC) | 16:00 | 1 | -0.96 | 0% |

## Forecasts and skipped candidates

- Time machine forecasts: 107 registered, 97 scored - not distinguishable from the base rates (Brier 0.539 vs 0.553, bootstrap p 0.35)
- Skipped skill-pack candidates replayed: 106 (106 with an outcome) - too few outcomes to judge the filter
- Long-term forecasts: none were registered before 4 Dec 2026, so forecast evaluation is unavailable for that bot.

Details: [[Forecasts and Missed Opportunities]]

## Unresolved research problems (ranked)

| # | Problem | Status | Next step |
|---|---|---|---|
| 1 | L-001: An open day trade must be closed, and checked, before 16:00: four were carried overnight | HYPOTHESIS PROPOSED | pass when 10 sessions in a row with a position open at 15:55 are closed by the first close job |
| 2 | L-009: The live ORB pair rule has no untouched history left: only new sessions can validate it | UNDER INVESTIGATION | PC-orb-pair@v1@from-2026-12-07: first review at 100 trades |
| 3 | L-010: The best of a large search mostly fades out of sample | OUT-OF-SAMPLE TESTED | out of sample 2021-2022 (holdout sealed) |
| 4 | L-012: No day-trading or long-term candidate cleared the 95% luck-adjusted bar | OUT-OF-SAMPLE TESTED | out of sample, both bots |
| 5 | Most entries cannot be checked against their rule (no stored signal evidence) | fix proposed | L-008: log every ORB decision with its evidence |
| 6 | L-004: A leftover cash weight must add to the cash fund, not replace it | HYPOTHESIS PROPOSED | tests.test_bot.BrainWeights passes; first live check at the next daily run after the push |
| 7 | L-005: The skill pack's mechanical core loses money on history; its filters are unproven | BACKTESTED | needs 100 scored time-machine forecasts before any verdict |
| 8 | L-008: Day-trading decisions must store their evidence at decision time | HYPOTHESIS PROPOSED | the first session after the change logs every SPY/QQQ decision |

**Waiting for the owner's decision** (validated as far as the bots can; approval is yours): [[L-002]] paper validated; [[L-003]] paper validated; [[L-006]] out-of-sample tested; [[L-007]] out-of-sample tested; [[L-010]] out-of-sample tested; [[L-011]] out-of-sample tested; [[L-012]] out-of-sample tested

## Learning scorecard

| Process | Value |
|---|---|
| trades reviewed | 21 |
| trades with a mistake | 5 |
| recurring mistake share | 0.57 |
| rule compliance | 0.76 |
| carried overnight before 27 nov | 4 of 14 |
| carried overnight since 27 nov | 0 of 7 |
| lessons total | 12 |
| challengers evaluated | 4 |
| challengers rejected | 4 |
| challengers recommended | 0 |
| forecasts registered | 107 |
| forecasts scored | 97 |
| skipped candidates replayed | 106 |

Process measures (mistakes, compliance, lessons) can improve without any change in returns; they are reported separately and neither is used to claim the other.

Related: [[00 - Financial Brain 39.0 Self-Improving Trading Intelligence]] · [[Lesson Registry]] · [[Post-Trade Reviews]] · [[Research Queue]] · [[Demonstrations]] · [[19 - Scoreboard]] · [[21 - Best Strategies]]
