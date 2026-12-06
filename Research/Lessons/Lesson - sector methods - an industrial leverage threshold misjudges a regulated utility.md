---
categories:
  - "[[Research]]"
tags:
  - domain/credit
  - type/research
evidence_level: MEASURED
generated: tools/fb68/lessons.py (fb68-lessons-1)
---

# Lesson - sector methods - an industrial leverage threshold misjudges a regulated utility

> [!info] Evidence level: **MEASURED**
> Written into the Brain is not the same as validated. The level says what supports this lesson.

## What went wrong

In FB64, 7 of 9 utility cases carried a HIGH 'Leverage' challenge from the same net debt / EBITDA threshold used for industrial companies. Utilities size debt against a regulated rate base with allowed returns, so their normal leverage sits above an industrial company's.

**Failing case(s):** FB64-A-2017-03-31-XLU (AEP); FB64-B-2021-12-31-XLU (SO); the other utility cases in [[Research verdicts for the FB64 decisions]]

**Affected companies:** [[American Electric Power Co Inc (AEP)]] · [[Southern Co (SO)]] · [[Duke Energy CORP (DUK)]] · [[Dominion Energy, Inc (D)]] · [[NextEra Energy Inc (NEE)]]

## Corrected implementation

FB68 research layer: the router's UTILITY profile compares utilities with utility peer medians and avoids industrial leverage tests (`tools/fb68/router.py`). The engine's threshold (BOT 3 `tools/fb631/strategy`) is unchanged.

## Validation

`tests/test_fb68.py::test_sector_profiles_follow_the_registered_sic`; [[Demo 2 - Utility leverage against the right peers (Southern Co)]] computes Southern Co against utility medians. No test shows a sector threshold would have improved decisions.

## Open question

Changing the engine's threshold changes gate G7 outcomes, which is a decision-rule change: it needs BOT 3, a pre-registered test on untouched data and the owner.

## Related concepts and methods

[[Utility leverage is judged against the rate base and cash flow, not against industrial companies]] · [[Demo 2 - Utility leverage against the right peers (Southern Co)]] · [[Utilities sector research]]

[[Lessons from FB63 to FB65]]
