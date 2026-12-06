---
categories:
  - "[[Research]]"
tags:
  - domain/accounting
  - type/research
evidence_level: TESTED IN CODE
generated: tools/fb68/lessons.py (fb68-lessons-1)
---

# Lesson - accounting assumptions - zero tags, payout ratios and concept names each broke a calculation

> [!info] Evidence level: **TESTED IN CODE**
> Written into the Brain is not the same as validated. The level says what supports this lesson.

## What went wrong

Flowserve's FB64 case on 2020-06-30 ended INSUFFICIENT EVIDENCE because a revenue tag held zero while another concept held $3.94 billion. FB68's own first drafts made the same class of error and were corrected before publication: a REIT payout ratio against net income instead of FFO, total debt read from one partial concept, ratios on negative equity, and banks' held-to-maturity losses UNAVAILABLE because the CECL-era concept name was missing (found while writing the fixed-income note).

**Failing case(s):** FB64-B-2020-06-30-XLI (FLS)

**Affected companies:** [[Flowserve Corp (FLS)]] · [[Realty Income Corp (O)]] · [[Bank Of America Corp (BAC)]] · [[JPMorgan Chase & Co (JPM)]] · [[Wells Fargo & Company (WFC)]] · [[PNC Financial Services Group, Inc. (PNC)]]

## Corrected implementation

FB68 research layer (`tools/fb68/metrics.py`): a zero is skipped when another concept holds a value; REIT payout removed; total debt takes the largest of three readings; ratios on negative equity or operating losses are SUPPRESSED with the reason; CECL-era HTM concepts added.

## Validation

`tests/test_fb68.py::test_a_zero_revenue_tag_is_not_picked_over_the_real_figure`; FB68 vs BOT 3's tables on 111 cases: 108 agree, 2 differ with the reason found, [] unexplained.

## Open question

The zero-tag rule is not in the engine (BOT 3) or the factor data (BOT 1).

## Related concepts and methods

[[A zero in a revenue tag can hide the real revenue under another concept]] · [[An SEC fact's fiscal-period tag describes the filing, not the figure]] · [[A REIT's earnings are measured as funds from operations, not net income]] · [[Financial data defect registry]]

[[Lessons from FB63 to FB65]]
