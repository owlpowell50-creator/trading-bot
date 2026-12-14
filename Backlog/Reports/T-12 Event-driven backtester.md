---
categories:
  - "[[Bot docs]]"
tags:
  - backlog
ticket: T-12
status: merged
pr: 66
evidence_passed: false
---
# T-12 Event-driven backtester: report

Ticket 12 of 19 in [[00 - Backlog]]. Started 2026-12-14 00:00 UTC, finished 2026-12-14 00:29 UTC. Pull request 66 (merged).

**Started out of order:** The owner's 19 prompts arrived before his ordering message (14 Dec 2026, 02:00 UTC), so tickets 1 to 13 were built at the same time in separate threads from about 00:00 UTC, not one after another.

## What was built
An event-driven backtester and event-study tool (tools/eventlab): strict event order with look-ahead guards, fills only at prices printed after the order, auction and limit fills, a deterministic cost model, corporate actions, a look-ahead audit, an adapter for loop strategies; event studies with market models and six test statistics.

## Test results
tests/test_eventlab.py: 44 pass, including 11 deliberate leak attempts that must fail. Full suite: the only failures are the 2 already failing on main (test_fb66 contract, test_risk42 candidates).

## Decisions made without asking the owner
- Standard library only, so it runs on bare Python 3.11.
- Defaulted to the paper accounts' long-only limits; a 'research' mode allows hedged shorts and is marked non-compliant.
- Reported a leverage bug in the loop's no-trade band to its owner rather than editing it.

## Did any strategy pass the evidence pipeline?
**No.** Not a strategy ticket. Earnings study on 23 releases: no consistent direction (p 0.39).

## Still open
- Ticket 13 depends on this merging first.

> [!note] MERGED 2026-12-14 19:43 UTC
> PR 66 merged by the owner on 14 Dec 2026 at 19:43 UTC, with the rest of the build wave (merge PR 84).
