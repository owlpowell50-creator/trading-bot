---
categories:
  - "[[Evergreen]]"
created: 2026-12-06
source: "FB64 cohort A pilot, 6 Dec 2026: BOT 3's audit A4 (tools/fb631/audit.py first_commit_time) on data/fb64/cases/FB64-A-*; commit 21b13a6 on claude-2/fb64; amendment 2 in data/fb64/amendments.json"
tags:
  - evergreen
---

# A one-job pipeline must still commit each seal on its own

## Idea

A historical decision is only believable if it was sealed before its outcome was known. BOT 3's audit proves that order from git: each case's snapshot must be committed no later than its decision, and the decision strictly before any outcome file (check A4, using each file's first commit time).

FB63.1 ran each stage as a separate GitHub run, so git showed the order. FB64's first pilot ran select, decide, reveal and simulate in one job and committed once at the end. The order inside the job was enforced (the outcome stage refuses to run unless every decision record exists and matches its hash), but git showed decisions and outcomes in the same commit, so A4 failed on all 15 completed cohort A cases. The fix (amendment 2) commits and pushes after selection and again after the decisions are verified, before anything after the decision date is downloaded. Raw prices are git-ignored so these early commits never carry them.

## Why it matters

Evidence the auditor cannot check is not evidence. An ordering the code enforces but the record does not show has to be taken on trust, which is exactly what a sealed decision is meant to avoid. Cohort A keeps its failed A4 on record; it is the development cohort and is not re-decided.

## Related

- [[Licensed market data stays inside the run and only derived figures are committed]]
- [[00 - Financial Brain 64.0 100-Decision Challenge]]
