---
categories:
  - "[[Bot docs]]"
tags: [firm, research, campaign]
---
# Strategy campaign (9 Dec 2026)

Research only, paper only. Oliver asked for the best strategy the firm can build, using the common trading ideas (MACD, RSI, moving averages, EMA, Bollinger Bands, breakouts, support and resistance, pullbacks, mean reversion, momentum, leverage, position sizing...) and then a niche, less crowded edge. 13 rules in two families, every one written down and registered (state/firm/registry.jsonl) **before** its first test: QF-CAMPAIGN-1 (9 rules) and QF-NICHE-1 (4 rules). Settings are textbook defaults; nothing was tuned.

How it was tested: the decision uses the close of day t and earns day t+1. Costs are 10 bps per unit of turnover plus 5 bps slippage. Leverage is financed at the cash rate + 1% a year. Market-timing rules run on SPY from July 2007 (19 years, including 2008, 2020 and 2022). Stock rules use point-in-time S&P 500 members on free data from 2016. A data-quality guard cuts any price series at its first impossible bar, because free data reuses old tickers (LLL, PX, MON, POM, STI) for new companies.

## Market timing on SPY, July 2007 to Dec 2026

| Rule | Per year | Sharpe | Hold-out Sharpe | Worst drop | Beta | Gate |
|---|---|---|---|---|---|---|
| **SPY (buy and hold)** | **+10.3%** | 0.53 | 0.61 | 55.2% | 1.00 | benchmark |
| A1 above 200-day SMA, else cash | +7.5% | 0.55 | 0.55 | 21.9% | 0.36 | FAIL |
| A2 positive MACD crossover | +3.5% | 0.24 | 0.09 | 24.3% | 0.32 | FAIL |
| A3 RSI(2) oversold pullback | +0.0% | -0.11 | 0.17 | 39.0% | 0.19 | FAIL |
| A4 Bollinger lower-band bounce | +3.5% | 0.27 | 0.68 | 29.2% | 0.21 | FAIL |
| A5 golden cross (50/200 EMA) | +7.1% | 0.45 | 0.55 | 34.1% | 0.52 | FAIL |
| A6 1.5x SPY above 200-day SMA | +9.7% | 0.53 | 0.53 | 32.1% | 0.54 | FAIL |
| A7 2x SPY above 200-day SMA | **+11.5%** | 0.52 | 0.52 | 41.6% | 0.72 | FAIL |
| N1 turn of the month | +0.7% | -0.05 | -0.20 | 23.6% | 0.13 | FAIL |
| N2 overnight only | -50.3% | -5.85 | -6.99 | 100% | 0.39 | FAIL (costs) |
| N3 volatility-managed SPY | +9.6% | **0.58** | 0.54 | 36.1% | 0.67 | FAIL |
| N4 firm blend (vol-managed in uptrends, Treasuries in downtrends, turn of month) | +7.7% | 0.48 | 0.30 | 30.4% | 0.41 | FAIL |

## Stock picking in the S&P 500, 2016 to Dec 2026

| Rule | Per year | Sharpe | Worst drop | Gate |
|---|---|---|---|---|
| **SPY** | **+14.2%** | 0.70 | 33.8% | benchmark |
| B1 weekly pullback (worst 5-day losers in uptrends) | -2.9% | -0.11 | 54.3% | FAIL |
| B2 52-week-high breakout with market filter | +3.6% | 0.15 | 37.6% | FAIL |

Before costs, B1 made +197% and B2 tracked SPY on the days it was invested: weekly and monthly churn of 20 to 50 stocks costs 4% to 15% a year.

## Verdict

- Nothing beats SPY after risk with proof. The only rule that out-earned SPY (A7, 2x SPY with a 200-day filter: +11.5% against +10.3%) did it with borrowed money, not an edge, and still fell 42%.
- The real value is **drawdown control**: A1 kept almost all of SPY's Sharpe with a worst drop of 22% instead of 55%. N3 (volatility targeting) had the best Sharpe, at 0.58.
- Oscillators (MACD, RSI, Bollinger, stochastic-type entries) and short-term stock churn lose to costs.
- Deflated Sharpe at the firm's trial count of record (243,884 + all firm families) is below 0.05 for every rule; the Skeptic blocks all 13.
