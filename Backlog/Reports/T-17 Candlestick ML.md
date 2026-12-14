---
categories:
  - "[[Bot docs]]"
tags:
  - backlog
ticket: T-17
status: merged
pr: 76
evidence_passed: false
---
# T-17 Candlestick ML: report

Ticket 17 of 19 in [[00 - Backlog]]. Started 2026-12-14 02:49 UTC, finished 2026-12-14 03:13 UTC. Pull request 76 (merged).

## What was built
Candlestick pattern research (tools/candles): a pre-registration (PREREG.md) committed before the run; 17 pattern rules on 58 ETFs; a numpy neural network (64 hidden units) and a logistic regression that recognise the patterns; a forward test entering at the next open and exiting 1, 5 or 20 days later, against the same ETF's mean over the same calendar year and the regime label, with 20 bp round-trip costs; a note, a wiki lesson and a dead-verdict ledger proposal for claude-1.

## Test results
tests/test_candles.py: 23 pass (no look-ahead, entry timing, a planted edge is found, random events mostly not, costs, fails closed without regime labels, one holdout look per version, no trading code). check_done candles passes. Full suite: only the 2 already failing on main (test_fb66 contract, test_risk42 candidates).

## Decisions made without asking the owner
- Committed and pushed the pre-registration before any result.
- Used the regime labels (PR 64) and the event study (PR 66) in the working tree for the run only, not committed; a rerun needs both merged.
- Wrote the ledger verdict as a proposal for claude-1, not to the ledger.
- Looked at the holdout once and logged it.

## Did any strategy pass the evidence pipeline?
**No.** Rejected: 0 of 102 trading trials pass (every Holm p = 1.0; 5 raw p below 0.05, what luck gives). Recognition works (the network finds 86.8% on unseen candles vs 75.7% for always answering 'none'), prediction does not.

## Still open
- Rerun needs PRs 64 and 66 merged.
- Review by Claude 3 and the Auditor.

> [!note] MERGED 2026-12-14 19:43 UTC
> PR 76 merged by the owner on 14 Dec 2026 at 19:43 UTC, with the rest of the build wave (merge PR 84).
