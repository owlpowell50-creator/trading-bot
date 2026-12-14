---
type: strategy-version
categories:
  - "[[Bot docs]]"
  - "[[Decisions]]"
updated: 2026-12-14
tags:
  - financial-brain-39
  - learning
role: experimental shadow trial
family: day-trader skill pack
bot: day-trader
hypothesis: H-007
---

# Strategy skill-pack v1

> [!info] Role: **experimental shadow trial**

## Specification

30 large US stocks, long only: a 5-minute close above the 09:30-09:45 high between 09:50 and 10:45, if the news check is clear and the time machine (42 past sessions) does not lean toward the stop; stop at mid-range, target 2R, flat by 15:55; $500 risk, position up to 1x, 3 trades a day.

## Parameters

| Parameter | Value |
|---|---|
| universe | 30 large US stocks |
| side | long |
| entry_window | 09:50-10:45 |
| stop | mid-range |
| target_r | 2.0 |
| max_trades_per_day | 3 |
| risk_usd | 500 |
| position_cap_x_equity | 1.0 |
| filters | ["news check", "time machine (42-session replay)"] |

**Code:** 83e50f6 (18 Nov 2026), bot/skill_trader.py  
**Data:** Alpaca 5-minute bars of the 30 stocks (the time machine replays 42 sessions at run time)  
**Hypothesis:** [[H-007]]

## Validation

| Measure | Value |
|---|---|
| mechanical_core_trades_2016_2026 | 8110 |
| mechanical_core_avg_r | -0.054 |
| filters | not replayable on history; under prospective test |

## Limitations

- the core without its filters loses on history (H-033)
- the filters have no validated record yet

**Reason for this version:** paper trial of a third-party breakout pipeline

## Risk

> [!note]- Risk
> No daily return track for this yet, so there is no risk card. Measurement only (`python -m tools.risk run`).

## Role changes

- 2026-12-04: experimental shadow trial - Financial Brain 40.0 (ACT-day-trader-1): did not meet the activation standard; runs every session without orders, judged on its pre-registered prospective criteria

Versions are never overwritten: a change is a new version with its own record.

Related: [[Champion vs Challenger]] · [[00 - Financial Brain 39.0 Trading Learning Command Center]]
