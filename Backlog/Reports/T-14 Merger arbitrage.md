---
categories:
  - "[[Bot docs]]"
tags:
  - backlog
ticket: T-14
status: merged
pr: 72
evidence_passed: false
---
# T-14 Merger arbitrage: report

Ticket 14 of 19 in [[00 - Backlog]]. Started 2026-12-14 00:00 UTC, finished 2026-12-14 02:40 UTC. Pull request 72 (merged).

**Started out of order:** The owner's 19 prompts arrived before his ordering message (14 Dec 2026, 02:00 UTC), so tickets 1 to 14 were built at the same time in separate threads from about 00:00 UTC, not one after another.

## What was built
Merger arbitrage research (tools/mergerarb): a dataset of 3,293 US target deals 2008-2025 from EDGAR deal filings (cash 2,392, stock 502, mixed 277, election 122) with deal terms, expected close, regulators and outcome (break rate 5.9%); qualification rules Q1-Q8, per-deal limits L1-L4 sized so a break costs at most the 1% per-order risk limit, exits E1-E4 and costs; a simulator with break losses and time stops; a hedged stock-deal variant (research only). SEC and Alpaca reached only from GitHub; raw downloads stay in the Actions cache.

## Test results
tests/test_mergerarb.py: 31 pass. check_done mergerarb passes. Full suite 1,067 tests; the only failures are the 2 already failing on main (test_fb66 contract, test_risk42 candidates).

## Decisions made without asking the owner
- Entry signal = the first deal filing, which does not depend on the outcome.
- Target symbol taken from the filing or the broker's asset name, never SEC's current ticker list (that selects on outcome).
- Only the long cash-deal rule fits the long-only accounts; the hedged stock-deal variant stays research only.
- Committed only derived spreads, returns and counts, never raw downloads.

## Did any strategy pass the evidence pipeline?
**No.** Cash-deal family: insufficient evidence (CAGR 2.7%, Sharpe 0.24 vs SPY 0.76; holdout +12.6% vs SPY +82.8%; deflated Sharpe 0.15 family, 0.01 global). Hedged stock-deal family: rejected. Completed deals earn +2.05% on average, breaks lose -17.8%.

## Still open
- Ledger ids H-079/H-080 collide with PRs 64, 65 and 67; claude-1 renumbers at merge.
- Review by Claude 3 and the Auditor.

> [!note] MERGED 2026-12-14 19:43 UTC
> PR 72 merged by the owner on 14 Dec 2026 at 19:43 UTC, with the rest of the build wave (merge PR 84).
