---
categories:
  - "[[Evergreen]]"
created: 2026-12-07
source: "FB71 investigation INV71-0022 and INV71-0024 (state/fb71/investigations, 7 Dec 2026)"
tags:
  - evergreen
---

# A test that silently drops a named company is a broken test

## Idea

FB71's registered test T4 named five cloud spenders, but its first run summed only four: the panel keyed Alphabet as GOOG and the code skipped GOOGL when it found nothing. Including Alphabet moved the same-year correlation from 0.78 to 0.88 and the one-year lag from 0.27 to 0.13. Three S&P 500 members (ExxonMobil, Honeywell Aerospace, Vylor) are listed under CIKs with no 10-K, so every test misses them.

## Why it matters

A sample that shrinks without an error reports a different test from the one registered. Tests now stop when a named company is missing, and identity gaps are research questions, not rows to skip.

## Related

- [[A ticker is an identity only on a date]]
- [[A save step must fail loudly]]
- [[A test can lose a company silently when one company has two tickers or a new CIK]]
