---
categories:
  - "[[Bot docs]]"
tags:
  - backlog
ticket: T-15
status: merged
pr: 71
evidence_passed: false
---
# T-15 CVaR optimisation: report

Ticket 15 of 19 in [[00 - Backlog]]. Started (time not recorded), finished 2026-12-14 02:21 UTC. Pull request 71 (merged).

**Started out of order:** Started by the coordinator while ticket 14 was still running, at about the time the owner asked for one ticket at a time; the exact start time is not recorded here.

## What was built
Tail-risk-aware portfolio construction (tools/tailrisk): a min-CVaR optimiser at 95% (Rockafellar-Uryasev linear programme in CVXPY, long only, fully invested, each ETF capped at the locked 80% single-asset limit) beside mean-variance on the same set; weights set at each month-end from the past 756 days and judged only on the month after, with 10 bp per unit of turnover; protocol TRP-1 registered in a hash-chained log before any holdout number; both efficient frontiers; a dashboard card marked as a proposal. Research only: it proposes weights and never trades or changes an allocation.

## Test results
tests/test_tailrisk.py: 17 pass. Full suite 1,053 tests; the only failures are the 2 already failing on main (test_fb66 contract, test_risk42 candidates). check_done tailrisk, safety and wiki pass.

## Decisions made without asking the owner
- Universe = the seven multi-asset ETFs; rejected strategies left out because their parameters were fitted on 2007-2020; core@v1 shown only as an information sleeve.
- Added CVXPY as a dependency of this package only (and to the Checks workflow); its tests skip with a reason on bare Python 3.11.
- Used PLAYBOOK section 38 to avoid the 30/31 clash.
- No schedule: runs are manual.

## Did any strategy pass the evidence pipeline?
**No.** Min-CVaR and min-variance end up nearly the same portfolio (about 75% IEF): 4.3% vs 4.1% a year, CVaR gap 0.009% a day with a 95% interval of -0.002% to 0.020% (no reliable difference), against 9.9% a year for 60/40. Both drew down about 16.5% in 2022.

## Still open
- Any live use is blocked until the version gate (PR 60) and the approval list (PR 63) merge, then needs Claude 3, the Auditor and the owner.
- Review by Claude 3 and the Auditor.

> [!note] MERGED 2026-12-14 19:43 UTC
> PR 71 merged by the owner on 14 Dec 2026 at 19:43 UTC, with the rest of the build wave (merge PR 84).
