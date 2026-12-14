---
categories:
  - "[[Research]]"
type: trade-lessons
week: "2026-W48"
from: 2026-11-23
to: 2026-11-29
generated: tools/tradelearn/note.py (never edit by hand)
updated: 2026-12-14T00:13:32Z
tags:
  - trade-lessons
  - paper-trading
---

# Trade lessons, 2026-W48 (2026-11-23 to 2026-11-29)

> [!info] Research only
> What the bots' own trades taught this week. Every number comes from the trade records in `state/tradelearn/trades.jsonl` (built from the learning journal). Findings become **proposals** only; each goes through the experiment memory, the evidence pipeline on forward trades, the overfitting audit and the version gate like any new strategy, then Claude 3's and the Auditor's review and the owner. Nothing here changes what a bot does.

> [!warning] Owner's rule for this data
> Trades from Dec 2025 on: replay and learn, no new rules. A proposal is tested only on trades entered **after** it was written.

## This week

| records | trades | wins | losses | mean | P&L |
|---|---|---|---|---|---|
| counterfactual day-trader | 52 | 20 | 31 | -0.06R | – |
| paper day-trader | 6 | 2 | 4 | -0.68R | $-2,123.14 |



Records written this run: 0 new, 0 amended, 144 in total.

## Lessons

- **Skipped candidates (replayed), day-trader**, to 2026-11-29: 76 trades, 23 wins, 52 losses, mean -0.25R.
- Winners most often had **regime trend = down** (96% of winners, 85% of losers; mean -0.19R with it, -0.69R without, 67 vs 9 trades) *(no verdict: under 20 trades)*.
- Losers most often had **regime strength = range** (77% of losers, 74% of winners; mean -0.29R with it, -0.10R without) *(no verdict: under 20 trades)*.
- The skip rule's choices: taken, these skipped candidates would have averaged -0.25R each, so skipping them was right on average.
- **Paper, day-trader**, to 2026-11-29: 14 trades, 7 wins, 7 losses, mean -0.04R, P&L $-1,759.08.
- Winners most often had **regime trend = up** (71% of winners, 14% of losers; mean +0.94R with it, -0.77R without, 6 vs 8 trades) *(no verdict: under 20 trades)*.
- Losers most often had **regime trend = down** (86% of losers, 29% of winners; mean -0.77R with it, +0.94R without) *(no verdict: under 20 trades)*.
- 4 of 14 trades broke their own rules (position carried overnight 4, risk-limit violation 2); they averaged -0.95R against +0.32R for the rest and cost $-2,653.69 in total. These are bugs to fix (PLAYBOOK section 4), not rule changes.
- No finding passed the bar for a proposal (14 tests; a proposal needs at least 20 trades with and without the feature, a losing group and p < 0.05 after Holm). Nothing is proposed this week.

## counterfactual day-trader (to date)

**What winners had in common** (feature values over-represented among winners)

| feature | value | share of winners | share of losers | mean with | mean without | trades |
|---|---|---|---|---|---|---|
| regime trend | down | 96% | 85% | -0.19R | -0.69R | 67 / 9 |
| news | no news flagged | 78% | 67% | -0.15R | -0.50R | 54 / 22 |
| session | 09:30-10:30 NY | 100% | 98% | -0.24R | -0.75R | 75 / 1 |
| time machine | time machine p(target) < 30% | 100% | 98% | -0.24R | -1.00R | 75 / 1 |

**What losers had in common**

| feature | value | share of losers | share of winners | mean with | mean without | trades |
|---|---|---|---|---|---|---|
| regime strength | range | 77% | 74% | -0.29R | -0.10R | 58 / 18 |
| regime stress | calm | 77% | 74% | -0.29R | -0.10R | 58 / 18 |
| regime rates | flat | 96% | 96% | -0.26R | -0.06R | 73 / 3 |

**Rule breaks**: 0 of 76 trades

_none_

**Slippage**: no measured fills (shadow and replayed trades have none; long-term fills store no reference price)

**Regime at entry**

| regime | value | trades | mean | win rate | verdict |
|---|---|---|---|---|---|
| rates | flat | 73 | -0.26R | 30% | enough trades to compare |
| rates | rising | 3 | -0.06R | 33% | no verdict (under 20 trades) |
| strength | range | 58 | -0.29R | 29% | enough trades to compare |
| strength | strong trend | 18 | -0.10R | 33% | no verdict (under 20 trades) |
| stress | calm | 58 | -0.29R | 29% | enough trades to compare |
| stress | stress | 18 | -0.10R | 33% | no verdict (under 20 trades) |
| trend | down | 67 | -0.19R | 33% | enough trades to compare |
| trend | up | 9 | -0.69R | 11% | no verdict (under 20 trades) |
| volatility | high | 76 | -0.25R | 30% | enough trades to compare |

**Known only after entry** (how it ended, how long it was held, slippage band: reported, never a rule)

| feature | value | trades | mean | win rate |
|---|---|---|---|---|
| exit | neither | 21 | +0.47R | 67% |
| exit | stop | 46 | -1.00R | 0% |
| exit | target | 9 | +1.91R | 100% |

## paper day-trader (to date)

**What winners had in common** (feature values over-represented among winners)

| feature | value | share of winners | share of losers | mean with | mean without | trades |
|---|---|---|---|---|---|---|
| regime trend | up | 71% | 14% | +0.94R | -0.77R | 6 / 8 |
| side | SHORT | 71% | 14% | +0.94R | -0.77R | 6 / 8 |
| regime strength | range | 100% | 71% | +0.15R | -1.21R | 12 / 2 |
| regime stress | calm | 100% | 71% | +0.15R | -1.21R | 12 / 2 |
| same-way trade earlier that day | no | 100% | 71% | +0.12R | -1.00R | 12 / 2 |
| session | 09:30-10:30 NY | 100% | 86% | +0.03R | -0.96R | 13 / 1 |

**What losers had in common**

| feature | value | share of losers | share of winners | mean with | mean without | trades |
|---|---|---|---|---|---|---|
| regime trend | down | 86% | 29% | -0.77R | +0.94R | 8 / 6 |
| side | LONG | 86% | 29% | -0.77R | +0.94R | 8 / 6 |
| symbol | QQQ | 57% | 43% | -0.13R | +0.05R | 7 / 7 |

**Rule breaks**: 4 of 14 trades

| trade | what broke | result |
|---|---|---|
| DT-2026-11-18-orb-SPY-1450 | position carried overnight: entered 2026-11-18, closed 2026-11-19 at 10:36 New York; the rule is flat by 15:55 | +2.22R |
| DT-2026-11-23-orb-SPY-1525 | position carried overnight: entered 2026-11-23, closed 2026-11-24 at 09:37 New York; the rule is flat by 15:55 | -1.04R |
| DT-2026-11-23-orb-QQQ-1525 | position carried overnight: entered 2026-11-23, closed 2026-11-24 at 09:37 New York; the rule is flat by 15:55; risk-limit violation: lost -1.38R, beyond the planned 1R: the stop did not hold (the position was carried overnight) | -1.38R |
| DT-2026-11-24-orb-SPY-1450 | position carried overnight: entered 2026-11-24, closed 2026-11-25 at 09:42 New York; the rule is flat by 15:55; risk-limit violation: lost -3.60R, beyond the planned 1R: the stop did not hold (the position was carried overnight) | -3.60R |

**Slippage**: no measured fills (shadow and replayed trades have none; long-term fills store no reference price)

**Regime at entry**

| regime | value | trades | mean | win rate | verdict |
|---|---|---|---|---|---|
| rates | flat | 12 | -0.15R | 50% | no verdict (under 20 trades) |
| rates | rising | 2 | +0.63R | 50% | no verdict (under 20 trades) |
| strength | range | 12 | +0.15R | 58% | no verdict (under 20 trades) |
| strength | strong trend | 2 | -1.21R | 0% | no verdict (under 20 trades) |
| stress | calm | 12 | +0.15R | 58% | no verdict (under 20 trades) |
| stress | stress | 2 | -1.21R | 0% | no verdict (under 20 trades) |
| trend | down | 8 | -0.77R | 25% | no verdict (under 20 trades) |
| trend | up | 6 | +0.94R | 83% | no verdict (under 20 trades) |
| volatility | high | 14 | -0.04R | 50% | no verdict (under 20 trades) |

**Known only after entry** (how it ended, how long it was held, slippage band: reported, never a rule)

| feature | value | trades | mean | win rate |
|---|---|---|---|---|
| exit | closed at the 15:55 close-out the next day | 1 | +2.22R | 100% |
| holding | held 30-120 min | 3 | +0.47R | 67% |
| holding | held < 30 min | 5 | -0.23R | 40% |
| holding | held > 120 min | 6 | -0.14R | 50% |

## Tests

14 entry-time tests (permutation, 4000 draws, Holm across all of them). Candidates for a proposal: 0.

**Watch list** (p < 0.10 before correction, losing group: too weak to act on, shown so nobody acts on it by eye)

| test | trades | mean with | mean without | p | p after Holm | verdict |
|---|---|---|---|---|---|---|
| paper day-trader / regime trend = down | 8 / 6 | -0.77 | +0.94 | 0.0597 | 0.8358 | no verdict (under 20 trades on one side) |
| paper day-trader / side = LONG | 8 / 6 | -0.77 | +0.94 | 0.0657 | 0.8358 | no verdict (under 20 trades on one side) |

## Proposals

New this week: none.

_none_

## What the records could not tell

- signal time (the fill time is used; backfilled record): 14 trades
- slippage (no fill-versus-signal measurement in state/costs.json): 14 trades
- stop level: 14 trades
- exit reason (stop, target or close-out was not stored): 13 trades

See also: [[00 - Trade Lessons]] · [[00 - Research Loop]] · [[27 - Trade Autopsy]] · [[A small sample cannot tell skill from luck]] · [[A failure pattern counts only if it is rarer among the winners]]
