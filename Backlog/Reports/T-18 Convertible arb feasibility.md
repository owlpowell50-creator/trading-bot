---
categories:
  - "[[Bot docs]]"
tags:
  - backlog
ticket: T-18
status: merged
pr: 77
evidence_passed: false
---
# T-18 Convertible arb feasibility: report

Ticket 18 of 19 in [[00 - Backlog]]. Started 2026-12-14 03:14 UTC, finished 2026-12-14 03:32 UTC. Pull request 77 (merged).

## What was built
A convertible arbitrage feasibility study: the note `Feasibility/Convertible Arbitrage.md` (mechanics, data sources, what the broker supports, a free proxy, risks including the 2005 and 2008 crowding unwinds), one catalogue entry AFLN2011-CONVARB marked out of scope with its verdict (excluded from the hunt ranking; the frozen shortlist unchanged), the regenerated strategy library note. No trading code, no back-test, no evaluation window used.

## Test results
tests/test_convarb_feasibility.py (5) and tests/test_loop_hunt.py: 17 pass. Full suite 1,109 tests; the only failures are the 2 already failing on main (test_fb66 contract, test_risk42 candidates), and the same 2 fail with the change stashed.

## Decisions made without asking the owner
- Did not buy FINRA TRACE history ($2,000 setup plus $2,000 a year); only priced it.
- Described the free proxy test (CWB or ICVT hedged with SPY or QQQ) but did not run it, so no window is used.
- Kept the catalogue entry out of the hunt ranking.

## Did any strategy pass the evidence pipeline?
**No.** No strategy was tested. Verdict: not feasible on the paper accounts (the broker holds no convertible bonds, and the hedge needs a short, which the locked limits forbid). Testable with paid data as research only.

## Still open
- Buying TRACE data would be a spending decision for the owner.
- Review by Claude 3 and the Auditor.

> [!note] MERGED 2026-12-14 19:43 UTC
> PR 77 merged by the owner on 14 Dec 2026 at 19:43 UTC, with the rest of the build wave (merge PR 84).
