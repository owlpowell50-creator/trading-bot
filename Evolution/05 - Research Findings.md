---
categories:
  - "[[Evolution]]"
updated: "2026-12-02"
tags:
  - "evolution"
  - "dashboard"
  - "research"
---

# 05 - Research Findings

> [!warning] Simulated money only. These are findings about a simulation on historical prices, not trading advice.

## 1. No bot passed the strict test
At the freeze (2016-12-30), 2,700 of 14,735 bots looked significant after the Benjamini-Hochberg correction. But 16,391 bots had been tried, and once that is counted (deflated Sharpe ratio) the best bot scored 75%, short of the 95% bar. So the strict candidate list is empty. With this many tries, a Sharpe ratio near 1 over 20 years is what the luckiest bots would show anyway.

## 2. The best-looking bots halved in the sealed test
Because no bot passed, a watchlist was fixed before 2017 was looked at: the 20 best-scoring bots that did pass Benjamini-Hochberg. Before 2017 they made +12.2% a year (median). From 2017 to 2026 they made +6.5%: all 20 survived and 20 made money, but only 1 beat simply holding the S&P 500 fund (+14.4% a year). A diversified 10 of them went from a Sharpe of 1.32 to 0.52.

The Monte Carlo on their pre-2017 returns gave a 0% chance of losing money over 10 years. That number is too comfortable: the resampled history cannot contain the decay that selection causes.

## 3. Random traders look skilled without correction
2,000 bots that pick random weights at every rebalance: none died, median Sharpe 0.26, best 0.73. 32% of them were 'significant' at p < 0.05 because owning assets earns the market's return; after correction 0%. The best random trader scored 27% on the deflated Sharpe test against 75% for the best bot: selection found something better than chance, though part of the gap is only that the best of 14,735 bots is drawn from a bigger pool than the best of 2,000. Either way it is not enough to clear the 95% bar.

## 4. Rankings hold in calm markets and break in crashes
A bot's score predicted its next two years in 11 of 13 windows (rank correlation up to 0.66). It failed in 2001-2003 (-0.20), 2007-2009 (-0.04): the windows of the dot-com crash and the financial crisis.

## 5. Expenses kill more bots than markets
All 2,772 deaths were eliminations after two censuses below 60% of starting capital; no bot went fully broke. For 2,434 of them the markets were not the problem: trading costs and operating expenses ate the capital.

## 6. Mutations usually make things worse
Mutated children beat their own parent over the same two years only 16%-38% of the time, depending on the gene. Hybrids beat their first parent 27% of the time. Parent and child returns are strongly linked (correlation 0.69): the population inherits well and improves slowly, mostly by the weak dying.

## 7. The best species are hindsight
The most profitable species (Semiconductor specialists, Technology specialists, Growth investors) bet on the sectors that won from 1995 to 2026. The asset list was chosen today, so this partly measures that choice, not the bots' skill.

## 8. Crash insurance has a price
Short sellers had the best months in crashes and liquidity crises (see [[07 - Market Regimes]]), but their median Sharpe over a whole life was -0.56.

## 9. The same in every run
A second random seed and a run ten times the size gave the same answers: no bot passed the deflated Sharpe bar, the best 20 picked before 2017 roughly halved afterwards and lost to the S&P 500, rankings broke in the same two crashes, and costs killed most of the dead. See [[10 - Robustness]].

## What this means for the trading bots
Nothing here is adopted. The [[Every trading idea is logged before it is tested|hypothesis ledger]] records the watchlist as a dead idea: it lost to the index after costs. Any future candidate would need to pass the deflated Sharpe bar and then the same breaker tests as every other idea.

Related: [[06 - False Intelligence Audit]] · [[A rule picked from many tests will do worse live]] · [[00 - Survival Dashboard]]
