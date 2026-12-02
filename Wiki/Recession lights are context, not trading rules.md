---
categories:
  - "[[Evergreen]]"
created: 2026-12-02
source: "tools/macro.py, state/macro.json"
tags:
  - evergreen
---

# Recession lights are context, not trading rules

## Idea

The home page watches five recession lights from FRED, fetched by a GitHub job every weekday: the yield curve (10-year minus 3-month), the Sahm rule, jobless claims against a year ago, the high-yield credit spread, and the Chicago Fed's financial conditions index (NFCI). In the data fetched on 2 Dec 2026, 0 of 5 were on: curve +0.61 points, Sahm 0.00, claims 189,000 (13% below a year ago), high-yield spread 3.60 points, NFCI -0.44. No trading rule uses them, and a filter built on rising rates was killed ([[H-019]]).

## Why it matters

Macro signals are slow and often early. They explain what the market is doing but have not timed it in our tests. They stay as context for the research desk until a rule that uses them passes the breaker tests.

## Related

- [[Macro and crash filters have not beaten the plain momentum rule]]
- [[Research runs as four independent angles, one of them a skeptic]]
