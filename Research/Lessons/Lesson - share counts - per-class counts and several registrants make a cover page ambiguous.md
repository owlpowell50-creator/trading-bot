---
categories:
  - "[[Research]]"
tags:
  - domain/corporate-finance
  - type/research
evidence_level: MEASURED
generated: tools/fb68/lessons.py (fb68-lessons-1)
---

# Lesson - share counts - per-class counts and several registrants make a cover page ambiguous

> [!info] Evidence level: **MEASURED**
> Written into the Brain is not the same as validated. The level says what supports this lesson.

## What went wrong

FB64's share-class reconciliation: 66 reconciled, 11 unresolved, 2 partial. FB63.1's first share module took a subsidiary's count for two utilities (shares.py version 1 took a subsidiary's 1 share for Evergy and Hawaiian Electric Company's count for Hawaiian Electric Industries (17.9m vs 110.3m); five multi-). The FB68 registry lists 14 share-class findings: SEC companyfacts drops the class dimension.

**Failing case(s):** FB64 cases with share classes UNRESOLVED (`state/fb68/rejections.json`); FB63.1 Evergy and Hawaiian Electric (shares.py version 1)

**Affected companies:** [[Alphabet Inc. (GOOGL)]] · [[Meta Platforms, Inc. (META)]] · [[Tyson Foods Inc (TSN)]]

## Corrected implementation

BOT 3 `tools/fb631/shares.py` version 2 (merged in FB63.1). FB68 research layer: share counts from the latest 10-K cover page, consistent with the fiscal-year metrics (`Statements.shares_outstanding(annual=True)`), and a note on weighted vs period-end counts.

## Validation

[[Demo 5 - Weighted-average shares vs period-end shares (JPMorgan, Insmed)]] compares weighted-average and cover-page counts for JPMorgan and Insmed; no test can supply the missing per-class counts.

## Open question

Per-class counts need the filing-level (dimensional) XBRL, which companyfacts does not carry: BOT 1's point-in-time store is the owner.

## Related concepts and methods

[[Per-class share counts are missing from SEC companyfacts]] · [[Share classes change who controls a company but not how its earnings are divided]] · [[Demo 5 - Weighted-average shares vs period-end shares (JPMorgan, Insmed)]]

[[Lessons from FB63 to FB65]]
