---
categories:
  - "[[Bot docs]]"
tags:
  - backlog
ticket: T-11
status: merged
pr: 64
evidence_passed: false
---
# T-11 Regime clustering: report

Ticket 11 of 19 in [[00 - Backlog]]. Started 2026-12-14 00:00 UTC, finished 2026-12-14 00:24 UTC. Pull request 64 (merged).

**Started out of order:** The owner's 19 prompts arrived before his ordering message (14 Dec 2026, 02:00 UTC), so tickets 1 to 13 were built at the same time in separate threads from about 00:00 UTC, not one after another.

## What was built
Market regime detection (tools/regime): K-Means and a Gaussian hidden Markov model on six features, refitted each quarter on earlier days only, labels calm uptrend / sideways / volatile / crash, one label source for other tools, weekday 22:30 UTC refresh; a by-regime and switching study.

## Test results
tests/test_regime.py: 21 pass. Full suite: the only failures are the 2 already failing on main (test_fb66 contract, test_risk42 candidates).

## Decisions made without asking the owner
- No new packages (numpy only).
- Fixed the 78 switching rules on 2010-2020 and judged them once on 2021 to Nov 2025.

## Did any strategy pass the evidence pipeline?
**No.** 0 of 78 switching rules pass; both switch portfolios rejected (HMM 7.3%/yr vs SPY 14.7%/yr out of sample). Ledger H-079 dead.

## Still open
- Ledger id H-079 collides with tickets 9 and 10.

> [!note] MERGED 2026-12-14 19:43 UTC
> PR 64 merged by the owner on 14 Dec 2026 at 19:43 UTC, with the rest of the build wave (merge PR 84).
