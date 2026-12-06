---
categories:
  - "[[Research]]"
tags:
  - domain/valuation
  - type/research
evidence_level: TESTED IN CODE
generated: tools/fb68/lessons.py (fb68-lessons-1)
---

# Lesson - pre-revenue analysis - a company without revenue needs runway, burn and dilution, not margins

> [!info] Evidence level: **TESTED IN CODE**
> Written into the Brain is not the same as validated. The level says what supports this lesson.

## What went wrong

On 2017-09-29 the FB64 CIO stopped with ZeroDivisionError on Insmed (INSM), which reported no revenue for 2016: a margin was divided by zero revenue. The case has no decision; FB64 counts it as an engine error.

**Failing case(s):** FB64-A-2017-09-29-XLV (INSM)

**Affected companies:** [[INSMED Inc (INSM)]] · [[Moderna, Inc. (MRNA)]] · [[Madrigal Pharmaceuticals, Inc. (MDGL)]]

## Corrected implementation

BOT 3 cio-631.1 (`claude-3/fb631`): zero-revenue guard in the CIO (merged into main). FB68 research layer: the router sends a company whose revenue is zero or under 1% of operating expenses to cash runway, burn and dilution (`tools/fb68/router.py`, `tools/fb68/metrics.py`).

## Validation

`tests/test_fb68.py::test_pre_revenue_margins_are_suppressed_and_runway_computed` and `test_a_company_without_meaningful_revenue_gets_no_margins`; corrected research replay for INSM: runway 1.1 years at the end of 2016 from the same snapshot.

## Open question

The engine fix (cio-631.1) is merged into main; FB64's record stays an error (the original historical decision is never rewritten). Re-deciding the case on cio-631.1 would be a new validation.

## Related concepts and methods

[[A pre-revenue company is analysed by cash runway, burn and dilution, not by margins]] · [[Demo 1 - Pre-revenue biotech without revenue ratios (Insmed 2017)]]

[[Lessons from FB63 to FB65]]
