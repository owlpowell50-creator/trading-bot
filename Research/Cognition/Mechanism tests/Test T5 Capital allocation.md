---
categories:
  - "[[Research]]"
type: mechanism test
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "T5"
spec_hash: "e2962f1e9485f297"
tags:
  - type/research
  - domain/quantitative
---

# Test T5 Capital allocation

> [!info] Registered before it ran: the specification below (hash `e2962f1e9485f297`) was committed to git first and recorded in the registry at 2026-12-07T18:20:25+00:00 UTC. Fundamentals only, S&P 500 members today (survivorship), first-filed 10-K values.

## Specification

- **name:** Capital allocation: do companies that spend more than half their operating cash flow on acquisitions see lower returns on assets two years later than their sector?
- **premise:** large acquisitions are often paid at prices that lower returns; a change in capital allocation signals a change in future returns
- **sample:** non-financial company-years from fiscal 2011 with operating cash flow above 0, total assets of at least $1bn and fiscal year t+2 reported
- **measure:** change in return on assets (net income / total assets) from t to t+2 minus the same-sector median change; acquirers (acquisitions > 50% of operating cash flow in t) vs the rest
- **support:** acquirers' median excess change below the rest's AND below 0
- **falsify:** acquirers' median excess change at or above the rest's

## Results (every run on record)

| When (UTC) | Verdict | Result |
|---|---|---|
| 2026-12-07T18:20:25+00:00 | FALSIFIED | {"n_acquirers": 542, "n_rest": 3848, "acquirers_median_excess_roa_change": 0.001, "rest_median_excess_roa_change": 0.0, "acquirers_share_below_sector": 0.4649} |

## Hypotheses that depend on it

- [[H71-0004 Companies that spend most of their cash flow on acquisitions earn lower returns afterwards]] (FALSIFIED)

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[A small sample cannot tell skill from luck]]
- [[Every trading idea is logged before it is tested]]
