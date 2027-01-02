---
categories:
  - "[[Research]]"
type: trade-lessons
week: "2026-W53"
from: 2026-12-28
to: 2027-01-03
generated: tools/tradelearn/note.py (never edit by hand)
updated: 2027-01-02T15:23:52Z
tags:
  - trade-lessons
  - paper-trading
---

# Trade lessons, 2026-W53 (2026-12-28 to 2027-01-03)

> [!info] Research only
> What the bots' own trades taught this week. Every number comes from the trade records in `state/tradelearn/trades.jsonl` (built from the learning journal). Findings become **proposals** only; each goes through the experiment memory, the evidence pipeline on forward trades, the overfitting audit and the version gate like any new strategy, then Claude 3's and the Auditor's review and the owner. Nothing here changes what a bot does.

> [!warning] Owner's rule for this data
> Trades from Dec 2025 on: replay and learn, no new rules. A proposal is tested only on trades entered **after** it was written.

## This week

| records | trades | wins | losses | mean | P&L |
|---|---|---|---|---|---|
| counterfactual day-trader | 28 | 6 | 22 | -0.58R | – |
| paper day-trader | 2 | 2 | 0 | +0.33R | $237.18 |
| shadow day-trader | 1 | 0 | 1 | -1.00R | – |



Records written this run: 0 new, 0 amended, 230 in total.

## Lessons

- **Skipped candidates (replayed), day-trader**, to 2027-01-03: 197 trades, 50 wins, 146 losses, mean -0.39R.
- Winners most often had **time machine = time machine p(target) < 30%** (94% of winners, 82% of losers; mean -0.33R with it, -0.75R without, 167 vs 30 trades).
- Losers most often had **regime strength = range** (92% of losers, 88% of winners; mean -0.42R with it, -0.10R without) *(no verdict: under 20 trades)*.
- The skip rule's choices: taken, these skipped candidates would have averaged -0.39R each, so skipping them was right on average.
- **Paper, day-trader**, to 2027-01-03: 23 trades, 13 wins, 10 losses, mean +0.00R, P&L $-1,463.69.
- Winners most often had **regime trend = up** (85% of winners, 20% of losers; mean +0.64R with it, -0.82R without, 13 vs 10 trades) *(no verdict: under 20 trades)*.
- Losers most often had **regime trend = down** (80% of losers, 15% of winners; mean -0.82R with it, +0.64R without) *(no verdict: under 20 trades)*.
- 4 of 23 trades broke their own rules (position carried overnight 4, risk-limit violation 2); they averaged -0.95R against +0.20R for the rest and cost $-2,653.69 in total. These are bugs to fix (PLAYBOOK section 4), not rule changes.
- Slippage: median round trip 2.26 bp against the 2.0 bp the research assumes (5 of 9 fills above it, 1 above twice it); the cost model is too optimistic for these fills.
- **Paper, long-term**, to 2027-01-03: 5 trades, 2 wins, 3 losses, mean -1.50%, P&L $-2,398.85.
- Winners most often had **symbol = SGOV** (50% of winners, 0% of losers; mean +0.20% with it, -2.00% without, 1 vs 4 trades) *(no verdict: under 20 trades)*.
- **Shadow (rule fired, no order), day-trader**, to 2027-01-03: 5 trades, 3 wins, 2 losses, mean +0.09R.
- Winners most often had **side = SHORT** (67% of winners, 0% of losers; mean +1.16R with it, -0.63R without, 2 vs 3 trades) *(no verdict: under 20 trades)*.
- Losers most often had **side = LONG** (100% of losers, 33% of winners; mean -0.63R with it, +1.16R without) *(no verdict: under 20 trades)*.
- No finding passed the bar for a proposal (46 tests; a proposal needs at least 20 trades with and without the feature, a losing group and p < 0.05 after Holm). Nothing is proposed this week.

## counterfactual day-trader (to date)

**What winners had in common** (feature values over-represented among winners)

| feature | value | share of winners | share of losers | mean with | mean without | trades |
|---|---|---|---|---|---|---|
| time machine | time machine p(target) < 30% | 94% | 82% | -0.33R | -0.75R | 167 / 30 |
| regime trend | down | 78% | 73% | -0.35R | -0.51R | 146 / 51 |
| news | no news flagged | 76% | 72% | -0.35R | -0.52R | 144 / 53 |
| session | 09:30-10:30 NY | 96% | 92% | -0.38R | -0.66R | 184 / 13 |

**What losers had in common**

| feature | value | share of losers | share of winners | mean with | mean without | trades |
|---|---|---|---|---|---|---|
| regime strength | range | 92% | 88% | -0.42R | -0.10R | 179 / 18 |
| regime stress | calm | 92% | 88% | -0.42R | -0.10R | 179 / 18 |
| regime rates | flat | 79% | 76% | -0.40R | -0.39R | 154 / 43 |

**Rule breaks**: 0 of 197 trades

_none_

**Slippage**: no measured fills (shadow and replayed trades have none; long-term fills store no reference price)

**Regime at entry**

| regime | value | trades | mean | win rate | verdict |
|---|---|---|---|---|---|
| rates | falling | 40 | -0.41R | 28% | enough trades to compare |
| rates | flat | 154 | -0.40R | 25% | enough trades to compare |
| rates | rising | 3 | -0.06R | 33% | no verdict (under 20 trades) |
| strength | range | 179 | -0.42R | 25% | enough trades to compare |
| strength | strong trend | 18 | -0.10R | 33% | no verdict (under 20 trades) |
| stress | calm | 179 | -0.42R | 25% | enough trades to compare |
| stress | stress | 18 | -0.10R | 33% | no verdict (under 20 trades) |
| trend | down | 146 | -0.35R | 27% | enough trades to compare |
| trend | up | 51 | -0.51R | 22% | enough trades to compare |
| volatility | high | 197 | -0.39R | 25% | enough trades to compare |

**Known only after entry** (how it ended, how long it was held, slippage band: reported, never a rule)

| feature | value | trades | mean | win rate |
|---|---|---|---|---|
| exit | neither | 47 | +0.39R | 68% |
| exit | stop | 132 | -1.01R | 0% |
| exit | target | 18 | +2.06R | 100% |

## paper day-trader (to date)

**What winners had in common** (feature values over-represented among winners)

| feature | value | share of winners | share of losers | mean with | mean without | trades |
|---|---|---|---|---|---|---|
| regime trend | up | 85% | 20% | +0.64R | -0.82R | 13 / 10 |
| side | SHORT | 54% | 30% | +0.41R | -0.31R | 10 / 13 |
| regime strength | range | 100% | 80% | +0.12R | -1.21R | 21 / 2 |
| regime stress | calm | 100% | 80% | +0.12R | -1.21R | 21 / 2 |
| same-way trade earlier that day | no | 100% | 80% | +0.10R | -1.00R | 21 / 2 |
| session | 09:30-10:30 NY | 100% | 90% | +0.05R | -0.96R | 22 / 1 |

**What losers had in common**

| feature | value | share of losers | share of winners | mean with | mean without | trades |
|---|---|---|---|---|---|---|
| regime trend | down | 80% | 15% | -0.82R | +0.64R | 10 / 13 |
| side | LONG | 70% | 46% | -0.31R | +0.41R | 13 / 10 |
| strategy | orb | 70% | 54% | -0.04R | +0.07R | 14 / 9 |
| regime rates | flat | 90% | 77% | -0.10R | +0.48R | 19 / 4 |
| symbol | QQQ | 50% | 46% | -0.06R | +0.06R | 11 / 12 |

**Rule breaks**: 4 of 23 trades

| trade | what broke | result |
|---|---|---|
| DT-2026-11-18-orb-SPY-1450 | position carried overnight: entered 2026-11-18, closed 2026-11-19 at 10:36 New York; the rule is flat by 15:55 | +2.22R |
| DT-2026-11-23-orb-SPY-1525 | position carried overnight: entered 2026-11-23, closed 2026-11-24 at 09:37 New York; the rule is flat by 15:55 | -1.04R |
| DT-2026-11-23-orb-QQQ-1525 | position carried overnight: entered 2026-11-23, closed 2026-11-24 at 09:37 New York; the rule is flat by 15:55; risk-limit violation: lost -1.38R, beyond the planned 1R: the stop did not hold (the position was carried overnight) | -1.38R |
| DT-2026-11-24-orb-SPY-1450 | position carried overnight: entered 2026-11-24, closed 2026-11-25 at 09:42 New York; the rule is flat by 15:55; risk-limit violation: lost -3.60R, beyond the planned 1R: the stop did not hold (the position was carried overnight) | -3.60R |

**Slippage**: 9 measured fills, median round trip 2.26 bp vs model 2.0 bp, mean cost +0.05R a trade

| worst fills | round trip bp | cost R |
|---|---|---|
| DT-2026-12-04-skill-pack-COST-1515 | 7.23 | 0.177 |
| DT-2026-12-04-orb-pair-QQQ-1450 | 3.59 | 0.033 |
| DT-2026-11-30-orb-pair-QQQ-1515 | 3.47 | 0.055 |
| DT-2026-12-04-orb-pair-SPY-1450 | 3.19 | 0.044 |
| DT-2026-12-03-orb-pair-QQQ-1500 | 2.26 | 0.032 |

**Regime at entry**

| regime | value | trades | mean | win rate | verdict |
|---|---|---|---|---|---|
| rates | falling | 2 | +0.33R | 100% | no verdict (under 20 trades) |
| rates | flat | 19 | -0.10R | 53% | no verdict (under 20 trades) |
| rates | rising | 2 | +0.63R | 50% | no verdict (under 20 trades) |
| strength | range | 21 | +0.12R | 62% | enough trades to compare |
| strength | strong trend | 2 | -1.21R | 0% | no verdict (under 20 trades) |
| stress | calm | 21 | +0.12R | 62% | enough trades to compare |
| stress | stress | 2 | -1.21R | 0% | no verdict (under 20 trades) |
| trend | down | 10 | -0.82R | 20% | no verdict (under 20 trades) |
| trend | up | 13 | +0.64R | 85% | no verdict (under 20 trades) |
| volatility | high | 23 | +0.00R | 56% | enough trades to compare |

**Known only after entry** (how it ended, how long it was held, slippage band: reported, never a rule)

| feature | value | trades | mean | win rate |
|---|---|---|---|---|
| exit | closed at the 15:55 close-out the next day | 1 | +2.22R | 100% |
| exit | closed at the 15:55 flatten | 5 | +0.38R | 100% |
| exit | hit target | 1 | +1.98R | 100% |
| exit | stopped out | 3 | -1.08R | 0% |
| holding | held 30-120 min | 7 | +0.02R | 43% |
| holding | held < 30 min | 5 | -0.23R | 40% |
| holding | held > 120 min | 11 | +0.10R | 73% |
| slippage | round trip 1-2x the model | 4 | +0.05R | 75% |
| slippage | round trip above 2x the model | 1 | -1.18R | 0% |
| slippage | round trip within the model | 4 | +0.41R | 75% |

## paper long-term (to date)

**What winners had in common** (feature values over-represented among winners)

| feature | value | share of winners | share of losers | mean with | mean without | trades |
|---|---|---|---|---|---|---|
| symbol | SGOV | 50% | 0% | +0.20% | -2.00% | 1 / 4 |
| symbol | VNQ | 50% | 0% | +1.70% | -2.30% | 1 / 4 |

**What losers had in common**

_none_

**Rule breaks**: 0 of 5 trades

_none_

**Slippage**: no measured fills (shadow and replayed trades have none; long-term fills store no reference price)

**Regime at entry**

| regime | value | trades | mean | win rate | verdict |
|---|---|---|---|---|---|
| rates | flat | 5 | -1.50% | 40% | no verdict (under 20 trades) |
| strength | range | 5 | -1.50% | 40% | no verdict (under 20 trades) |
| stress | calm | 5 | -1.50% | 40% | no verdict (under 20 trades) |
| trend | up | 5 | -1.50% | 40% | no verdict (under 20 trades) |
| volatility | high | 5 | -1.50% | 40% | no verdict (under 20 trades) |

**Known only after entry** (how it ended, how long it was held, slippage band: reported, never a rule)

_none_

## shadow day-trader (to date)

**What winners had in common** (feature values over-represented among winners)

| feature | value | share of winners | share of losers | mean with | mean without | trades |
|---|---|---|---|---|---|---|
| side | SHORT | 67% | 0% | +1.16R | -0.63R | 2 / 3 |
| strategy | orb-pair | 67% | 0% | +1.16R | -0.63R | 2 / 3 |
| regime trend | down | 100% | 50% | +0.36R | -1.00R | 4 / 1 |
| regime rates | flat | 67% | 50% | +0.44R | -0.45R | 3 / 2 |
| session | 09:30-10:30 NY | 67% | 50% | +0.44R | -0.45R | 3 / 2 |

**What losers had in common**

| feature | value | share of losers | share of winners | mean with | mean without | trades |
|---|---|---|---|---|---|---|
| side | LONG | 100% | 33% | -0.63R | +1.16R | 3 / 2 |
| strategy | skill-pack | 100% | 33% | -0.63R | +1.16R | 3 / 2 |
| news | no news flagged | 50% | 0% | -1.00R | +0.36R | 1 / 4 |
| regime trend | up | 50% | 0% | -1.00R | +0.36R | 1 / 4 |
| symbol | V | 50% | 0% | -1.00R | +0.36R | 1 / 4 |
| time machine | time machine p(target) 30-40% | 50% | 0% | -1.00R | +0.36R | 1 / 4 |

**Rule breaks**: 0 of 5 trades

_none_

**Slippage**: no measured fills (shadow and replayed trades have none; long-term fills store no reference price)

**Regime at entry**

| regime | value | trades | mean | win rate | verdict |
|---|---|---|---|---|---|
| rates | falling | 2 | -0.45R | 50% | no verdict (under 20 trades) |
| rates | flat | 3 | +0.44R | 67% | no verdict (under 20 trades) |
| strength | range | 5 | +0.09R | 60% | no verdict (under 20 trades) |
| stress | calm | 5 | +0.09R | 60% | no verdict (under 20 trades) |
| trend | down | 4 | +0.36R | 75% | no verdict (under 20 trades) |
| trend | up | 1 | -1.00R | 0% | no verdict (under 20 trades) |
| volatility | high | 5 | +0.09R | 60% | no verdict (under 20 trades) |

**Known only after entry** (how it ended, how long it was held, slippage band: reported, never a rule)

| feature | value | trades | mean | win rate |
|---|---|---|---|---|
| exit | neither | 3 | +0.81R | 100% |
| exit | stop | 2 | -1.00R | 0% |

## Tests

46 entry-time tests (permutation, 4000 draws, Holm across all of them). Candidates for a proposal: 0.

**Watch list** (p < 0.10 before correction, losing group: too weak to act on, shown so nobody acts on it by eye)

| test | trades | mean with | mean without | p | p after Holm | verdict |
|---|---|---|---|---|---|---|
| paper day-trader / regime trend = down | 10 / 13 | -0.82 | +0.64 | 0.013 | 0.572 | no verdict (under 20 trades on one side) |
| counterfactual day-trader / time machine = time machine p(target) 30-40% | 30 / 167 | -0.75 | -0.33 | 0.035 | 1.0 | not significant after Holm |

## Proposals

New this week: none.

_none_

## What the records could not tell

- signal time (the fill time is used; backfilled record): 18 trades
- slippage (no fill-versus-signal measurement in state/costs.json): 14 trades
- stop level: 14 trades
- exit reason (stop, target or close-out was not stored): 13 trades
- slippage (market orders; the reference price was not stored): 5 trades
- per-trade risk (the long-term bot sizes by weight, not by stop): 5 trades
- the signal of the buy day (only status and equity were stored): 5 trades
- signal bar and what the rule saw (not stored before 4 Dec 2026): 2 trades

See also: [[00 - Trade Lessons]] · [[00 - Research Loop]] · [[27 - Trade Autopsy]] · [[A small sample cannot tell skill from luck]] · [[A failure pattern counts only if it is rarer among the winners]]
