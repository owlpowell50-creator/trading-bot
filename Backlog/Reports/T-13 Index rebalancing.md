---
categories:
  - "[[Bot docs]]"
tags:
  - backlog
ticket: T-13
status: merged
pr: 69
evidence_passed: false
---
# T-13 Index rebalancing: report

Ticket 13 of 19 in [[00 - Backlog]]. Started 2026-12-14 00:00 UTC, finished 2026-12-14 01:02 UTC. Pull request 69 (merged).

**Started out of order:** The owner's 19 prompts arrived before his ordering message (14 Dec 2026, 02:00 UTC), so tickets 1 to 13 were built at the same time in separate threads from about 00:00 UTC, not one after another.

## What was built
Index rebalancing research (tools/indexrebal): S&P 500 add/delete history parsed from Wikipedia (pinned revision), Yahoo prices in Actions only, event studies for additions, deletions, Russell reconstitution, quarterly rebalances and month-end flows, and four rules fixed in code before any result.

## Test results
tests/test_indexrebal.py: 20 pass. Full suite 1,099 tests. Full suite: the only failures are the 2 already failing on main (test_fb66 contract, test_risk42 candidates).

## Decisions made without asking the owner
- Refused 50 event sides as reused tickers.
- Wrote ledger verdicts as proposals for the bot that owns the ledger, not to the ledger.
- Did not use paid auction-imbalance data.

## Did any strategy pass the evidence pipeline?
**No.** All four rules rejected (Sharpe 0.51 to 0.55 vs SPY 0.54). Additions jump +2.2% on the first session after the release, almost all overnight, before a buyer can act.

## Still open
- Merge PR 66 first.
- CI on a bot-pushed commit waits for the owner's 'Approve and run'.

> [!note] MERGED 2026-12-14 19:43 UTC
> PR 69 merged by the owner on 14 Dec 2026 at 19:43 UTC, with the rest of the build wave (merge PR 84).
