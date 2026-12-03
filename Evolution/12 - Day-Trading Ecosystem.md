---
categories:
  - "[[Evolution]]"
updated: "2026-12-03"
tags:
  - "evolution"
  - "dashboard"
  - "day-trading"
---

# 12 - Day-Trading Ecosystem

Simulated money only. 46,673 day-trading bots lived and died on real 5-minute bars of 34 symbols (4 index ETFs and the skill pack's 30 stocks), 2016-01-04 to 2026-12-02 (2,745 sessions). Each bot is one of 160 strategy settings in 11 families, traded on its own symbols with its own leverage (0.5x-4x), kill switch and wash-sale habit. Entries at the next bar's open, stops and targets inside the bar, flat by 15:55, 2 bp a round trip on ETFs and 4 bp on stocks. Every bot starts with $100,000 and dies below $25,000 (the pattern-day-trader minimum), 50% below its peak, when its live-style kill switch trips, or in the bottom 10% at a yearly census. Children of the top 20% are born at each census until 2022-12-30; after that nothing is bred and the years to 2026 are the sealed test.

> [!info] The rule, written before the results were seen: Rank families by the Sharpe ratio of their walk-forward (out-of-sample) monthly returns over the whole test. A family qualifies only if it beat cash and its worst fall was smaller than 50%. The top three qualifiers are the picks. Ties and near-ties are reported, not broken by looking at the sealed period.

**Picks before tax:** ORB pair: SPY and QQQ break the same way (the live rule's family), Opening-range breakout, one symbol · second seed (seed 11): ORB pair: SPY and QQQ break the same way (the live rule's family), VWAP reversion

**Picks after tax:** none: no family beat cash after tax · second seed: none

## Walk-forward family ranking, before tax

| Rank | Family | Sharpe | Annual return | Worst fall | Deflated Sharpe | Sharpe 2017-22 | Sharpe 2023-26 | Return 2023-26 | Sharpe, seed 11 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | **ORB pair: SPY and QQQ break the same way (the live rule's family)** | 0.22 | +4.3% | -35.8% | 18% | -0.22 | 0.79 | +13.6% | 0.07 |
| 2 | **Opening-range breakout, one symbol** | 0.17 | +4.0% | -26.5% | 14% | 0.25 | 0.01 | +3.7% | -0.55 |
| 3 | Opening gap: fade or go | -0.05 | +1.5% | -22.3% | 4% | 0.48 | -2.41 | -5.7% | -0.54 |
| 4 | RSI (intraday) | -0.17 | +1.1% | -20.9% | 2% | -0.40 | 0.13 | +5.0% | -1.10 |
| 5 | VWAP reversion | -0.32 | +0.5% | -14.6% | 0% | -0.58 | -0.08 | +3.5% | 0.06 |
| 6 | VWAP trend | -0.40 | -3.4% | -46.5% | 0% | -0.19 | -1.18 | -4.1% | -0.16 |
| 7 | Skill-pack core: 15-minute breakout, long only (the live skill pack's family) | -0.61 | -5.6% | -54.2% | 0% | -0.57 | -1.04 | -1.4% | -0.58 |
| 8 | Stochastic (intraday) | -1.35 | -5.4% | -44.3% | 0% | -1.27 | -1.49 | -3.6% | -0.54 |
| 9 | MACD (intraday) | -1.74 | -6.6% | -48.5% | 0% | -1.42 | -3.41 | -4.7% | -1.86 |
| 10 | Random entries (control group) | -1.76 | -2.6% | -22.7% | 0% | -1.04 | -3.23 | -3.6% | -1.50 |
| 11 | Intraday momentum (first half hour) | -1.88 | -3.4% | -29.6% | 0% | -1.43 | -3.72 | -2.2% | -2.31 |

The live day-trading strategies, replayed exactly on the same bars (in-sample: they were designed on this history, so they are references, not picks; same 2017-2026 window):

- Live ORB pair rule, exact replay (0.5% risk, 2x cap): Sharpe 0.67, +7.8% a year, worst fall -7.5%; 2023-26 Sharpe 0.64, +10.0% a year
- Live skill pack core, exact replay (no news or Monte Carlo filter): Sharpe -0.92, -15.4% a year, worst fall -84.5%; 2023-26 Sharpe -0.99, -14.8% a year
- Live day trader as run: ORB pair + skill core in one account: Sharpe -0.50, -8.8% a year, worst fall -68.4%; 2023-26 Sharpe -0.45, -6.5% a year

## After tax (all day-trading gains are short-term: 29%; wash-sale rule)

| Family | Sharpe | Annual return | Worst fall | Sharpe, seed 11 |
|---|---|---|---|---|
| ORB pair: SPY and QQQ break the same way (the live rule's family) | -0.16 | -0.2% | -48.8% | -0.33 |
| Opening-range breakout, one symbol | -0.25 | -2.3% | -47.5% | -0.92 |
| Opening gap: fade or go | -0.43 | -3.7% | -34.1% | -0.99 |
| RSI (intraday) | -0.67 | -3.9% | -38.7% | -1.33 |
| VWAP trend | -0.75 | -8.7% | -62.0% | -0.49 |
| VWAP reversion | -0.94 | -3.9% | -39.7% | -0.40 |
| Skill-pack core: 15-minute breakout, long only (the live skill pack's family) | -1.03 | -11.1% | -70.7% | -0.99 |
| Stochastic (intraday) | -1.53 | -6.9% | -52.2% | -0.76 |
| MACD (intraday) | -1.83 | -8.1% | -56.6% | -1.95 |
| Random entries (control group) | -1.92 | -4.2% | -35.1% | -1.76 |
| Intraday momentum (first half hour) | -1.97 | -4.1% | -34.4% | -2.31 |

- Live ORB pair rule, exact replay (0.5% risk, 2x cap) after tax: Sharpe 0.43, +6.0% a year
- Live skill pack core, exact replay (no news or Monte Carlo filter) after tax: Sharpe -0.76, -13.2% a year
- Live day trader as run: ORB pair + skill core in one account after tax: Sharpe -0.39, -7.0% a year

## Families

| Family | Bots ever | Alive | Died: drawdown / kill switch / census | Median annual return | After tax | Trades a year |
|---|---|---|---|---|---|---|
| Opening-range breakout, one symbol | 4,995 | 1,836 | 1,138 / 902 / 1,119 | -3.6% | -3.5% | 224 |
| ORB pair: SPY and QQQ break the same way (the live rule's family) | 5,524 | 3,673 | 405 / 931 / 515 | +0.9% | +0.7% | 100 |
| Skill-pack core: 15-minute breakout, long only (the live skill pack's family) | 4,253 | 1,931 | 735 / 784 / 803 | -2.6% | -2.4% | 158 |
| VWAP reversion | 6,191 | 2,975 | 746 / 1,040 / 1,430 | -2.1% | -1.7% | 66 |
| VWAP trend | 5,837 | 2,159 | 1,443 / 996 / 1,239 | -3.6% | -3.7% | 246 |
| RSI (intraday) | 3,196 | 783 | 614 / 668 / 1,130 | -6.0% | -5.4% | 140 |
| Stochastic (intraday) | 2,280 | 139 | 563 / 608 / 970 | -12.9% | -12.2% | 252 |
| MACD (intraday) | 2,165 | 127 | 565 / 560 / 913 | -13.9% | -13.3% | 248 |
| Opening gap: fade or go | 7,650 | 3,336 | 1,454 / 1,259 / 1,601 | -2.4% | -2.2% | 91 |
| Intraday momentum (first half hour) | 2,087 | 333 | 168 / 476 / 1,110 | -6.8% | -6.1% | 250 |
| Random entries (control group) | 2,495 | 496 | 348 / 586 / 1,065 | -6.0% | -5.5% | 251 |

## Genes

| Gene | Value | Bots | Alive | Median annual return | After tax |
|---|---|---|---|---|---|
| wash habit | none | 20,707 | 6,107 | -5.5% | -5.6% |
| wash habit | december | 12,265 | 4,156 | -4.7% | -4.0% |
| wash habit | always | 13,701 | 7,525 | -1.1% | -0.8% |
| kill switch | none | 20,245 | 9,269 | -3.6% | -3.4% |
| kill switch | pause | 16,109 | 7,825 | -3.5% | -3.2% |
| kill switch | live | 10,319 | 694 | -1.6% | -1.3% |
| leverage | 0.5x | 10,515 | 5,049 | -1.3% | — |
| leverage | 1x | 11,440 | 5,214 | -2.2% | — |
| leverage | 2x | 12,380 | 4,672 | -4.2% | — |
| leverage | 4x | 12,338 | 2,853 | -9.6% | — |

Without a wash-sale habit the median bot had $15,862 of losses pushed into a later tax year by the wash-sale rule. The *always* habit (skip a symbol for 21 sessions after any loss) did best mainly because it trades less: for strategies that lose money, fewer trades lose less. It is not an edge.

## Control group and checks

- Random-entry bots (same costs): 2,495 ever, 20% survived (other families 39%); best random bot +9.8% a year, median -6.0%.
- Counts add up: 17,788 alive + 28,885 dead = 46,673 (yes); deaths: drawdown 8,179, kill switch 8,810, census 11,895, below $25,000 1.
- Taxes paid by all bots $196,382,713; losses moved into a later year by wash sales $1,147,171,724. 1099-B style totals count a loss again each time a chain of wash sales carries it forward; 'moved to next year' is the part that changes the tax year, which is what costs money.
- Compute: 95.4 s for the main run, peak memory 0.67 GB, 0 language-model calls; second seed 90.9 s.

## Limits

- Kernel returns are per symbol and per day; a bot's day is the sum over its symbols, so intraday interaction between its symbols (shared buying power, order of fills) is not modelled.
- Costs are 2 bp per round trip on ETFs and 4 bp on stocks; no borrow fees on shorts, no data or platform fees.
- The live skill pack's news filter and Monte Carlo check cannot be replayed on history.
- The live strategies were designed on this same 2016-2026 history, so their rows are in-sample references, not out-of-sample picks.
- Wash-sale rule: forward window only, longs and shorts alike, no trader (Section 475) election.
- Survivorship: the 30 stocks are today's large companies, which favours long stock strategies before 2020.

Code: `evolution/daytrade.py` (ecosystem), `tools/daytrade_kernels.py` (strategy returns, built in GitHub Actions; raw bars never committed).

Related: [[11 - Family Ranking]] · [[21 - Best Strategies]] · [[17 - Day Trader Research]] · [[Most simple day-trading rules lose after costs]] · [[00 - Survival Dashboard]]
