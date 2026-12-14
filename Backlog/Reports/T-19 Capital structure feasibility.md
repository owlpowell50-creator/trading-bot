---
categories:
  - "[[Bot docs]]"
tags:
  - backlog
ticket: T-19
status: merged
pr: 78
evidence_passed: false
---
# T-19 Capital structure feasibility: report

Ticket 19 of 19 in [[00 - Backlog]]. Started 2026-12-14 03:33 UTC, finished 2026-12-14 03:53 UTC. Pull request 78 (merged).

## What was built
A capital structure arbitrage feasibility study: the note `Feasibility/Capital Structure Arbitrage.md` (mechanics, free data, what the broker supports, the proxy, risks, research), one catalogue entry YU2006-CAPSTRUCT marked out of scope with its verdict, and the entry added to the strategy library note. Built on PR 77's branch so the two do not conflict; merge 77 first. No trading code, no back-test, no evaluation window used.

## Test results
tests/test_capstruct_feasibility.py: 5 pass (plus T-18's 5). Full suite 1,114 tests; the only failures are the 2 already failing on main (test_fb66 contract, test_risk42 candidates).

## Decisions made without asking the owner
- Did not buy FINRA TRACE history ($2,000 setup plus $2,000 a year) and did not ask for a CDS licence price (S&P Global Markit or ICE, not public).
- Added no new proxy: the existing free proxy GZ2012-CREDIT-LEAD (HYG vs IEF timing SPY) already covers it, and another one would be one more try on the same family.
- Added the library entry to `Research Loop/Strategy Library.md` by hand-merging the generator's output, because regenerating without the experiment memory would have reset every stage.

## Did any strategy pass the evidence pipeline?
**No.** No strategy was tested. Verdict: not feasible on the paper accounts (the broker has no CDS or bonds, and every version needs a short or bought protection). Testable with paid data as research only. The prior is low: stocks lead CDS, not the reverse.

## Still open
- Merge PR 77 first.
- The strategy library note was hand-merged, not regenerated; check it against the generator at merge.
- Review by Claude 3 and the Auditor.

> [!note] MERGED 2026-12-14 19:43 UTC
> PR 78's head (6a71998) is on main since the owner's merge of the build wave on 14 Dec 2026 at 19:43 UTC (commit f28f7e7, merge PR 84); GitHub still showed PR 78 as open when this was recorded.
