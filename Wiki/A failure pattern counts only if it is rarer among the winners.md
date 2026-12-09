---
categories:
  - "[[Evergreen]]"
created: 2026-12-09
source: "state/autopsy/result.json (tools/autopsy, day trader's ORB replay 2025-12-09 to 2026-12-08, 497 trades), run 9 Dec 2026"
tags:
  - evergreen
---

# A failure pattern counts only if it is rarer among the winners

## Idea

Looking only at the losing trades makes almost any feature look like a cause. In the autopsy of the day trader's one-year replay (9 Dec 2026, 497 trades, 258 losers), 55% of the losers were entered against SPY's 50-day trend, 52% came after a losing day and 50% in high volatility. Read on their own, those are three "failure patterns" to patch. But 46%, 58% and 48% of the winners carried the same tags, and after a correction for the eight tags tried, none separated losers from winners (smallest Holm-adjusted p = 0.80). A tag is a failure pattern only when trades carrying it do worse than trades without it, by more than chance, on trades that were not used to find it.

## Why it matters

A self-improving loop that patches every pattern it finds among the losers fits noise: each patch removes some losers and about as many winners, and the rule gets more complex without getting better. Comparing with the winners, correcting for the number of tags, and confirming on forward data stops the loop from "learning" things that are not there. The failure log (`python -m tools.autopsy query`) keeps every autopsy so the next idea can be checked against it before any code is written.

## Related

- [[27 - Trade Autopsy]]
- [[A rule picked from many tests will do worse live]]
- [[A small sample cannot tell skill from luck]]
- [[Every trading idea is logged before it is tested]]
