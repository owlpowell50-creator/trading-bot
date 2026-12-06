---
categories:
  - "[[Evergreen]]"
created: 2026-12-06
source: "state/fb68/data_defects.json (ZERO_REVENUE_PICKED); data/fb64/cases/FB64-B-2020-06-30-XLI (Flowserve snapshot and sealed decision); SEC companyfacts CIK 30625, accession 0000030625-20-000007"
tags:
  - evergreen
---

# A zero in a revenue tag can hide the real revenue under another concept

## Idea

Flowserve's 10-K filed in February 2020 tagged `us-gaap:Revenues` as 0 for 2017, 2018 and 2019, next to
`RevenueFromContractWithCustomerExcludingAssessedTax` of $3.66bn, $3.83bn and $3.94bn. The Brain's shared concept map takes the first
concept in its priority order that has the year, and `Revenues` is first, so the fundamental table recorded revenue of 0. The CIO's
fundamental view then had no usable revenue, and FB64's 30 June 2020 Flowserve decision came out INSUFFICIENT EVIDENCE.

A zero is a value, so a "first available" rule accepts it. The FB68 engine skips a zero when another revenue concept holds a figure for the
same period, records which concept it used, and the registry lists every such case for review. Across 155 snapshots this happened for
one company, in three years.

## Why it matters

The defect did not crash anything and looked like an ordinary data gap, so it reached a sealed decision in the frozen evaluation. The
decision stays as sealed; a corrected replay would be a separate, labelled evaluation. The lesson is general: a tag being present is not
the same as the figure being present.

## Related

- [[Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income]]
- [[A revenue concept the shared map does not know makes the latest year look years old]]
- [[Financial data defect registry]]
