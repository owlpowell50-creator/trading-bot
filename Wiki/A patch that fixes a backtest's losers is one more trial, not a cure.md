---
categories:
  - "[[Evergreen]]"
created: 2026-12-12
source: "Research Loop/00 - Research Loop.md, state/loop/experiments.jsonl, state/evidence/registry.jsonl (research loop cycle of 12 Dec 2026)"
tags:
  - evergreen
---

# A patch that fixes a backtest's losers is one more trial, not a cure

## Idea

When a strategy loses, it is tempting to look at the losing trades, find what they share and add a filter that would have avoided them. The filter will almost always improve the same history it was found on. The research loop's first cycle (12 Dec 2026) shows how little that proves. The volatility-managed SPY strategy (Moreira and Muir 2017) lost the 2008 and 2020 crashes; its critic found that the losers were bought below the 200-day average (v2) and then in high volatility (v3). Each patch raised the validation Sharpe (0.20, then 0.27, then 0.77) and cut the worst fall (-32% to -17% to -12.5%). But each version also searched its 20-point parameter grid again, so the family's trial count went 20, 40, 60, and the deflated Sharpe fell (0.81, 0.73, 0.65); on the untouched 2023 to Nov 2025 holdout the Sharpe went down with every patch (1.06, 0.87, 0.71), all below SPY's 1.13. None passed. See [[00 - Research Loop]].

## Why it matters

A self-improving loop that patches losers without counting each patch as a trial will, given enough cycles, always end with something that looks good on the past. Counting every version in the deflation, studying only trades that ended before the holdout, and requiring a pattern to be rarer among the winners (not just common among the losers) is what keeps "improvement" from becoming curve fitting.

## Related

- [[A rule picked from many tests will do worse live]]
- [[A failure pattern counts only if it is rarer among the winners]]
- [[00 - Research Loop]]
