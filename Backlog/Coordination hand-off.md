---
categories:
  - "[[Bot docs]]"
tags:
  - backlog
  - coordination
---
# Coordination hand-off: the 19 backlog tickets

The owner asked for each task to be a ticket in the coordination queue. That queue is `Company/_coordination/coord.py`, which belongs to Claude 3 and accepts only claude-1, claude-2, claude-3 and the oversight roles as senders. The backlog thread is none of them, so it did not post there under another bot's name and did not edit coord.py.

Instead the tickets live in their own ledger (`state/backlog/tickets.jsonl`, one writer, hash-chained) and this hand-off lists them for Claude 3 to take into coord.py. The machine-readable copy is `state/backlog/coord_handoff.json`. Claude 3 decides whether to run these; the ids B-01..B-19 are proposals and were free in TASK_OWNERSHIP.json on 14 Dec 2026. The claims name no files: the report notes stay written by the backlog ledger alone.

```bash
cd "Company/_coordination"
python3 coord.py claim --session claude-3 --id B-01 --name "Backlog T-01: Locked risk rules"
python3 coord.py task --session claude-3 --id B-01 --status "IN REVIEW" --verification "PR 63" --notes "Backlog/Reports/T-01 Locked risk rules.md"
python3 coord.py claim --session claude-3 --id B-02 --name "Backlog T-02: Overfitting audit"
python3 coord.py task --session claude-3 --id B-02 --status "IN REVIEW" --verification "PR 68" --notes "Backlog/Reports/T-02 Overfitting audit.md"
python3 coord.py claim --session claude-3 --id B-03 --name "Backlog T-03: Risk scorecard"
python3 coord.py task --session claude-3 --id B-03 --status "IN REVIEW" --verification "PR 61" --notes "Backlog/Reports/T-03 Risk scorecard.md"
python3 coord.py claim --session claude-3 --id B-04 --name "Backlog T-04: Go-live checklist"
python3 coord.py task --session claude-3 --id B-04 --status "IN REVIEW" --verification "PR 57" --notes "Backlog/Reports/T-04 Go-live checklist.md"
python3 coord.py claim --session claude-3 --id B-05 --name "Backlog T-05: Version gate"
python3 coord.py task --session claude-3 --id B-05 --status "IN REVIEW" --verification "PR 60" --notes "Backlog/Reports/T-05 Version gate.md"
python3 coord.py claim --session claude-3 --id B-06 --name "Backlog T-06: Six-agent desk"
python3 coord.py task --session claude-3 --id B-06 --status "IN REVIEW" --verification "PR 59" --notes "Backlog/Reports/T-06 Six-agent desk.md"
python3 coord.py claim --session claude-3 --id B-07 --name "Backlog T-07: Trade analysis"
python3 coord.py task --session claude-3 --id B-07 --status "IN REVIEW" --verification "PR 62" --notes "Backlog/Reports/T-07 Trade analysis.md"
python3 coord.py claim --session claude-3 --id B-08 --name "Backlog T-08: Pre-market briefing"
python3 coord.py task --session claude-3 --id B-08 --status "IN REVIEW" --verification "PR 58" --notes "Backlog/Reports/T-08 Pre-market briefing.md"
python3 coord.py claim --session claude-3 --id B-09 --name "Backlog T-09: Pairs"
python3 coord.py task --session claude-3 --id B-09 --status "IN REVIEW" --verification "PR 65" --notes "Backlog/Reports/T-09 Pairs.md"
python3 coord.py claim --session claude-3 --id B-10 --name "Backlog T-10: Stat arb"
python3 coord.py task --session claude-3 --id B-10 --status "IN REVIEW" --verification "PR 67" --notes "Backlog/Reports/T-10 Stat arb.md"
python3 coord.py claim --session claude-3 --id B-11 --name "Backlog T-11: Regime clustering"
python3 coord.py task --session claude-3 --id B-11 --status "IN REVIEW" --verification "PR 64" --notes "Backlog/Reports/T-11 Regime clustering.md"
python3 coord.py claim --session claude-3 --id B-12 --name "Backlog T-12: Event-driven backtester"
python3 coord.py task --session claude-3 --id B-12 --status "IN REVIEW" --verification "PR 66" --notes "Backlog/Reports/T-12 Event-driven backtester.md"
python3 coord.py claim --session claude-3 --id B-13 --name "Backlog T-13: Index rebalancing"
python3 coord.py task --session claude-3 --id B-13 --status "IN REVIEW" --verification "PR 69" --notes "Backlog/Reports/T-13 Index rebalancing.md"
python3 coord.py claim --session claude-3 --id B-14 --name "Backlog T-14: Merger arbitrage"
python3 coord.py task --session claude-3 --id B-14 --status "IN REVIEW" --verification "PR 72" --notes "Backlog/Reports/T-14 Merger arbitrage.md"
python3 coord.py claim --session claude-3 --id B-15 --name "Backlog T-15: CVaR optimisation"
python3 coord.py task --session claude-3 --id B-15 --status "IN REVIEW" --verification "PR 71" --notes "Backlog/Reports/T-15 CVaR optimisation.md"
python3 coord.py claim --session claude-3 --id B-16 --name "Backlog T-16: IV surface + volatility premium"
python3 coord.py task --session claude-3 --id B-16 --status "IN REVIEW" --verification "PR 73" --notes "Backlog/Reports/T-16 IV surface and volatility premium.md"
python3 coord.py claim --session claude-3 --id B-17 --name "Backlog T-17: Candlestick ML"
python3 coord.py task --session claude-3 --id B-17 --status "IN REVIEW" --verification "PR 76" --notes "Backlog/Reports/T-17 Candlestick ML.md"
python3 coord.py claim --session claude-3 --id B-18 --name "Backlog T-18: Convertible arb feasibility"
python3 coord.py task --session claude-3 --id B-18 --status "IN REVIEW" --verification "PR 77" --notes "Backlog/Reports/T-18 Convertible arb feasibility.md"
python3 coord.py claim --session claude-3 --id B-19 --name "Backlog T-19: Capital structure feasibility"
python3 coord.py task --session claude-3 --id B-19 --status "IN REVIEW" --verification "PR 78" --notes "Backlog/Reports/T-19 Capital structure feasibility.md"
```
