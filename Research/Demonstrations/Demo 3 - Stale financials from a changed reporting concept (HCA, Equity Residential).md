---
categories:
  - "[[Research]]"
type: demonstration
generated: tools/fb68/demos.py
tags:
  - type/case-study
---

# Demo 3 - Stale financials from a changed reporting concept (HCA, Equity Residential)

**Question.** Which companies' financial statements are stale because of a changed SEC reporting concept?

**Method chosen by the router:** registry

**Notes the retriever returned:** [[Financial data defect registry]] · [[A revenue concept the shared map does not know makes the latest year look years old]] · [[Lesson - stale concepts - a revenue concept missing from the map makes current statements look years old]] · [[Lessons from FB63 to FB65]] · [[A SPAC merger is a reverse recapitalisation: the target becomes the company and its history]]

## Result

| Company | Snapshot | Finding | Concept the shared map lacks |
|---|---|---|---|
| HCA | FB64-A-2017-03-31-XLV | newest revenue on the map ends 2014-12-31; net income is filed through 2016-12-31, and the newer year's revenu | us-gaap:HealthCareOrganizationPatientServiceRevenue |
| EQR | FB68 | newest revenue on the map ends 2019-12-31; net income is filed through 2025-12-31, and the newer year's revenu | us-gaap:OperatingLeaseLeaseIncome |

## Independent check

HCA FY2016 revenue: reference calculator $41.49bn, FB68 engine $41.49bn from `HealthCareOrganizationPatientServiceRevenueLessProvisionForBadDebts` 0001193125-17-052253: PASS

## Before and after

before: BOT 3's sealed 2017 table for HCA ended at FY2014 (revenue $36.92bn); after: the registry finds the gap in every snapshot and the FB68 engine reads FY2016 revenue of $41.49bn; the sealed decision is unchanged

## Evidence still missing

the fix belongs in the shared concept map (BOT 3 / BOT 1)

## Related

[[00 - Financial Brain 68.0 Vault Intelligence Command Center]] · [[Why FB64 approved no investments]]
