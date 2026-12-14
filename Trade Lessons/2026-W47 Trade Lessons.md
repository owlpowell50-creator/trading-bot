---
categories:
  - "[[Research]]"
type: trade-lessons
week: "2026-W47"
from: 2026-11-16
to: 2026-11-22
generated: tools/tradelearn/note.py (never edit by hand)
updated: 2026-12-14T00:13:29Z
tags:
  - trade-lessons
  - paper-trading
---

# Trade lessons, 2026-W47 (2026-11-16 to 2026-11-22)

> [!info] Research only
> What the bots' own trades taught this week. Every number comes from the trade records in `state/tradelearn/trades.jsonl` (built from the learning journal). Findings become **proposals** only; each goes through the experiment memory, the evidence pipeline on forward trades, the overfitting audit and the version gate like any new strategy, then Claude 3's and the Auditor's review and the owner. Nothing here changes what a bot does.

> [!warning] Owner's rule for this data
> Trades from Dec 2025 on: replay and learn, no new rules. A proposal is tested only on trades entered **after** it was written.

## This week

| records | trades | wins | losses | mean | P&L |
|---|---|---|---|---|---|
| counterfactual day-trader | 24 | 3 | 21 | -0.65R | – |
| paper day-trader | 8 | 5 | 3 | +0.44R | $364.06 |



Records written this run: 144 new, 0 amended, 144 in total.

## Lessons

- **Skipped candidates (replayed), day-trader**, to 2026-11-22: 24 trades, 3 wins, 21 losses, mean -0.65R.
- Winners most often had **news = no news flagged** (100% of winners, 57% of losers; mean -0.44R with it, -1.00R without, 15 vs 9 trades) *(no verdict: under 20 trades)*.
- Losers most often had **regime rates = flat** (90% of losers, 67% of winners; mean -0.74R with it, -0.06R without) *(no verdict: under 20 trades)*.
- The skip rule's choices: taken, these skipped candidates would have averaged -0.65R each, so skipping them was right on average.
- **Paper, day-trader**, to 2026-11-22: 8 trades, 5 wins, 3 losses, mean +0.44R, P&L $364.06.
- Winners most often had **regime trend = up** (100% of winners, 33% of losers; mean +0.94R with it, -1.05R without, 6 vs 2 trades) *(no verdict: under 20 trades)*.
- Losers most often had **regime trend = down** (67% of losers, 0% of winners; mean -1.05R with it, +0.94R without) *(no verdict: under 20 trades)*.
- 1 of 8 trades broke their own rules (position carried overnight 1); they averaged +2.22R against +0.19R for the rest and cost $316.75 in total. These are bugs to fix (PLAYBOOK section 4), not rule changes.
- No finding passed the bar for a proposal (4 tests; a proposal needs at least 20 trades with and without the feature, a losing group and p < 0.05 after Holm). Nothing is proposed this week.

## counterfactual day-trader (to date)

**What winners had in common** (feature values over-represented among winners)

| feature | value | share of winners | share of losers | mean with | mean without | trades |
|---|---|---|---|---|---|---|
| news | no news flagged | 100% | 57% | -0.44R | -1.00R | 15 / 9 |
| regime trend | down | 67% | 62% | -0.63R | -0.69R | 15 / 9 |

**What losers had in common**

| feature | value | share of losers | share of winners | mean with | mean without | trades |
|---|---|---|---|---|---|---|
| regime rates | flat | 90% | 67% | -0.74R | -0.06R | 21 / 3 |

**Rule breaks**: 0 of 24 trades

_none_

**Slippage**: no measured fills (shadow and replayed trades have none; long-term fills store no reference price)

**Regime at entry**

| regime | value | trades | mean | win rate | verdict |
|---|---|---|---|---|---|
| rates | flat | 21 | -0.74R | 10% | enough trades to compare |
| rates | rising | 3 | -0.06R | 33% | no verdict (under 20 trades) |
| strength | range | 24 | -0.65R | 12% | enough trades to compare |
| stress | calm | 24 | -0.65R | 12% | enough trades to compare |
| trend | down | 15 | -0.63R | 13% | no verdict (under 20 trades) |
| trend | up | 9 | -0.69R | 11% | no verdict (under 20 trades) |
| volatility | high | 24 | -0.65R | 12% | enough trades to compare |

**Known only after entry** (how it ended, how long it was held, slippage band: reported, never a rule)

| feature | value | trades | mean | win rate |
|---|---|---|---|---|
| exit | stop | 21 | -1.00R | 0% |
| exit | target | 3 | +1.78R | 100% |

## paper day-trader (to date)

**What winners had in common** (feature values over-represented among winners)

| feature | value | share of winners | share of losers | mean with | mean without | trades |
|---|---|---|---|---|---|---|
| regime trend | up | 100% | 33% | +0.94R | -1.05R | 6 / 2 |
| side | SHORT | 100% | 33% | +0.94R | -1.05R | 6 / 2 |
| same-way trade earlier that day | no | 100% | 67% | +0.64R | -0.96R | 7 / 1 |
| session | 09:30-10:30 NY | 100% | 67% | +0.64R | -0.96R | 7 / 1 |
| symbol | SPY | 60% | 33% | +0.86R | +0.01R | 4 / 4 |
| regime rates | flat | 80% | 67% | +0.38R | +0.63R | 6 / 2 |

**What losers had in common**

| feature | value | share of losers | share of winners | mean with | mean without | trades |
|---|---|---|---|---|---|---|
| regime trend | down | 67% | 0% | -1.05R | +0.94R | 2 / 6 |
| side | LONG | 67% | 0% | -1.05R | +0.94R | 2 / 6 |
| symbol | QQQ | 67% | 40% | +0.01R | +0.86R | 4 / 4 |

**Rule breaks**: 1 of 8 trades

| trade | what broke | result |
|---|---|---|
| DT-2026-11-18-orb-SPY-1450 | position carried overnight: entered 2026-11-18, closed 2026-11-19 at 10:36 New York; the rule is flat by 15:55 | +2.22R |

**Slippage**: no measured fills (shadow and replayed trades have none; long-term fills store no reference price)

**Regime at entry**

| regime | value | trades | mean | win rate | verdict |
|---|---|---|---|---|---|
| rates | flat | 6 | +0.38R | 67% | no verdict (under 20 trades) |
| rates | rising | 2 | +0.63R | 50% | no verdict (under 20 trades) |
| strength | range | 8 | +0.44R | 62% | no verdict (under 20 trades) |
| stress | calm | 8 | +0.44R | 62% | no verdict (under 20 trades) |
| trend | down | 2 | -1.05R | 0% | no verdict (under 20 trades) |
| trend | up | 6 | +0.94R | 83% | no verdict (under 20 trades) |
| volatility | high | 8 | +0.44R | 62% | no verdict (under 20 trades) |

**Known only after entry** (how it ended, how long it was held, slippage band: reported, never a rule)

| feature | value | trades | mean | win rate |
|---|---|---|---|---|
| exit | closed at the 15:55 close-out the next day | 1 | +2.22R | 100% |
| holding | held 30-120 min | 3 | +0.47R | 67% |
| holding | held < 30 min | 4 | -0.03R | 50% |
| holding | held > 120 min | 1 | +2.22R | 100% |

## Tests

4 entry-time tests (permutation, 4000 draws, Holm across all of them). Candidates for a proposal: 0.

**Watch list** (p < 0.10 before correction, losing group: too weak to act on, shown so nobody acts on it by eye)

_none_

## Proposals

New this week: none.

_none_

## What the records could not tell

- signal time (the fill time is used; backfilled record): 8 trades
- slippage (no fill-versus-signal measurement in state/costs.json): 8 trades
- stop level: 8 trades
- exit reason (stop, target or close-out was not stored): 7 trades

See also: [[00 - Trade Lessons]] · [[00 - Research Loop]] · [[27 - Trade Autopsy]] · [[A small sample cannot tell skill from luck]] · [[A failure pattern counts only if it is rarer among the winners]]
