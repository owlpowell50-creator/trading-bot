---
categories:
  - "[[Evergreen]]"
created: 2026-12-06
source: "Financial Brain 69.1 state/fb691/quality.json (6 Dec 2026); data/fb64/cases/FB64-A-2017-03-31-XLV (FB64 cohort A pilot, 6 Dec 2026): decision fundamental table, snapshot sec_companyfacts.json.gz, BOT 2 audit S3 in state/fb64/audit_independent.json; SEC EDGAR companyfacts for HCA (CIK 860730)"
tags:
  - evergreen
---

# A revenue concept the shared map does not know makes the latest year look years old

## Idea

The Brain reads annual revenue from SEC companyfacts through a fixed list of us-gaap concepts (`tools/fb631/pitfund.LABELS`, the same list as `tools/factor_data.py` FLOW). When a company moves its revenue to a concept that is not on the list, the newest year the engine can find is the last year filed under the old concept. Nothing fails: the table simply ends early.

HCA tagged revenue as `SalesRevenueServicesNet` through fiscal 2014, then as `HealthCareOrganizationPatientServiceRevenueLessProvisionForBadDebts` for 2015 and 2016. At the FB64 decision of 31 Mar 2017, the fundamental table's latest year was FY2014, although HCA's FY2016 10-K had been public since February 2017. The engine raised its own "statement staleness" challenge, and BOT 2's independent audit (S3) failed the case because its annual balance sheet was dated 2016-12-31 while the income figures stopped at 2014.

Financial Brain 69.1 repaired this for FB40 in v2.1 without changing the frozen map. A concept outside the list can fill a missing year, but only if it equals the mapped revenue in a year both report. It counts from the day that evidence was public. For HCA, the new concept matched `SalesRevenueServicesNet` for 2013 and 2014 in the FY2015 10-K (public 26 Feb 2016), so FY2015-FY2017 revenue is used from then on. Two look-alike concepts that did not match were rejected. Across all filers, 100 concepts were verified, 254 rejected and 96 left unverified (no year in both), and 8 were verified and later contradicted (`state/fb691/quality.json`).

## Why it matters

Growth, margins and valuation computed from a table two years old describe a different company, and the decision record looks complete. A staleness test catches it cheaply: a latest fiscal year that ended more than about 15 months before the decision, while a newer annual balance sheet exists, means a concept is missing from the map, not that the company stopped reporting. FB65 counts this as `STALE_FUNDAMENTALS`.

## Related

- [[An SEC fact's fiscal-period tag describes the filing, not the figure]]
- [[A ticker is an identity only on a date]]
- [[00 - Financial Brain 64.0 100-Decision Challenge]]
- [[00 - Financial Brain 69.1 Data Integrity Repair]]
