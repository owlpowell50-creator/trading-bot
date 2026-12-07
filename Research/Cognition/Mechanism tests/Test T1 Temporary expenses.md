---
categories:
  - "[[Research]]"
type: mechanism test
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "T1"
spec_hash: "b9664dce0ab2b4a5"
tags:
  - type/research
  - domain/quantitative
---

# Test T1 Temporary expenses

> [!info] Registered before it ran: the specification below (hash `b9664dce0ab2b4a5`) was committed to git first and recorded in the registry at 2026-12-07T18:20:24+00:00 UTC. Fundamentals only, S&P 500 members today (survivorship), first-filed 10-K values.

## Specification

- **name:** Temporary expenses: do margins recover after a restructuring year, and is the recovery more than the charge going away?
- **premise:** investors who treat restructuring charges as permanent are too pessimistic, because margins recover once the charge stops
- **sample:** non-financial company-years from fiscal 2011 with revenue of at least $1bn and restructuring charges of at least 1.5% of revenue, with the next fiscal year reported
- **measure:** change in operating margin from year t to t+1, minus the median change of same-sector companies without a charge of 1.5% that year; and the same for the margin with the charge added back (underlying)
- **support:** median excess change in reported margin above 0 AND median excess change in underlying margin above 0
- **falsify:** median excess change in underlying margin at or below 0 (any recovery is only the charge disappearing)

## Results (every run on record)

| When (UTC) | Verdict | Result |
|---|---|---|
| 2026-12-07T18:20:24+00:00 | SUPPORTED | {"n": 223, "median_excess_margin_change": 0.0223, "median_excess_underlying_change": 0.0116, "share_reported_up": 0.6726, "share_underlying_up": 0.5919, "median_charge": 0.0228, "companies": 100} |

## Hypotheses that depend on it

- [[H71-0001 Margins recover after a restructuring year by more than the charge itself]] (FALSIFIED)

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[A small sample cannot tell skill from luck]]
- [[Every trading idea is logged before it is tested]]
