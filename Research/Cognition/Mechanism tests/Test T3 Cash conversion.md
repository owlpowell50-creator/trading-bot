---
categories:
  - "[[Research]]"
type: mechanism test
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "T3"
spec_hash: "9a822f45443924ae"
tags:
  - type/research
  - domain/quantitative
---

# Test T3 Cash conversion

> [!info] Registered before it ran: the specification below (hash `9a822f45443924ae`) was committed to git first and recorded in the registry at 2026-12-07T18:20:25+00:00 UTC. Fundamentals only, S&P 500 members today (survivorship), first-filed 10-K values.

## Specification

- **name:** Cash conversion: do earnings built on accruals (net income well above operating cash flow) grow less the next year?
- **premise:** operating cash flow carries information that earnings growth misses; accrual-heavy earnings tend to reverse
- **sample:** non-financial company-years from fiscal 2011 with total assets of at least $1bn and the next fiscal year reported
- **measure:** accruals = (net income - operating cash flow) / total assets; next-year change in net income / total assets, by accrual quintile
- **support:** median next-year change in the highest-accrual quintile below that of the lowest-accrual quintile
- **falsify:** median next-year change in the highest-accrual quintile at or above the lowest quintile's
- **prior_art:** Sloan (1996), The Accounting Review, 'Do stock prices fully reflect information in accruals and cash flows about future earnings?': a replication on recent data, not an original idea

## Results (every run on record)

| When (UTC) | Verdict | Result |
|---|---|---|
| 2026-12-07T18:20:25+00:00 | SUPPORTED | {"n": 4919, "companies": 390, "low_accrual_median_next_change": 0.0275, "high_accrual_median_next_change": -0.0018, "low_quintile_max_accrual": -0.076, "high_quintile_min_accrual": -0.016} |

## Hypotheses that depend on it

- [[H71-0005 Earnings far above operating cash flow tend to fade the next year]] (READY FOR FORMAL TESTING)

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[A small sample cannot tell skill from luck]]
- [[Every trading idea is logged before it is tested]]
