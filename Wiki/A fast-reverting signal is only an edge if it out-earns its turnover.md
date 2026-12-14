---
categories:
  - "[[Evergreen]]"
created: 2026-12-14
source: "Research Loop/Statistical Arbitrage.md (tools/statarb, protocol 1344bbb7fc73e510, run 14 Dec 2026)"
---
# A fast-reverting signal is only an edge if it out-earns its turnover

## Idea

The shorter a signal's half-life, the more often the book must trade to harvest it, and the cost grows with the trading while the gross edge does not. Check gross edge per year against turnover per year times the round-trip cost before believing a mean-reversion backtest.

## Why it matters

The stock statistical-arbitrage test of 14 Dec 2026 found real mean reversion in S&P 500 residuals (median half-life about 4 days, 56% of trades moved the right way) and a market-neutral book (beta to SPY 0.03). But the book turned over about 38 times its capital a year, so trading and borrow costs (about 2.5% a year at $1M) ate most of the 3.6% a year it earned over cash in 2007-2020, and all of the 2.1% it earned after 2020. Above about $10M the square-root impact made it lose money.

## Related

- [[Statistical Arbitrage]]
- [[Strategy Library]]
- [[PLAYBOOK]]
