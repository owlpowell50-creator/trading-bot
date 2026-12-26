---
categories:
  - "[[Research]]"
type: trade-lessons
week: "2026-W52"
from: 2026-12-21
to: 2026-12-27
generated: tools/tradelearn/note.py (never edit by hand)
updated: 2026-12-26T14:56:32Z
tags:
  - trade-lessons
  - paper-trading
---

# Trade lessons, 2026-W52 (2026-12-21 to 2026-12-27)

> [!info] Research only
> What the bots' own trades taught this week. Every number comes from the trade records in `state/tradelearn/trades.jsonl` (built from the learning journal). Findings become **proposals** only; each goes through the experiment memory, the evidence pipeline on forward trades, the overfitting audit and the version gate like any new strategy, then Claude 3's and the Auditor's review and the owner. Nothing here changes what a bot does.

> [!warning] Owner's rule for this data
> Trades from Dec 2025 on: replay and learn, no new rules. A proposal is tested only on trades entered **after** it was written.

## This week

| records | trades | wins | losses | mean | P&L |
|---|---|---|---|---|---|
| counterfactual day-trader | 13 | 1 | 12 | -0.77R | – |
| paper long-term | 1 | 1 | 0 | +0.20% | $82.76 |

Both paper bots have been on the cash / no-trade policy since 7 Dec 2026, so new paper fills are rare; shadow entries are the rule firing without an order.

Records written this run: 0 new, 0 amended, 186 in total.

## Lessons

- **Skipped candidates (replayed), day-trader**, to 2026-12-27: 157 trades, 39 wins, 117 losses, mean -0.39R.
- Winners most often had **time machine = time machine p(target) < 30%** (95% of winners, 87% of losers; mean -0.35R with it, -0.71R without, 140 vs 17 trades) *(no verdict: under 20 trades)*.
- Losers most often had **regime strength = range** (90% of losers, 85% of winners; mean -0.43R with it, -0.10R without) *(no verdict: under 20 trades)*.
- The skip rule's choices: taken, these skipped candidates would have averaged -0.39R each, so skipping them was right on average.
- **Paper, day-trader**, to 2026-12-27: 21 trades, 11 wins, 10 losses, mean -0.03R, P&L $-1,700.87.
- Winners most often had **regime trend = up** (82% of winners, 20% of losers; mean +0.70R with it, -0.82R without, 11 vs 10 trades) *(no verdict: under 20 trades)*.
- Losers most often had **regime trend = down** (80% of losers, 18% of winners; mean -0.82R with it, +0.70R without) *(no verdict: under 20 trades)*.
- 4 of 21 trades broke their own rules (position carried overnight 4, risk-limit violation 2); they averaged -0.95R against +0.19R for the rest and cost $-2,653.69 in total. These are bugs to fix (PLAYBOOK section 4), not rule changes.
- Slippage: median round trip 3.19 bp against the 2.0 bp the research assumes (5 of 7 fills above it, 1 above twice it); the cost model is too optimistic for these fills.
- **Paper, long-term**, to 2026-12-27: 5 trades, 2 wins, 3 losses, mean -1.50%, P&L $-2,398.85.
- Winners most often had **symbol = SGOV** (50% of winners, 0% of losers; mean +0.20% with it, -2.00% without, 1 vs 4 trades) *(no verdict: under 20 trades)*.
- **Shadow (rule fired, no order), day-trader**, to 2026-12-27: 3 trades, 2 wins, 1 losses, mean +0.44R.
- Winners most often had **session = 09:30-10:30 NY** (100% of winners, 0% of losers; mean +1.16R with it, -1.00R without, 2 vs 1 trades) *(no verdict: under 20 trades)*.
- Losers most often had **news = news flagged** (100% of losers, 0% of winners; mean -1.00R with it, +1.16R without) *(no verdict: under 20 trades)*.
- No finding passed the bar for a proposal (42 tests; a proposal needs at least 20 trades with and without the feature, a losing group and p < 0.05 after Holm). Nothing is proposed this week.

## counterfactual day-trader (to date)

**What winners had in common** (feature values over-represented among winners)

| feature | value | share of winners | share of losers | mean with | mean without | trades |
|---|---|---|---|---|---|---|
| time machine | time machine p(target) < 30% | 95% | 87% | -0.35R | -0.71R | 140 / 17 |
| news | no news flagged | 74% | 68% | -0.31R | -0.58R | 109 / 48 |
| session | 09:30-10:30 NY | 97% | 94% | -0.38R | -0.61R | 149 / 8 |
| regime trend | down | 87% | 85% | -0.39R | -0.42R | 134 / 23 |

**What losers had in common**

| feature | value | share of losers | share of winners | mean with | mean without | trades |
|---|---|---|---|---|---|---|
| regime strength | range | 90% | 85% | -0.43R | -0.10R | 139 / 18 |
| regime stress | calm | 90% | 85% | -0.43R | -0.10R | 139 / 18 |
| regime rates | flat | 98% | 97% | -0.40R | -0.06R | 154 / 3 |

**Rule breaks**: 0 of 157 trades

_none_

**Slippage**: no measured fills (shadow and replayed trades have none; long-term fills store no reference price)

**Regime at entry**

| regime | value | trades | mean | win rate | verdict |
|---|---|---|---|---|---|
| rates | flat | 154 | -0.40R | 25% | enough trades to compare |
| rates | rising | 3 | -0.06R | 33% | no verdict (under 20 trades) |
| strength | range | 139 | -0.43R | 24% | enough trades to compare |
| strength | strong trend | 18 | -0.10R | 33% | no verdict (under 20 trades) |
| stress | calm | 139 | -0.43R | 24% | enough trades to compare |
| stress | stress | 18 | -0.10R | 33% | no verdict (under 20 trades) |
| trend | down | 134 | -0.39R | 25% | enough trades to compare |
| trend | up | 23 | -0.42R | 22% | enough trades to compare |
| volatility | high | 157 | -0.39R | 25% | enough trades to compare |

**Known only after entry** (how it ended, how long it was held, slippage band: reported, never a rule)

| feature | value | trades | mean | win rate |
|---|---|---|---|---|
| exit | neither | 40 | +0.33R | 62% |
| exit | stop | 103 | -1.00R | 0% |
| exit | target | 14 | +2.04R | 100% |

## paper day-trader (to date)

**What winners had in common** (feature values over-represented among winners)

| feature | value | share of winners | share of losers | mean with | mean without | trades |
|---|---|---|---|---|---|---|
| regime trend | up | 82% | 20% | +0.70R | -0.82R | 11 / 10 |
| side | SHORT | 64% | 30% | +0.41R | -0.42R | 10 / 11 |
| regime strength | range | 100% | 80% | +0.10R | -1.21R | 19 / 2 |
| regime stress | calm | 100% | 80% | +0.10R | -1.21R | 19 / 2 |
| same-way trade earlier that day | no | 100% | 80% | +0.07R | -1.00R | 19 / 2 |
| session | 09:30-10:30 NY | 100% | 90% | +0.02R | -0.96R | 20 / 1 |

**What losers had in common**

| feature | value | share of losers | share of winners | mean with | mean without | trades |
|---|---|---|---|---|---|---|
| regime trend | down | 80% | 18% | -0.82R | +0.70R | 10 / 11 |
| side | LONG | 70% | 36% | -0.42R | +0.41R | 11 / 10 |
| strategy | orb | 70% | 64% | -0.04R | -0.00R | 14 / 7 |
| symbol | QQQ | 50% | 46% | -0.10R | +0.04R | 10 / 11 |

**Rule breaks**: 4 of 21 trades

| trade | what broke | result |
|---|---|---|
| DT-2026-11-18-orb-SPY-1450 | position carried overnight: entered 2026-11-18, closed 2026-11-19 at 10:36 New York; the rule is flat by 15:55 | +2.22R |
| DT-2026-11-23-orb-SPY-1525 | position carried overnight: entered 2026-11-23, closed 2026-11-24 at 09:37 New York; the rule is flat by 15:55 | -1.04R |
| DT-2026-11-23-orb-QQQ-1525 | position carried overnight: entered 2026-11-23, closed 2026-11-24 at 09:37 New York; the rule is flat by 15:55; risk-limit violation: lost -1.38R, beyond the planned 1R: the stop did not hold (the position was carried overnight) | -1.38R |
| DT-2026-11-24-orb-SPY-1450 | position carried overnight: entered 2026-11-24, closed 2026-11-25 at 09:42 New York; the rule is flat by 15:55; risk-limit violation: lost -3.60R, beyond the planned 1R: the stop did not hold (the position was carried overnight) | -3.60R |

**Slippage**: 7 measured fills, median round trip 3.19 bp vs model 2.0 bp, mean cost +0.06R a trade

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
| rates | flat | 19 | -0.10R | 53% | no verdict (under 20 trades) |
| rates | rising | 2 | +0.63R | 50% | no verdict (under 20 trades) |
| strength | range | 19 | +0.10R | 58% | no verdict (under 20 trades) |
| strength | strong trend | 2 | -1.21R | 0% | no verdict (under 20 trades) |
| stress | calm | 19 | +0.10R | 58% | no verdict (under 20 trades) |
| stress | stress | 2 | -1.21R | 0% | no verdict (under 20 trades) |
| trend | down | 10 | -0.82R | 20% | no verdict (under 20 trades) |
| trend | up | 11 | +0.70R | 82% | no verdict (under 20 trades) |
| volatility | high | 21 | -0.03R | 52% | enough trades to compare |

**Known only after entry** (how it ended, how long it was held, slippage band: reported, never a rule)

| feature | value | trades | mean | win rate |
|---|---|---|---|---|
| exit | closed at the 15:55 close-out the next day | 1 | +2.22R | 100% |
| exit | closed at the 15:55 flatten | 3 | +0.41R | 100% |
| exit | hit target | 1 | +1.98R | 100% |
| exit | stopped out | 3 | -1.08R | 0% |
| holding | held 30-120 min | 7 | +0.02R | 43% |
| holding | held < 30 min | 5 | -0.23R | 40% |
| holding | held > 120 min | 9 | +0.05R | 67% |
| slippage | round trip 1-2x the model | 4 | +0.05R | 75% |
| slippage | round trip above 2x the model | 1 | -1.18R | 0% |
| slippage | round trip within the model | 2 | +0.48R | 50% |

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
| session | 09:30-10:30 NY | 100% | 0% | +1.16R | -1.00R | 2 / 1 |
| side | SHORT | 100% | 0% | +1.16R | -1.00R | 2 / 1 |
| strategy | orb-pair | 100% | 0% | +1.16R | -1.00R | 2 / 1 |
| symbol | QQQ | 50% | 0% | +1.10R | +0.11R | 1 / 2 |
| symbol | SPY | 50% | 0% | +1.22R | +0.05R | 1 / 2 |

**What losers had in common**

| feature | value | share of losers | share of winners | mean with | mean without | trades |
|---|---|---|---|---|---|---|
| news | news flagged | 100% | 0% | -1.00R | +1.16R | 1 / 2 |
| session | 10:30-12:00 NY | 100% | 0% | -1.00R | +1.16R | 1 / 2 |
| side | LONG | 100% | 0% | -1.00R | +1.16R | 1 / 2 |
| strategy | skill-pack | 100% | 0% | -1.00R | +1.16R | 1 / 2 |
| symbol | DIS | 100% | 0% | -1.00R | +1.16R | 1 / 2 |
| time machine | time machine p(target) 30-40% | 100% | 0% | -1.00R | +1.16R | 1 / 2 |

**Rule breaks**: 0 of 3 trades

_none_

**Slippage**: no measured fills (shadow and replayed trades have none; long-term fills store no reference price)

**Regime at entry**

| regime | value | trades | mean | win rate | verdict |
|---|---|---|---|---|---|
| rates | flat | 3 | +0.44R | 67% | no verdict (under 20 trades) |
| strength | range | 3 | +0.44R | 67% | no verdict (under 20 trades) |
| stress | calm | 3 | +0.44R | 67% | no verdict (under 20 trades) |
| trend | down | 3 | +0.44R | 67% | no verdict (under 20 trades) |
| volatility | high | 3 | +0.44R | 67% | no verdict (under 20 trades) |

**Known only after entry** (how it ended, how long it was held, slippage band: reported, never a rule)

| feature | value | trades | mean | win rate |
|---|---|---|---|---|
| exit | neither | 2 | +1.16R | 100% |
| exit | stop | 1 | -1.00R | 0% |

## Tests

42 entry-time tests (permutation, 4000 draws, Holm across all of them). Candidates for a proposal: 0.

**Watch list** (p < 0.10 before correction, losing group: too weak to act on, shown so nobody acts on it by eye)

| test | trades | mean with | mean without | p | p after Holm | verdict |
|---|---|---|---|---|---|---|
| paper day-trader / regime trend = down | 10 / 11 | -0.82 | +0.70 | 0.0102 | 0.4284 | no verdict (under 20 trades on one side) |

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
