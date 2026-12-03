---
categories:
  - "[[Evolution]]"
updated: "2026-12-03"
tags:
  - "evolution"
  - "dashboard"
  - "audit"
---

# 10 - Robustness

The same engine, rules and prices, run again with a different random starting population and at ten times the size. A finding that shows up in only one run is luck of that run, not a property of the markets or the rules.

| Measure | Main run (seed 7) | Second seed (seed 11) | 100,000 bots (seed 100) |
|---|---|---|---|
| Engine version | 33 species, after-tax book (3 Dec 2026) | 33 species, after-tax book (3 Dec 2026) | earlier version: 27 species, no taxes, no walk-forward ranking |
| Best 3 families, walk-forward (before tax) | Technology specialists, Live long-term rule (CORE) on proxy funds, Momentum traders | Live long-term rule (CORE) on proxy funds, Technology specialists, Growth investors | not ranked in this version |
| Best 3 families, walk-forward (after tax) | Technology specialists, Live long-term rule (CORE) on proxy funds, Growth investors | Technology specialists, Semiconductor specialists, Live long-term rule (CORE) on proxy funds | not ranked in this version |
| Bots at the start | 10,000 | 10,000 | 100,000 |
| Bots ever created | 16,313 | 16,298 | 112,134 |
| Alive / dead | 13,458 / 2,855 | 13,526 / 2,772 | 89,034 / 23,100 |
| Survival | 82% | 83% | 79% |
| Generations | 10 | 10 | 9 |
| Significant before counting all tries (Benjamini-Hochberg) | 2,338 of 14,688 | 2,300 of 14,703 | 25,861 of 97,428 |
| Passed the deflated Sharpe bar (95%) | 0 (best 68%) | 0 (best 72%) | 0 (best 66%) |
| Watchlist (20 best, chosen before 2017): before 2017 | +11.6% | +11.3% | +12.8% |
| Watchlist: 2017 to 2026 | +5.6% | +4.4% | +5.3% |
| S&P 500 fund, 2017 to 2026 | +14.4% | +14.4% | +14.4% |
| Watchlist bots that beat it | 2 of 20 | 0 of 20 | 0 of 20 |
| Diversified 10: Sharpe before → after | 1.22 → 0.47 | 1.25 → 0.44 | 1.39 → 0.45 |
| Score predicted the next 2 years | 12 of 13 windows (failed 2001-2003) | 12 of 13 windows (failed 2001-2003) | 11 of 13 windows (failed 2001-2003, 2007-2009) |
| Parent-child return correlation | 0.69 | 0.70 | 0.83 |
| Mutated children that beat their parent | 10%-35% | 10%-36% | 5%-30% |
| Hybrids that beat their first parent | 28% | 26% | 22% |
| Most profitable species | Semiconductor specialists, Growth investors, Technology specialists | Semiconductor specialists, Technology specialists, Momentum traders | Semiconductor specialists, Growth investors, Technology specialists |
| Random traders significant before / after correction | 32% / 0% | 34% / 0% | 33% / 0% |
| Best deflated Sharpe: bots / random traders | 68% / 27% | 72% / 28% | 66% / 20% |
| Deaths where costs, not markets, were the problem | 2,547 of 2,855 | 2,461 of 2,772 | 20,165 of 23,100 |
| Simulation time / peak memory | 633 s / 0.58 GB | 642 s / 0.58 GB | 1,782 s / 2.71 GB |
| Bot-days simulated | 114,497,849 | 114,595,223 | 785,347,421 |

The 100,000-bot column is the earlier engine (27 species, 2 Dec 2026): it has no RSI, stochastic, MACD, Rip Van Winkle, tax-loss harvester or live-CORE species, no after-tax book and no walk-forward family ranking, so it cannot confirm or contradict the picks. The two 10,000-bot runs use the current engine.

Set-up differences: the two 10,000-bot runs could grow to 15,000 bots alive; the 100,000-bot run started at its cap of 100,000, so new bots only replaced dead ones and up to 10,000 were born per census. Its random-trader control group (20,000 traders) was run afterwards as a separate step.

Only the main run feeds the other dashboards and the bot notes. The extra runs stay in `evolution/runs/<seed>/` (not committed).

Related: [[06 - False Intelligence Audit]] · [[05 - Research Findings]] · [[00 - Survival Dashboard]]
