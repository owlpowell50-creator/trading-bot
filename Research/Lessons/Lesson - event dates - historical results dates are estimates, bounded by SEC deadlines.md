---
categories:
  - "[[Research]]"
tags:
  - domain/equities
  - type/research
evidence_level: MEASURED
generated: tools/fb68/lessons.py (fb68-lessons-1)
---

# Lesson - event dates - historical results dates are estimates, bounded by SEC deadlines

> [!info] Evidence level: **MEASURED**
> Written into the Brain is not the same as validated. The level says what supports this lesson.

## What went wrong

No free historical source records announced report dates, so every historical decision sees an estimated date. FB63.1 measured the estimate (data/fb631/strategy/event_windows.json, development data 2017-2021 only (20,301 stock-quarters): the estimate's median error is 1 day (82% within 7 days). A 15% stop gapped through on the results sess). FB64: cohort A 13/15 within 14 days, cohort B 57/63; median error 1.0 day.

**Failing case(s):** FB65 class REPORT_DATE_MISS (`state/fb64/improve.json`)

**Affected companies:** none (process lesson)

## Corrected implementation

FB68 method note: a 10-Q is due 40 or 45 days after quarter end and a 10-K 60, 75 or 90 days after year end by filer status, which caps any estimate. Not implemented in BOT 3's events module.

## Validation

None for the cap; the error rates above are measurements of the current estimator.

## Open question

Cap the estimate at the filing deadline in `tools/fb631/events.py` (BOT 3) and measure on untouched cases.

## Related concepts and methods

[[SEC filing deadlines bound every earnings-date estimate]] · [[A results-date window does not protect a year-long position]] · [[Beating its own guidance is not a surprise to the market]]

[[Lessons from FB63 to FB65]]
