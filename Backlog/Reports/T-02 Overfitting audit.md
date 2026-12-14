---
categories:
  - "[[Bot docs]]"
tags:
  - backlog
ticket: T-02
status: merged
pr: 68
evidence_passed: false
---
# T-02 Overfitting audit: report

Ticket 2 of 19 in [[00 - Backlog]]. Started 2026-12-14 00:00 UTC, finished 2026-12-14 00:32 UTC. Pull request 68 (merged).

**Started out of order:** The owner's 19 prompts arrived before his ordering message (14 Dec 2026, 02:00 UTC), so tickets 1 to 13 were built at the same time in separate threads from about 00:00 UTC, not one after another.

## What was built
An overfitting audit inside the research loop's evidence pipeline (tools/loop/overfit.py): every rule re-run on shuffled-day data and random walks, a log of every look at the holdout (state/loop/holdout_looks.jsonl) that refuses a second look, the try count (683 repository-wide) with the Sharpe bar it implies and PBO, and each strategy through every SPY fall of 15% or more. Overfitting check panel and note.

## Test results
tests/test_overfit.py: 15 pass; tests/test_loop.py: 19 pass. Full suite 1,051 tests. Full suite: the only failures are the 2 already failing on main (test_fb66 contract, test_risk42 candidates).

## Decisions made without asking the owner
- Backfilled the 44 earlier holdout looks, giving untimed ones the latest possible time.
- Required the winner to beat the best noise rule in 95% of 20 draws of each noise type.
- Made the audit fail closed for the gates that call it.

## Did any strategy pass the evidence pipeline?
**No.** All 18 tested loop strategy families look like noise; 13 of 18 have a burned holdout; 0 pass.

## Still open
- Review by Claude 3 and the Auditor; merge with PR 63 first.

> [!note] MERGED 2026-12-14 19:43 UTC
> PR 68 merged by the owner on 14 Dec 2026 at 19:43 UTC, with the rest of the build wave (merge PR 84).
