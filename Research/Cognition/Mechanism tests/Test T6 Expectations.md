---
categories:
  - "[[Research]]"
type: mechanism test
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "T6"
spec_hash: "344b8af1cd9e5d36"
tags:
  - type/research
  - domain/quantitative
---

# Test T6 Expectations

> [!info] Registered before it ran: the specification below (hash `344b8af1cd9e5d36`) was committed to git first and recorded in the registry at 2026-12-07T18:20:26+00:00 UTC. Fundamentals only, S&P 500 members today (survivorship), first-filed 10-K values.

## Specification

- **name:** Expectations: how many companies with strong reported growth saw their shares fall over the last year?
- **premise:** strong results can still disappoint when expectations were higher
- **sample:** S&P 500 members with net income and operating cash flow both up at least 15% in the latest fiscal year, and a 252-day return in state/titan/stock_stats.json
- **measure:** share with a negative 252-day return; median earnings-yield percentile in sector (TITAN valuation) of fallers vs risers
- **support:** descriptive only: cannot support or falsify the mechanism without pre-event expectations (consensus estimates), which no allowed source holds
- **falsify:** descriptive only

## Results (every run on record)

| When (UTC) | Verdict | Result |
|---|---|---|
| 2026-12-07T18:20:26+00:00 | DESCRIPTIVE ONLY | {"n": 85, "fell": 22, "share_fell": 0.2588, "fallers_median_ey_pct_in_sector": 0.683, "risers_median_ey_pct_in_sector": 0.346} |

## Hypotheses that depend on it

- [[H71-0007 Strong results can still disappoint when expectations were higher]] (EVIDENCE INCOMPLETE)

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[A small sample cannot tell skill from luck]]
- [[Every trading idea is logged before it is tested]]
