---
categories:
  - "[[Research]]"
tags:
  - domain/methods
  - type/research
evidence_level: MEASURED
generated: tools/fb68/lessons.py (fb68-lessons-1)
---

# Lesson - rule approximations - rounding, quarter counting and fixed stances distort the CIO's gates

> [!info] Evidence level: **MEASURED**
> Written into the Brain is not the same as validated. The level says what supports this lesson.

## What went wrong

Three approximations in the engine's rules: (1) the stop is rounded after sizing, so 5 FB64 orders came out a few cents over the $500 limit (3 of 32 cohort orders (GAP 2023-03-31 risk $501.32, PR $500.86, FRSH $500.32) and 117 of 12,701 backtest decisions failed the CRO's $500 check; the CI); (2) the 'Quarterly freshness' flag counts 10-Q quarters only and was a false alarm in 11 of 12 FB64 cases where it fired; (3) the news and exposure lines were never SUPPORTIVE in FB64 (news 0, exposure 0), so gate G6's 'two supportive lines' can only be met by fundamental plus technical.

**Failing case(s):** FB64 risk vetoes (`state/fb68/rejections.json`); FB64 quarterly flags (`state/fb68/verdicts.json`)

**Affected companies:** [[Tyson Foods Inc (TSN)]] · [[Keurig Dr Pepper Inc. (KDP)]] · [[Range Resources Corp (RRC)]] · [[SM Energy Co (SM)]] · [[American Airlines Group Inc. (AAL)]]

## Corrected implementation

(1) BOT 3 cio-631.1 sizes from the rounded stop (not merged into main). (2) and (3) are reported to BOT 3; not changed: (3) is a decision-rule question for the owner.

## Validation

None of the three was the decisive gate in any FB64 case (the track-record gate came first); their effect on decisions is therefore unmeasured.

## Open question

Whether G6 should count news or exposure as supportive is a strategy change (FB65 challenger CH-1 tested the related idea and was inconclusive on cohort B).

## Related concepts and methods

[[Research verdicts for the FB64 decisions]] · [[Why FB64 approved no investments]] · [[Position size is set by the risk budget and the distance to the stop, not by conviction]]

[[Lessons from FB63 to FB65]]
