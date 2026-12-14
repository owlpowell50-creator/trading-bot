---
categories:
  - "[[Evergreen]]"
created: 2026-12-14
source: "Research Loop/Overfitting Check.md, state/loop/overfit.json (overfitting audit of 14 Dec 2026, tools/loop/overfit.py)"
tags:
  - evergreen
---

# A backtest must beat the best rule on random data, not zero

## Idea

A strategy family is a set of rules (every parameter setting of every version). Run the same set on data with no timing information in it, the real days shuffled into a random order or a correlated random walk with each fund's own drift and volatility, and the best of those rules still shows a respectable Sharpe ratio, because long-only funds earn their drift and picking the maximum of many noisy numbers always finds a high one. The real winner has to beat that, not zero. In the overfitting audit of 14 Dec 2026, the loop's 343 rules in 18 tested families reached a best in-sample Sharpe of 1.21 (2007-2020, over cash); the best rule on shuffled data reached 1.06 to 1.23 (p = 0.19) and on random walks up to 1.62 (p = 0.57). Every one of the 18 tested families failed this test (noise p above 0.05), and a test strategy with genuinely persistent moves passes it (tests/test_overfit.py), so the test can tell the two apart. See [[Overfitting Check]].

## Why it matters

A Sharpe of 0.8 against cash sounds like an edge, but if random data gives the best rule 0.7, the timing rule adds nothing that the funds' own drift does not already give. Comparing the winner with the noise winners also shows the cost of searching: the bar the deflated Sharpe sets rises from 0.45 for one try to 1.30 at the repository's 683 tries.

## Related

- [[A rule picked from many tests will do worse live]]
- [[A patch that fixes a backtest's losers is one more trial, not a cure]]
- [[Overfitting Check]]
