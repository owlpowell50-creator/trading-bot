---
categories:
  - "[[Bot docs]]"
tags:
  - backlog
ticket: T-09
status: merged
pr: 65
evidence_passed: false
---
# T-09 Pairs: report

Ticket 9 of 19 in [[00 - Backlog]]. Started 2026-12-14 00:00 UTC, finished 2026-12-14 00:27 UTC. Pull request 65 (merged).

**Started out of order:** The owner's 19 prompts arrived before his ordering message (14 Dec 2026, 02:00 UTC), so tickets 1 to 13 were built at the same time in separate threads from about 00:00 UTC, not one after another.

## What was built
A daily pairs-trading study (tools/pairs): 35 pairs fixed by economic logic before any price was fetched, Engle-Granger and Johansen tests on 2007-2020 only, rolling-OLS and Kalman hedge ratios, z-score rules with stops and a quarterly re-test, the shared long/short cost model with borrow, two protocols through the evidence pipeline (840 trials declared).

## Test results
tests/test_pairs.py: 20 pass. Full suite 1,056 tests. Full suite: the only failures are the 2 already failing on main (test_fb66 contract, test_risk42 candidates).

## Decisions made without asking the owner
- Chose the 35 pairs before fetching prices.
- Never entered the hard-to-borrow EWA side.
- Disclosed in both protocols that a speed check printed holdout Sharpes before registration.

## Did any strategy pass the evidence pipeline?
**No.** Build universe: insufficient evidence (holdout -0.73%/yr over cash); rolling universe: rejected (deflated Sharpe 0.05, worst fall 8.9%). Needs shorting, which the locked limits forbid.

## Still open
- Ledger id H-079 collides with ticket 11; whichever merges second re-runs to get a fresh id.

> [!note] MERGED 2026-12-14 19:43 UTC
> PR 65 merged by the owner on 14 Dec 2026 at 19:43 UTC, with the rest of the build wave (merge PR 84).
