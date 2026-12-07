---
categories:
  - "[[Research]]"
type: mechanism test
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "T2"
spec_hash: "c8b34ac11bd792da"
tags:
  - type/research
  - domain/quantitative
---

# Test T2 Financing structure

> [!info] Registered before it ran: the specification below (hash `c8b34ac11bd792da`) was committed to git first and recorded in the registry at 2026-12-07T18:20:25+00:00 UTC. Fundamentals only, S&P 500 members today (survivorship), first-filed 10-K values.

## Specification

- **name:** Financing structure: did companies with more short-term debt see faster interest-expense growth when rates rose (fiscal 2021 to 2023)?
- **premise:** companies differ in rate sensitivity because of how their debt is financed; short-term and maturing debt reprices first
- **sample:** non-financial companies with interest expense (or interest paid) and debt reported for fiscal years ending in 2021 and 2023, interest of at least $10m in 2021
- **measure:** Spearman rank correlation between the 2021 short-term debt share (current portion + short-term borrowings over total debt) and interest growth 2021 to 2023; median growth by tercile of share
- **support:** rank correlation above 0.10 AND top-tercile median growth above bottom-tercile median growth
- **falsify:** rank correlation at or below 0

## Results (every run on record)

| When (UTC) | Verdict | Result |
|---|---|---|
| 2026-12-07T18:20:25+00:00 | NOT SUPPORTED | {"n": 300, "spearman": 0.0424, "bottom_tercile_median_growth": 0.1636, "top_tercile_median_growth": 0.3134, "bottom_tercile_max_share": 0.015, "top_tercile_min_share": 0.0942} |

## Hypotheses that depend on it

- [[H71-0002 Short-term and maturing debt decides who pays for a rate rise first]] (EVIDENCE INCOMPLETE)

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[A small sample cannot tell skill from luck]]
- [[Every trading idea is logged before it is tested]]
