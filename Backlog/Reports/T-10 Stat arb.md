---
categories:
  - "[[Bot docs]]"
tags:
  - backlog
ticket: T-10
status: merged
pr: 67
evidence_passed: false
---
# T-10 Stat arb: report

Ticket 10 of 19 in [[00 - Backlog]]. Started 2026-12-14 00:00 UTC, finished 2026-12-14 00:32 UTC. Pull request 67 (merged).

**Started out of order:** The owner's 19 prompts arrived before his ordering message (14 Dec 2026, 02:00 UTC), so tickets 1 to 13 were built at the same time in separate threads from about 00:00 UTC, not one after another.

## What was built
Statistical arbitrage across S&P 500 stocks (tools/statarb): a point-in-time membership set since 2006 with prices for 680 of 930 members, residual returns by sector ETF or PCA, an Ornstein-Uhlenbeck s-score book hedged market- and sector-neutral, a shared long/short cost model, one registered walk-forward run.

## Test results
tests/test_statarb.py: 10 pass. Full suite: the only failures are the 2 already failing on main (test_fb66 contract, test_risk42 candidates).

## Decisions made without asking the owner
- Used the MIT-licensed fja05680/sp500 membership history.
- Stated the 18% of member-days with no prices (survivorship gap) everywhere.
- Ran the protocol once.

## Did any strategy pass the evidence pipeline?
**No.** CAGR 1.5%, Sharpe 0.09 vs SPY 0.54, deflated Sharpe 0.003 at 668 trials, PBO 0.51: insufficient evidence. Costs eat the edge; needs shorting.

## Still open
- Ledger H-079 collides with ticket 11.

> [!note] MERGED 2026-12-14 19:43 UTC
> PR 67 merged by the owner on 14 Dec 2026 at 19:43 UTC, with the rest of the build wave (merge PR 84).
