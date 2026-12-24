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
family: day-trader baseline
bot: day-trader
hypothesis:
---

# Strategy no-trade v1

> [!info] Role: **active paper policy** · approved by the owner: Financial Brain 40.0 instruction (chat, 4 Dec 2026 18:17 Rome): cash / no-trade paper policy when no strategy demonstrates sufficient evidence

## Specification

no new orders; anything open is still closed at 15:55; the strategies in `shadow` run as experiments without orders

## Parameters

| Parameter | Value |
|---|---|
| mode | no-trade |
| shadow | ["orb-pair@v1", "skill-pack@v1"] |

**Code:** bot/strategy_config.py, bot/daytrade_live.py  
**Data:** None  


## Validation

| Measure | Value |
|---|---|

## Limitations

- earns nothing: the paper account pays no interest on cash

**Reason for this version:** Financial Brain 40.0: no day-trading candidate met the pre-registered standard (FB40-PROTOCOL). Best out-of-sample deflated Sharpe 0.26 against the 0.95 bar; the live ORB pair rule failed the independent risk review (3 of 11 checks) and its walk-forward family track loses at double costs; the skill pack core loses on history. The ORB pair and the skill pack continue every session as experimental shadow trials (decisions journaled, no orders).

## Risk

> [!note]- Risk
> No daily return track for this yet, so there is no risk card. Measurement only (`python -m tools.risk run`).

Versions are never overwritten: a change is a new version with its own record.

Related: [[Champion vs Challenger]] · [[00 - Financial Brain 39.0 Trading Learning Command Center]]
