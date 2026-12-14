---
categories:
  - "[[Bot docs]]"
tags:
  - backlog
ticket: T-05
status: merged
pr: 60
evidence_passed: false
---
# T-05 Version gate: report

Ticket 5 of 19 in [[00 - Backlog]]. Started 2026-12-14 00:00 UTC, finished 2026-12-14 00:21 UTC. Pull request 60 (merged).

**Started out of order:** The owner's 19 prompts arrived before his ordering message (14 Dec 2026, 02:00 UTC), so tickets 1 to 13 were built at the same time in separate threads from about 00:00 UTC, not one after another.

## What was built
A strategy version gate (tools/gate): 32 frozen versions in a hash-chained file, a gate against the version live on paper on the same out-of-sample days after costs (nine conditions including the overfitting audit and counted trials), a 63-day shadow, filing to the approval list, one-step rollback, and a version history card.

## Test results
tests/test_gate.py: 19 of 19 pass. Full suite 1,055 tests. Full suite: the only failures are the 2 already failing on main (test_fb66 contract, test_risk42 candidates).

## Decisions made without asking the owner
- Made the cash or no-trade policy the incumbent when nothing is live.
- One gate record per candidate and live pair, so a re-run never re-reads the holdout.
- Recorded versions no bot can run yet as approved but needing engineering, switching nothing.

## Did any strategy pass the evidence pipeline?
**No.** Nothing has passed the pipeline, so the gate was spent on no version. A report-only comparison shows the loop's best versions lose to the live core@v1 (Sharpe over cash 0.69 and 0.73 vs 0.83).

## Still open
- Review by Claude 3 and the Auditor.

> [!note] MERGED 2026-12-14 19:43 UTC
> PR 60 merged by the owner on 14 Dec 2026 at 19:43 UTC, with the rest of the build wave (merge PR 84).
