---
categories:
  - "[[Bot docs]]"
tags:
  - backlog
ticket: T-03
status: merged
pr: 61
evidence_passed: false
---
# T-03 Risk scorecard: report

Ticket 3 of 19 in [[00 - Backlog]]. Started 2026-12-14 00:00 UTC, finished 2026-12-14 00:22 UTC. Pull request 61 (merged).

**Started out of order:** The owner's 19 prompts arrived before his ordering message (14 Dec 2026, 02:00 UTC), so tickets 1 to 13 were built at the same time in separate threads from about 00:00 UTC, not one after another.

## What was built
A risk scorecard (tools/risk) for every loop strategy, both paper bots and the two accounts together: volatility, VaR and CVaR at 95/99% three ways, max drawdown with dates, beta to SPY, and flags when the latest window leaves its backtest range. Shown on each strategy page, a note, a dashboard card and a drop-in sheet for the home page.

## Test results
tests/test_risk_scorecard.py: 22 pass. Full suite: the only failures are the 2 already failing on main (test_fb66 contract, test_risk42 candidates). Rendered at 1280 and 390 px with no script errors.

## Decisions made without asking the owner
- Used the Dec 2025 onward replay as the loop strategies' current period (learning only, no window used up).
- Added back fund payouts the paper broker never credits (L-003).
- Left the workflow manual; the owner later chose weekdays 21:50 UTC.

## Did any strategy pass the evidence pipeline?
**No.** Measurement only, no strategy tested. 22 entries: 4 outside their backtest range (long-term bot drawdown 7.0%, day trader, country momentum v3, intermediate momentum v1).

## Still open
- Install the schedule the owner chose; the home page sheet waits on Claude 3.

> [!note] MERGED 2026-12-14 19:43 UTC
> PR 61 merged by the owner on 14 Dec 2026 at 19:43 UTC, with the rest of the build wave (merge PR 84).
