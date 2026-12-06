---
categories:
  - "[[Research]]"
tags:
  - domain/methods
  - type/research
evidence_level: VALIDATED ON UNTOUCHED
generated: tools/fb68/lessons.py (fb68-lessons-1)
---

# Lesson - audit discrepancies - two auditors disagreed because the seal order was not provable

> [!info] Evidence level: **VALIDATED ON UNTOUCHED**
> Written into the Brain is not the same as validated. The level says what supports this lesson.

## What went wrong

In FB64 cohort A, BOT 3's audit rated 0/15 cases good and BOT 2's passed 14/15; they agreed on 1/15. The cause was process, not research: git did not show each decision committed before its outcome (BOT 3's check A4).

**Failing case(s):** FB64 cohort A (FB65 class SEAL_ORDER_NOT_PROVEN)

**Affected companies:** none (process lesson)

## Corrected implementation

FB64 amendment 2: each decision is committed on its own before the outcome is computed; recorded in `data/fb64/amendments.json` before cohort B ran.

## Validation

Cohort B, run after the amendment: auditors agree 63/63, process score 1.0. FB68 also reconciled the reported FB64 figures against a recount (`expansion_checkpoint_68.json`, `baseline.reported_vs_found`).

## Open question

BOT 3's external review of FB64 (message M-0085) has not been answered.

## Related concepts and methods

[[A one-job pipeline must still commit each seal on its own]] · [[A checkpoint must be saved after the step it records]] · [[00 - Financial Brain 64.0 100-Decision Challenge]]

[[Lessons from FB63 to FB65]]
