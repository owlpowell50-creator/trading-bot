---
type: strategy-version
categories:
  - "[[Bot docs]]"
  - "[[Decisions]]"
updated: 2026-12-24
tags:
  - financial-brain-39
  - learning
role: active paper policy
family: long-term baseline
bot: long-term
hypothesis:
---

# Strategy cash v1

> [!info] Role: **active paper policy** · approved by the owner: Financial Brain 40.0 instruction (chat, 4 Dec 2026 18:17 Rome): cash / no-trade paper policy when no strategy demonstrates sufficient evidence

## Specification

hold the T-bill cash fund (SGOV); the momentum rotation's month-end target is still computed and kept as a simulated shadow portfolio

## Parameters

| Parameter | Value |
|---|---|
| mode | cash |
| shadow | ["core@v1"] |

**Code:** bot/strategy_config.py, run.py cmd_daily, bot/shadow.py  
**Data:** None  


## Validation

| Measure | Value |
|---|---|

## Limitations

- T-bill return only; gives up any equity premium while no strategy meets the standard

**Reason for this version:** Financial Brain 40.0: no long-term candidate met the pre-registered standard. Best out-of-sample deflated Sharpe 0.870 (technology family) and 0.855 for the live rule's family against the 0.95 bar; the S&P 500 fund fell 51% (outside the 25% limit). The bot holds its T-bill cash fund; the momentum rotation continues as an experimental shadow portfolio (simulated from closing prices, no orders).

## Risk

> [!note]- Risk
> No daily return track for this yet, so there is no risk card. Measurement only (`python -m tools.risk run`).

Versions are never overwritten: a change is a new version with its own record.

Related: [[Champion vs Challenger]] · [[00 - Financial Brain 39.0 Trading Learning Command Center]]
