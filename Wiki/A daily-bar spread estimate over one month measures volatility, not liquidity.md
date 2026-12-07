---
categories:
  - "[[Evergreen]]"
created: 2026-12-08
source: "Financial Brain 72.0 cycle 2, data/fb72/eco/results.json and sensitivity_flat10.json (spread diagnostics over 23,972 name-months, 2019-2020), 8 Dec 2026"
tags:
  - evergreen
---

# A daily-bar spread estimate over one month measures volatility, not liquidity

## Idea

Financial Brain 72.0's second cycle estimated each stock's bid-ask spread from daily high, low and close prices over 21 sessions, using the Abdi-Ranaldo (2017) estimator. The test covered the 1,000 most traded US stocks in 2019-2020. The estimate had a rank correlation of -0.02 with dollar volume and +0.19 with volatility. Most stocks hit the estimator's floor. The most traded tenth still had a median half spread of 10 bp, higher than the middle deciles.

Portfolios built from these estimates paid 28-55 bp a side; portfolios of randomly chosen stocks paid about 34 bp. The pilot's execution criterion therefore eliminated 30 of 33 agents, including all 20 random ones. The three it spared held no stocks or held low-volatility stocks.

## Why it matters

Over one month of daily bars, the estimator's sampling noise is larger than the spreads of liquid stocks. A cost model built on it does not measure trading costs. It penalises volatile stocks and can eliminate good and random strategies alike. Without quote data, a fixed conservative cost (10 bp a side) with a separate flag for thinly traded names is more honest. Any cost estimate from daily bars is an assumption, not observed execution.

## Related

- [[A weak-price filter is also a bet against momentum]]
- [[Random strategies pass a weak survival screen about one time in ten]]
- [[A rule must survive the try-to-kill-it tests before it trades]]
