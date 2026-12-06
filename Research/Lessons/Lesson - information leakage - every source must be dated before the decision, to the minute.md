---
categories:
  - "[[Research]]"
tags:
  - domain/methods
  - type/research
evidence_level: VALIDATED ON UNTOUCHED
generated: tools/fb68/lessons.py (fb68-lessons-1)
---

# Lesson - information leakage - every source must be dated before the decision, to the minute

> [!info] Evidence level: **VALIDATED ON UNTOUCHED**
> Written into the Brain is not the same as validated. The level says what supports this lesson.

## What went wrong

FB63's first SPAC filter compared filing dates without times, so a 10-K accepted after the close on the decision day counted as known. Recession dates, revised figures and later notes leak the same way.

**Failing case(s):** FB63 25% filter (FB63.1 investigation)

**Affected companies:** [[NUSCALE POWER Corp (SMR)]]

## Corrected implementation

FB63.1 uses EDGAR acceptance times; FB64 seals every decision before its outcome is computed (amendment 2: staged commits); FB68 retrieval warns when a note is dated after a question's cutoff (`tools/fb68/retrieve.py`).

## Validation

FB64's pre-registered protocol held on cohort B, which was not used to build it: 0 look-ahead violations in 63/63 cases, both auditors agreeing on all. FB68 re-checked the 79 records: 0 sourced values filed after their decision time. `tests/test_fb68.py::test_statements_are_point_in_time`.

## Open question

Third-party news before 2026 is unavailable from free licensed sources, so news-based evidence cannot be checked the same way.

## Related concepts and methods

[[A backtest must use the numbers as first filed]] · [[A test period can only be used once]] · [[The yield curve inverted before each recession since 2000, and the date of a recession is known only months later]]

[[Lessons from FB63 to FB65]]
