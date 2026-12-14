---
categories:
  - "[[Bot docs]]"
tags:
  - backlog
updated: 2026-12-14
---
# Backlog: the owner's 19 tasks (14 Dec 2026)

One ticket per task, in the owner's order. Written by `python -m tools.backlog notes` from the hash-chained ledger `state/backlog/tickets.jsonl`; never edit by hand.

**19 of 19 finished and tested. Strategies that passed the evidence pipeline: none.** Nothing is merged until Claude 3 and the Auditor review it and the owner merges.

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
| 19 | [[T-19 Capital structure feasibility]] | finished, PR open, not merged | PR 78 | no |

## Final tally

All 19 tickets reported by 2026-12-14 03:53 UTC. Pull requests open: 19; merged: 0. Strategies that passed the evidence pipeline: 0.

### Still open, by ticket

- T-01 (PR 63): Agents use the owner's GitHub login, so the owner should add himself as required reviewer on Settings > Environments > owner.
- T-01 (PR 63): Review by Claude 3 and the Auditor, then the owner's merge (merge first: other tickets gate on it).
- T-02 (PR 68): Review by Claude 3 and the Auditor; merge with PR 63 first.
- T-03 (PR 61): Install the schedule the owner chose; the home page sheet waits on Claude 3.
- T-04 (PR 57): Owner approves or changes the 8 thresholds once PR 63 is merged.
- T-04 (PR 57): Conflicts with PR 63 in tools/loop/dashboard.py at merge.
- T-05 (PR 60): Review by Claude 3 and the Auditor.
- T-06 (PR 59): The owner picks an independent Auditor.
- T-06 (PR 59): Review by Claude 3 and the Auditor.
- T-07 (PR 62): Review by Claude 3 and the Auditor.
- T-08 (PR 58): Home page panel waits on Claude 3 (vault-kit/home/README.md).
- T-09 (PR 65): Ledger id H-079 collides with ticket 11; whichever merges second re-runs to get a fresh id.
- T-10 (PR 67): Ledger H-079 collides with ticket 11.
- T-11 (PR 64): Ledger id H-079 collides with tickets 9 and 10.
- T-12 (PR 66): Ticket 13 depends on this merging first.
- T-13 (PR 69): Merge PR 66 first.
- T-13 (PR 69): CI on a bot-pushed commit waits for the owner's 'Approve and run'.
- T-14 (PR 72): Ledger ids H-079/H-080 collide with PRs 64, 65 and 67; claude-1 renumbers at merge.
- T-14 (PR 72): Review by Claude 3 and the Auditor.
- T-15 (PR 71): Any live use is blocked until the version gate (PR 60) and the approval list (PR 63) merge, then needs Claude 3, the Auditor and the owner.
- T-15 (PR 71): Review by Claude 3 and the Auditor.
- T-16 (PR 73): Turning options on for a bot is an account and risk-layer change that waits for the owner.
- T-16 (PR 73): The long-term account's options level could not be read because APCA_API_KEY_ID is blank.
- T-16 (PR 73): Review by Claude 3 and the Auditor.
- T-17 (PR 76): Rerun needs PRs 64 and 66 merged.
- T-17 (PR 76): Review by Claude 3 and the Auditor.
- T-18 (PR 77): Buying TRACE data would be a spending decision for the owner.
- T-18 (PR 77): Review by Claude 3 and the Auditor.
- T-19 (PR 78): Merge PR 77 first.
- T-19 (PR 78): The strategy library note was hand-merged, not regenerated; check it against the generator at merge.
- T-19 (PR 78): Review by Claude 3 and the Auditor.

Coordination queue: [[Coordination hand-off]].
