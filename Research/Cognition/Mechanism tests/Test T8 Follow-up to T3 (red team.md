---
categories:
  - "[[Research]]"
type: mechanism test
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "T8"
spec_hash: "811f5c5833ccf1ed"
tags:
  - type/research
  - domain/quantitative
---

# Test T8 Follow-up to T3 (red team

> [!info] Registered before it ran: the specification below (hash `811f5c5833ccf1ed`) was committed to git first and recorded in the registry at 2026-12-07T18:20:26+00:00 UTC. Fundamentals only, S&P 500 members today (survivorship), first-filed 10-K values.

## Specification

- **name:** Follow-up to T3 (red team: mean reversion of profit levels): does the accrual effect survive inside profitability bands?
- **premise:** high accruals predict weaker earnings changes even among companies with the same return on assets
- **sample:** the T3 sample split into return-on-assets terciles
- **measure:** within each tercile, median next-year change in net income / assets for the top accrual quintile minus the bottom quintile
- **support:** the difference is below 0 in all three terciles
- **falsify:** the difference is at or above 0 in two or more terciles

## Results (every run on record)

| When (UTC) | Verdict | Result |
|---|---|---|
| 2026-12-07T18:20:26+00:00 | SUPPORTED | {"n": 4919, "bands_negative": 3} |

## Hypotheses that depend on it

- a follow-up test: see the parent hypothesis

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[A small sample cannot tell skill from luck]]
- [[Every trading idea is logged before it is tested]]
