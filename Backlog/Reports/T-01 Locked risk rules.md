---
categories:
  - "[[Bot docs]]"
tags:
  - backlog
ticket: T-01
status: merged
pr: 63
evidence_passed: false
---
# T-01 Locked risk rules: report

Ticket 1 of 19 in [[00 - Backlog]]. Started 2026-12-14 00:00 UTC, finished 2026-12-14 00:23 UTC. Pull request 63 (merged).

**Started out of order:** The owner's 19 prompts arrived before his ordering message (14 Dec 2026, 02:00 UTC), so tickets 1 to 13 were built at the same time in separate threads from about 00:00 UTC, not one after another.

## What was built
A locked risk layer (bot/risk_guard.py, state/risklock/): the 12 existing limits sealed with no value changed and checked before every order; a drawdown breach pauses the account and only the owner resumes it through the Actions workflow *Owner decision*; a strategy update reaches the approval list (`Risk Lock/Approval List.md`, bot/approval_list.py) only with evidence that passed the pipeline; a Locked risk limits card on the research loop dashboard.

## Test results
tests/test_risk_guard.py: 30 new tests pass. Full suite 1,066 tests. Full suite: the only failures are the 2 already failing on main (test_fb66 contract, test_risk42 candidates). check_done all passes except that self-test line. 4 older tests now set the new guard aside because they test the risk officer alone.

## Decisions made without asking the owner
- Kept every limit value as it was; only sealed them.
- Grandfathered core@v1 on the long-term account under the owner's grant of 9 Dec (GRANT-0002).
- Ran the owner-only workflow in a GitHub environment named `owner`, so a required reviewer can be added.

## Did any strategy pass the evidence pipeline?
**No.** Not a strategy ticket: it builds the gate strategies must pass.

## Still open
- Agents use the owner's GitHub login, so the owner should add himself as required reviewer on Settings > Environments > owner.
- Review by Claude 3 and the Auditor, then the owner's merge (merge first: other tickets gate on it).

> [!note] MERGED 2026-12-14 19:43 UTC
> PR 63 merged by the owner on 14 Dec 2026 at 19:43 UTC, with the rest of the build wave (merge PR 84).
