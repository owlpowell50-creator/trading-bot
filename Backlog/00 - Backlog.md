---
categories:
  - "[[Bot docs]]"
tags:
  - backlog
updated: 2026-12-14
---
# Backlog: the owner's 19 tasks (14 Dec 2026)

One ticket per task, in the owner's order. Written by `python -m tools.backlog notes` from the hash-chained ledger `state/backlog/tickets.jsonl`; never edit by hand.

**18 of 19 finished and tested. Strategies that passed the evidence pipeline: none.** Nothing is merged until Claude 3 and the Auditor review it and the owner merges.

> [!warning] Order
> The owner asked for one ticket at a time, but his prompts arrived before that message: tickets 1 to 15 started before the ticket ahead of them had reported, so they ran in parallel. Each records why under *Started out of order*. The rest start one at a time, each after the one before has reported.

| # | Ticket | State | Pull request | Passed the evidence pipeline |
|---|---|---|---|---|
| 1 | [[T-01 Locked risk rules]] | finished, PR open, not merged | PR 63 | no |
| 2 | [[T-02 Overfitting audit]] | finished, PR open, not merged | PR 68 | no |
| 3 | [[T-03 Risk scorecard]] | finished, PR open, not merged | PR 61 | no |
| 4 | [[T-04 Go-live checklist]] | finished, PR open, not merged | PR 57 | no |
| 5 | [[T-05 Version gate]] | finished, PR open, not merged | PR 60 | no |
| 6 | [[T-06 Six-agent desk]] | finished, PR open, not merged | PR 59 | no |
| 7 | [[T-07 Trade analysis]] | finished, PR open, not merged | PR 62 | no |
| 8 | [[T-08 Pre-market briefing]] | finished, PR open, not merged | PR 58 | no |
| 9 | [[T-09 Pairs]] | finished, PR open, not merged | PR 65 | no |
| 10 | [[T-10 Stat arb]] | finished, PR open, not merged | PR 67 | no |
| 11 | [[T-11 Regime clustering]] | finished, PR open, not merged | PR 64 | no |
| 12 | [[T-12 Event-driven backtester]] | finished, PR open, not merged | PR 66 | no |
| 13 | [[T-13 Index rebalancing]] | finished, PR open, not merged | PR 69 | no |
| 14 | [[T-14 Merger arbitrage]] | finished, PR open, not merged | PR 72 | no |
| 15 | [[T-15 CVaR optimisation]] | finished, PR open, not merged | PR 71 | no |
| 16 | [[T-16 IV surface and volatility premium]] | finished, PR open, not merged | PR 73 | no |
| 17 | [[T-17 Candlestick ML]] | finished, PR open, not merged | PR 76 | no |
| 18 | [[T-18 Convertible arb feasibility]] | finished, PR open, not merged | PR 77 | no |
| 19 | Capital structure feasibility | running | - | - |

Coordination queue: [[Coordination hand-off]].
