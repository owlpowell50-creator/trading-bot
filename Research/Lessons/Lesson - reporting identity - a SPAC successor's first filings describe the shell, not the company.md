---
categories:
  - "[[Research]]"
tags:
  - domain/accounting
  - type/research
evidence_level: TESTED IN CODE
generated: tools/fb68/lessons.py (fb68-lessons-1)
---

# Lesson - reporting identity - a SPAC successor's first filings describe the shell, not the company

> [!info] Evidence level: **TESTED IN CODE**
> Written into the Brain is not the same as validated. The level says what supports this lesson.

## What went wrong

FB63 scored NuScale Power (SMR) on the first-filed FY2021 figures, which were the SPAC shell's: net income +$3,202,748 against the operating company's -$102,493,000 for the same year, so the evidence line showed a positive margin for a company losing about $100 million a year.

**Failing case(s):** FB63 NuScale Power case (`data/fb63/results/audit.json`, stage 'Financial data integrity')

**Affected companies:** [[NUSCALE POWER Corp (SMR)]]

## Corrected implementation

BOT 3, FB63.1: values become known at EDGAR acceptance time, each year uses the latest 10-K presentation public before the decision, and a continuity check marks SPAC successors (8-K item 5.06) so shell-era values never describe the operating company (`tools/fb631/pitfund.py`, `tools/fb631/continuity.py`). Merged.

## Validation

`tests/test_fb631.py` (Investigation630Filter and the continuity tests) pass; FB68 [[Demo 4 - The reporting identity of a SPAC-born company (NuScale Power)]] reproduces both figures from the SEC snapshot.

## Open question

The FB40 factor data (BOT 1) uses first-filed values and is exposed the same way; the affected filers were handed over on 5 Dec 2026 and the factor rebuild is BOT 1's.

## Related concepts and methods

[[First-filed early years of a SPAC successor belong to the shell]] · [[A SPAC merger is a reverse recapitalisation: the target becomes the company and its history]] · [[A backtest must use the numbers as first filed]]

[[Lessons from FB63 to FB65]]
