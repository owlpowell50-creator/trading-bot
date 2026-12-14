---
categories:
  - "[[Evergreen]]"
created: 2026-12-14
source: "Research Loop/Merger Arbitrage.md, data/mergerarb/prices_summary.json, data/mergerarb/deals_summary.json, data/mergerarb/evaluation.json (built 14 Dec 2026)"
tags:
  - evergreen
  - merger-arbitrage
---

# A merger-arbitrage break costs about nine completed deals

## Idea

Buying the target of an agreed cash takeover after its first deal filing usually wins, but small. In 636 cash deals from 2016 to 2025 (SEC filings for the deal terms and outcomes, Alpaca daily prices, no filter), 81.5% of the trades made money, and a completed deal returned 2.05% on average. A deal that was terminated lost 17.8% on average, and the worst lost 94.9% (Spirit Airlines: its termination filing was not detected, so the back-test held it to its delisting; the rule would have sold earlier). One break wiped out about 8.7 completed deals. Stock deals hedged with a short acquirer leg looked the same: +1.26% per completed deal, -12.2% per break, 9.7 to 1.

The SEC dataset of 3,293 deals since 2008 puts the break rate at 5.9% of resolved deals; in the price sample, with the time stop counted as a break when it lost, it was 10.0%. With wins that small and that rate of breaks, the edge is thin even before costs.

Put through the evidence pipeline with 1% of equity at risk per deal (the locked per-order limit), the best cash rule chosen on 2016-2020 earned 2.7% a year from 2016 to Nov 2025, about the T-bill rate plus a little, against 15.1% for SPY. In the 2023-2025 holdout it made 12.6% in total against SPY's 82.8%, with a Sharpe ratio over T-bills of -0.26. See [[Merger Arbitrage]].

## Why it matters

Merger arbitrage is "picking up nickels": the win rate makes it look safe, the payoff is like selling insurance, and the losses come in clusters (market falls, regulators). Under the accounts' risk limits each position must be small enough that a break costs 1%, which leaves most of the money in T-bills. Judge a merger-arbitrage idea by its break losses and its return on the whole account, never by its win rate.

## Related

- [[A rule picked from many tests will do worse live]]
- [[A small sample cannot tell skill from luck]]
- [[02 - Risk Limits]]
