---
categories:
  - "[[Bot docs]]"
tags:
  - backlog
ticket: T-07
status: merged
pr: 62
evidence_passed: false
---
# T-07 Trade analysis: report

Ticket 7 of 19 in [[00 - Backlog]]. Started 2026-12-14 00:00 UTC, finished 2026-12-14 00:23 UTC. Pull request 62 (merged).

**Started out of order:** The owner's 19 prompts arrived before his ordering message (14 Dec 2026, 02:00 UTC), so tickets 1 to 13 were built at the same time in separate threads from about 00:00 UTC, not one after another.

## What was built
Learning from paper trades (tools/tradelearn): one hash-chained record per trade with every field, a weekly analysis of winners and losers with permutation tests and Holm correction, proposals that must pass experiment memory, the evidence pipeline on new trades, the overfitting audit and the version gate, Saturday lessons notes (`Trade Lessons/`, W47 to W50 backfilled).

## Test results
tests/test_tradelearn.py: 20 pass. Full suite 1,056 tests. Full suite: the only failures are the 2 already failing on main (test_fb66 contract, test_risk42 candidates).

## Decisions made without asking the owner
- No verdict under 20 trades.
- A missing stage counts as PENDING, never a pass.
- Kept paper trades, shadow entries and replayed skipped candidates apart.

## Did any strategy pass the evidence pipeline?
**No.** No finding met the bar, so no proposal. Watch list: day trades opened in a down trend -0.82R vs +0.70R (p 0.35 after Holm). 4 of 21 paper day trades were held overnight against their rules (-$2,654).

## Still open
- Review by Claude 3 and the Auditor.

> [!note] MERGED 2026-12-14 19:43 UTC
> PR 62 merged by the owner on 14 Dec 2026 at 19:43 UTC, with the rest of the build wave (merge PR 84).
