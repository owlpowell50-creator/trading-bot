---
categories:
  - "[[Evergreen]]"
created: 2026-12-06
source: "state/fb68/data_defects.json (STALE_REVENUE, Equity Residential CIK 906107); data/fb68/sec/CIK0000906107.json.gz (SEC companyfacts)"
tags:
  - evergreen
---

# A landlord's revenue moved to a lease-income tag in 2019

## Idea

After the lease accounting standard ASC 842 took effect in 2019, many real estate companies began tagging their rental revenue as
`us-gaap:OperatingLeaseLeaseIncome` instead of a revenue concept. The Brain's shared revenue map does not hold that concept, so for
Equity Residential (now filing as Vivmark Residential) the newest revenue it can find is fiscal 2019, while net income is filed through
2025. The registry classifies this as STALE_REVENUE with the lease-income concept as the candidate fix.

## Why it matters

Any revenue-based screen, growth rate or margin for such a REIT silently uses a six-year-old figure. It also shows why the decision engine's
exclusion of REITs was sound: its inputs could not even see their revenue. REITs are measured on funds from operations, which the FB68
engine computes from net income, real estate depreciation and gains on sale.

## Related

- [[A REIT's earnings are measured as funds from operations, not net income]]
- [[A revenue concept the shared map does not know makes the latest year look years old]]
- [[Financial data defect registry]]
