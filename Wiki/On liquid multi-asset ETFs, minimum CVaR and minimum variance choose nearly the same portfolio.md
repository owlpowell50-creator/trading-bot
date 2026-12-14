---
categories:
  - "[[Evergreen]]"
created: 2026-12-14
source: "tools/tailrisk protocol TRP-1, run of 14 Dec 2026 (state/tailrisk/latest.json, note [[Tail-Risk Portfolio]])"
tags:
  - evergreen
---

# On liquid multi-asset ETFs, minimum CVaR and minimum variance choose nearly the same portfolio

## Idea

Out of sample from Aug 2010 to 28 Nov 2025 (monthly rebalance, 3-year look-back, seven ETFs, long only, 80% cap, 10 bp costs), the minimum-CVaR portfolio lost 0.80% on an average worst-5% day and the minimum-variance portfolio 0.79%. The 95% interval of the gap, -0.002% to +0.020% a day, includes zero. Both held 64% to 80% in IEF (on average 75% and 76% over 197 rebalances), and both fell about 16.5% to 16.8% in 2022, when stocks and bonds fell together. Minimum CVaR also traded twice as much (0.48 vs 0.25 turnover a year).

## Why it matters

Swapping the risk measure doesn't protect a portfolio from a tail its look-back window never saw. With three years of daily data on diversified ETFs, the worst 5% of days are about 38 scenarios, and they are mostly the same days that drive the variance. Real gains in tail protection need different assets or a different horizon, not a new optimiser. Look at the drawdown when the bond-stock correlation turns, not only at CVaR.

## Related

- [[A small sample cannot tell skill from luck]]
- [[A kill switch belongs in code, not in a prompt]]
- [[Tail-Risk Portfolio]]
