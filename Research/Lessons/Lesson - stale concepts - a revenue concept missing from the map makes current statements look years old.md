---
categories:
  - "[[Research]]"
tags:
  - domain/accounting
  - type/research
evidence_level: TESTED IN CODE
generated: tools/fb68/lessons.py (fb68-lessons-1)
---

# Lesson - stale concepts - a revenue concept missing from the map makes current statements look years old

> [!info] Evidence level: **TESTED IN CODE**
> Written into the Brain is not the same as validated. The level says what supports this lesson.

## What went wrong

HCA's FB64 decision on 2017-03-31 saw revenue only to 2014: the company had moved to a patient-service revenue concept the shared map did not list, and the engine raised a HIGH 'Statement staleness' challenge. The FB68 defect registry found 2 stale-revenue and 2 missing-concept findings across 155 snapshots (Equity Residential's lease income is the other).

**Failing case(s):** FB64-A-2017-03-31-XLV (HCA)

**Affected companies:** [[HCA Holdings, Inc. (HCA)]] · [[Vivmark Residential (EQR)]]

## Corrected implementation

FB68 research layer: patient-service and lease-income concepts added to the FB68 concept list (`tools/fb68/metrics.py`). The shared maps (BOT 3 `tools/fb631/pitfund.LABELS`, BOT 1 `tools/factor_data.py`) are not changed by BOT 2.

## Validation

`tests/test_fb68.py::test_defects_found_in_fb64_are_in_the_registry`; the corrected research replay for HCA in [[Research verdicts for the FB64 decisions]] finds revenue to FY2016 from the same snapshot.

## Open question

The concept-map change in the engine and the factor data needs BOT 3 and BOT 1; until then the engine would repeat the HCA staleness challenge.

## Related concepts and methods

[[A revenue concept the shared map does not know makes the latest year look years old]] · [[A landlord's revenue moved to a lease-income tag in 2019]] · [[Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income]] · [[Financial data defect registry]]

[[Lessons from FB63 to FB65]]
