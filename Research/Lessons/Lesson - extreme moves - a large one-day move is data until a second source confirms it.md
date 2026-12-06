---
categories:
  - "[[Research]]"
tags:
  - domain/trading
  - type/research
evidence_level: MEASURED
generated: tools/fb68/lessons.py (fb68-lessons-1)
---

# Lesson - extreme moves - a large one-day move is data until a second source confirms it

> [!info] Evidence level: **MEASURED**
> Written into the Brain is not the same as validated. The level says what supports this lesson.

## What went wrong

The FB46 risk officer vetoed 2 FB64 candidate orders because a large move stayed UNRESOLVED (Howmet on 2020-03-24; GameStop in January-February 2021). Treating a real move as an error, or an error as a move, both corrupt the research.

**Failing case(s):** FB64-B-2020-06-30-XLB (HWM); FB64-B-2021-06-30-XLY (GME)

**Affected companies:** [[Howmet Aerospace Inc. (HWM)]] · [[GameStop Corp. (GME)]]

## Corrected implementation

BOT 3 `tools/fb631/pricecheck.py`: a nine-stage check (bar integrity, corporate actions, second source, volume, reversal, stale catch-up, halt, disclosure, market and sector); validation cases in `data/fb631/pricecheck_validation.json`.

## Validation

The FB63.1 validation file classifies known moves (for example NuScale's +40% on 2024-10-16 as a CONFIRMED MARKET MOVE). The two FB64 moves stayed UNRESOLVED; no second source was available to the run.

## Open question

Price-jump validation for pre-2021 dates needs a second licensed source; BOT 1 owns price data.

## Related concepts and methods

[[A big one-day move confirmed by a second source is news, not a data error]] · [[Research verdicts for the FB64 decisions]]

[[Lessons from FB63 to FB65]]
