---
categories:
  - "[[Evergreen]]"
created: 2026-12-14
source: "state/regime/study.json (tools/regime/study.py, run 14 Dec 2026); evidence registry protocols f2c4830fecb98429 and 6ff3b5caa465abd1"
tags:
  - evergreen
  - regime
---

# Market regimes forecast volatility, not returns

## Idea

A regime label known at yesterday's close says a lot about how much the market will move tomorrow and little about which way. With the hidden Markov model of [[Market Regimes]] (quarterly refits on past data only), SPY's annual volatility from 2010 to Nov 2025 was 12% after a *calm uptrend* day, 16% after *sideways*, 25% after *volatile* and 83% after the 19 *crash* days. Its return over cash went the other way from what a "risk-off" rule assumes: +6.5% a year after calm days and +45.7% after volatile days in 2010-2020, +9.4% and +16.3% out of sample in 2021 to Nov 2025, because the days after a stress label include the rebounds.

So the switching rules built on the labels failed. Of 78 rules fixed on 2010-2020 (cash in *crash*, size by regime, and one strategy per regime), none beat always-on out of sample after costs and a Holm correction. The HMM's switching portfolio earned 7.3% a year in 2021 to Nov 2025 against 14.7% for SPY; the evidence harness rejected both models' portfolios (14 Dec 2026).

## Why it matters

Sizing down in a bad regime cuts risk, and it also skips the best days. A regime rule has to show it keeps more return than it gives up, after costs and out of sample, before it reaches the version gate. Using a regime to scale volatility is a different, older idea (volatility targeting), and the library's vol-managed strategy already tests it.

## Related

- [[Macro and crash filters have not beaten the plain momentum rule]]
- [[A rule picked from many tests will do worse live]]
- [[A small sample cannot tell skill from luck]]
