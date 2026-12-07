---
categories:
  - "[[Research]]"
type: mechanism test
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "T7"
spec_hash: "7b5dcb13673c9831"
tags:
  - type/research
  - domain/quantitative
---

# Test T7 Follow-up to T1 (red team

> [!info] Registered before it ran: the specification below (hash `7b5dcb13673c9831`) was committed to git first and recorded in the registry at 2026-12-07T18:20:24+00:00 UTC. Fundamentals only, S&P 500 members today (survivorship), first-filed 10-K values.

## Specification

- **name:** Follow-up to T1 (red team: mean reversion): do restructuring companies recover more than companies with an equally depressed margin and no charge?
- **premise:** the T1 recovery is more than ordinary mean reversion of a low margin
- **sample:** non-financial company-years from fiscal 2011, revenue of at least $1bn, next year reported, operating margin at least 2 points below the company's own median of the prior five years; split by restructuring charges of at least 1.5% of revenue (treated) or under 0.5% (controls), matched within sector and fiscal year by the size of the shortfall (nearest control)
- **measure:** next-year change in UNDERLYING operating margin (charge added back), treated minus matched control
- **support:** median treated-minus-control difference above 0 with at least 50 matched pairs
- **falsify:** median difference at or below 0 (the recovery is mean reversion, not the end of the charge)

## Results (every run on record)

| When (UTC) | Verdict | Result |
|---|---|---|
| 2026-12-07T18:20:24+00:00 | FALSIFIED | {"pairs": 78, "treated": 81, "median_difference": -0.0105, "share_treated_better": 0.4744, "median_treated_gap": -0.0894, "median_control_gap": -0.0736} |

## Hypotheses that depend on it

- a follow-up test: see the parent hypothesis

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[A small sample cannot tell skill from luck]]
- [[Every trading idea is logged before it is tested]]
