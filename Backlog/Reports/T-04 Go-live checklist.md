---
categories:
  - "[[Bot docs]]"
tags:
  - backlog
ticket: T-04
status: merged
pr: 57
evidence_passed: false
---
# T-04 Go-live checklist: report

Ticket 4 of 19 in [[00 - Backlog]]. Started 2026-12-14 00:00 UTC, finished 2026-12-14 00:21 UTC. Pull request 57 (merged).

**Started out of order:** The owner's 19 prompts arrived before his ordering message (14 Dec 2026, 02:00 UTC), so tickets 1 to 13 were built at the same time in separate threads from about 00:00 UTC, not one after another.

## What was built
The go-live readiness plan (tools/golive): a quarter clock that starts only at an approved strategy's first paper trade, a GO-LIVE CHECK of 8 criteria with proposed thresholds, a rule-following audit of every trade, a kill-switch drill on temporary files, a Friday report and a dashboard. Read-only; never a real-money mode.

## Test results
tests/test_golive.py: 35 pass. Full suite 1,071 tests. Full suite: the only failures are the 2 already failing on main (test_fb66 contract, test_risk42 candidates).

## Decisions made without asking the owner
- Replaced the fixed 1 Dec to 26 Feb quarter with a clock that starts at an approved strategy's first paper trade; core@v1 does not count.
- Proposed thresholds GL-T-1..8 for the owner's approval list rather than setting them.
- Made the check fail closed until the approval list (PR 63) is on main.

## Did any strategy pass the evidence pipeline?
**No.** Not a strategy ticket. No track is near ready; earliest possible decision 18 Mar 2027.

## Still open
- Owner approves or changes the 8 thresholds once PR 63 is merged.
- Conflicts with PR 63 in tools/loop/dashboard.py at merge.

> [!note] MERGED 2026-12-14 19:43 UTC
> PR 57 merged by the owner on 14 Dec 2026 at 19:43 UTC, with the rest of the build wave (merge PR 84).
