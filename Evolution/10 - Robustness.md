---
categories:
  - "[[Evolution]]"
updated: "2026-12-02"
tags:
  - "evolution"
  - "dashboard"
  - "audit"
---

# 10 - Robustness

The same engine, rules and prices, run again with a different random starting population and at ten times the size. A finding that shows up in only one run is luck of that run, not a property of the markets or the rules.

| Measure | Main run (seed 7) | Second seed (seed 11) | 100,000 bots (seed 100) |
|---|---|---|---|
| Bots at the start | 10,000 | 10,000 | 100,000 |
| Bots ever created | 16,391 | 16,353 | 112,134 |
| Alive / dead | 13,619 / 2,772 | 13,586 / 2,767 | 89,034 / 23,100 |
| Survival | 83% | 83% | 79% |
| Generations | 10 | 10 | 9 |
| Significant before counting all tries (Benjamini-Hochberg) | 2,700 of 14,735 | 2,688 of 14,687 | 25,861 of 97,428 |
| Passed the deflated Sharpe bar (95%) | 0 (best 75%) | 0 (best 68%) | 0 (best 66%) |
| Watchlist (20 best, chosen before 2017): before 2017 | +12.2% | +11.9% | +12.8% |
| Watchlist: 2017 to 2026 | +6.5% | +6.7% | +5.3% |
| S&P 500 fund, 2017 to 2026 | +14.4% | +14.4% | +14.4% |
| Watchlist bots that beat it | 1 of 20 | 1 of 20 | 0 of 20 |
| Diversified 10: Sharpe before → after | 1.32 → 0.52 | 1.18 → 0.59 | 1.39 → 0.45 |
| Score predicted the next 2 years | 11 of 13 windows (failed 2001-2003, 2007-2009) | 11 of 13 windows (failed 2001-2003, 2007-2009) | 11 of 13 windows (failed 2001-2003, 2007-2009) |
| Parent-child return correlation | 0.69 | 0.69 | 0.83 |
| Mutated children that beat their parent | 16%-38% | 16%-36% | 5%-30% |
| Hybrids that beat their first parent | 27% | 30% | 22% |
| Most profitable species | Semiconductor specialists, Technology specialists, Growth investors | Semiconductor specialists, Technology specialists, Growth investors | Semiconductor specialists, Growth investors, Technology specialists |
| Random traders significant before / after correction | 32% / 0% | 34% / 0% | 33% / 0% |
| Best deflated Sharpe: bots / random traders | 75% / 27% | 68% / 28% | 66% / 20% |
| Deaths where costs, not markets, were the problem | 2,434 of 2,772 | 2,451 of 2,767 | 20,165 of 23,100 |
| Simulation time / peak memory | 478 s / 0.54 GB | 431 s / 0.52 GB | 1,782 s / 2.71 GB |
| Bot-days simulated | 114,785,270 | 114,661,464 | 785,347,421 |

Set-up differences: the two 10,000-bot runs could grow to 15,000 bots alive; the 100,000-bot run started at its cap of 100,000, so new bots only replaced dead ones and up to 10,000 were born per census. Its random-trader control group (20,000 traders) was run afterwards as a separate step.

Only the main run feeds the other dashboards and the bot notes. The extra runs stay in `evolution/runs/<seed>/` (not committed).

Related: [[06 - False Intelligence Audit]] · [[05 - Research Findings]] · [[00 - Survival Dashboard]]
