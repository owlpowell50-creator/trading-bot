---
categories:
  - "[[Evergreen]]"
created: 2026-12-02
source: "tools/orb_research.py try_to_kill(), 17 - Day Trader Research.md"
tags:
  - evergreen
---

# A rule must survive the try-to-kill-it tests before it trades

## Idea

Three breaker tests, and failing any one of them makes the idea dead: (1) the last 30% of the history judged on its own; (2) the same period at double trading costs; (3) the worst years in the data (2020 and 2022 for intraday data, 2008 for daily data). The live day-trading rule survived: from 22 Aug 2023, 710 trades at +0.147R; at double costs +0.092R; in 2020 -0.010R (-2.2R in total) and in 2022 +0.142R, both at double costs.

## Why it matters

A rule that only works with cheap fills or in calm years will fail the first time conditions change. The tests are written in code so they cannot be skipped. One honest caveat: the live rule was chosen with all of this history in view, so these tests check robustness; the real sealed test is the live paper period since 30 Nov 2026.

## Related

- [[H-006]]
- [[A rule picked from many tests will do worse live]]
- [[A small sample cannot tell skill from luck]]
- [[17 - Day Trader Research]]
