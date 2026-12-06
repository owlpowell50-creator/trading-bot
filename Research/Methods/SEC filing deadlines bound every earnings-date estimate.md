---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/methods
  - method
sources:
  - https://www.sec.gov/answers/form10q.htm
  - state/fb64/report.json
---

# SEC filing deadlines bound every earnings-date estimate
## Idea

A company's next results date is not known until it announces it, but it is bounded: a 10-K is due 60, 75 or 90 days
after the fiscal year end (large accelerated, accelerated, non-accelerated filers) and a 10-Q 40 or 45 days after the
quarter end. A late filer can file Form 12b-25 (NT 10-K or NT 10-Q) within one business day of the due date and gains 15
calendar days for a 10-K or 5 for a 10-Q. An NT filing is itself news: it usually signals an accounting or audit problem.

So a historical estimate of the next report date has a hard upper bound in the rules, and a point-in-time test may use
only what was announced before the decision. A confirmed date announced after the decision must not be used to make an
old estimate look right.

## Evidence from the Brain's data (FB64, estimates sealed before the outcome, checked against EDGAR afterwards)

| Cohort | Cases checked | Median miss (days) | Within 7 days | Within 14 days | Worst miss (days) |
|---|---|---|---|---|---|
| A | 15 | 1.0 | 12 | 13 | 20 |
| B | 63 | 1.0 | 52 | 57 | 160 |

The method (same quarter last year + 364 days) is accurate for regular filers. The worst miss, 160 days for
FB64-B-2018-12-31-XLP, was an estimate of 7 August 2019 for a company whose latest filing deadline in the same record was
31 March 2019: the estimator skipped a quarter. A cap at the filing deadline would have caught it; that is recorded for BOT 3
(`tools/fb631/events.py`), not changed here.

## Sources

- SEC, Form 10-Q and 10-K deadlines: https://www.sec.gov/answers/form10q.htm
- PwC Viewpoint, Form 12b-25 extension periods (15 calendar days for 10-K, 5 for 10-Q)
- FB64 earnings checks: `data/fb64/cases/*/results/earnings_check.json`, `state/fb64/report.json`

## Related

[[00 - Financial Brain 64.0 100-Decision Challenge]] · [[A ticker is an identity only on a date]]
