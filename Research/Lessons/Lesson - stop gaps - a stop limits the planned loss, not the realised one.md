---
categories:
  - "[[Research]]"
tags:
  - domain/trading
  - type/research
evidence_level: MEASURED
generated: tools/fb68/lessons.py (fb68-lessons-1)
---

# Lesson - stop gaps - a stop limits the planned loss, not the realised one

> [!info] Evidence level: **MEASURED**
> Written into the Brain is not the same as validated. The level says what supports this lesson.

## What went wrong

A stop-loss sells at the next available price; when the price opens below the stop, the loss exceeds the plan. FB63.1 measured how often a 15% stop gapped through on a results session; the FB68 method note counts the FB63.1 and FB64 candidate orders that filled below their stop.

**Failing case(s):** FB63.1 event windows (`data/fb631/strategy/event_windows.json`); FB63.1 and FB64 stopped candidate orders

**Affected companies:** none (process lesson)

## Corrected implementation

The execution rule already fills a gapped stop at the open less costs (`tools/fb631/strategy.trade`); nothing to fix in the simulation. The lesson is for sizing and expectations.

## Validation

The simulated fills follow the written rule (FB64 audits: 0 accounting failures in both cohorts).

## Open question

Whether a results-date filter is worth its cost is untested beyond development data.

## Related concepts and methods

[[A stop-loss order fills at the next available price, not at the stop]] · [[A stop fills at the open when the price gaps through it]] · [[Position size is set by the risk budget and the distance to the stop, not by conviction]]

[[Lessons from FB63 to FB65]]
