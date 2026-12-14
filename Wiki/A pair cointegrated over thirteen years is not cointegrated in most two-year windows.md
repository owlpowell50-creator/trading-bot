---
categories:
  - "[[Evergreen]]"
created: 2026-12-14
source: "Pairs trading study, protocols 3ca1ee85fb272d0d and f4f4effc4d31c7e4 (state/pairs/results.json, 14 Dec 2026)"
tags:
  - evergreen
---

# A pair cointegrated over thirteen years is not cointegrated in most two-year windows

## Idea

Seven of 35 economically linked pairs passed Engle-Granger (p < 0.05) and Johansen (95%) on 2007-2020 together. Re-tested every quarter on the last two years, every one of them drifted in and out: each was retired by the re-test 2 to 5 times and stayed admitted in at most 25 of 70 quarters. Traded on those seven pairs only, the book earned +0.64% a year over cash in 2007-2020 and lost 0.39% and 0.73% a year in the 2021-22 and 2023-25 windows. The book that ignored the long screen and used only the rolling re-test kept about +1% a year in every window, still far below SPY after 840 counted trials.

## Why it matters

A long-sample cointegration test mostly says the two prices ended near where a straight line put them; it does not say the gap closes on a horizon a trade can wait for. Use the long test only as a first filter, re-test on the horizon you trade, and expect most of the economic logic's edge to be eaten by costs and by the pairs that break.

## Related

- [[A rule picked from many tests will do worse live]]
- [[A hit rate means little without its base rate]]
- [[Pairs Trading]]
