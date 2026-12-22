---
type: strategy-version
categories:
  - "[[Bot docs]]"
  - "[[Decisions]]"
updated: 2026-12-22
tags:
  - financial-brain-39
  - learning
role: rejected
family: day-trader ORB
bot: day-trader
hypothesis: H-006
---

# Strategy orb-pair v2b

> [!info] Role: **rejected**

## Specification

orb-pair@v1 with trend_filter = None (without the 20-day trend filter: more trades).

## Parameters

| Parameter | Value |
|---|---|
| symbols | ["SPY", "QQQ"] |
| range | 09:30-09:45 |
| pair_confirmation | true |
| trend_filter | null |
| target_x_range | 3.0 |
| stop | far side of the range |
| flat_by | 15:55 |
| risk_usd | 500 |
| second_same_direction | half risk |
| position_cap_x_equity | 2.0 |
| daily_risk_usd | 5000 |
| no_new_entries_after | 15:00 |

**Code:** kernel genotype 50 in tools/daytrade_kernels.py  
**Data:** daytrade_kernels@2026-12-02  
**Hypothesis:** [[H-006]]

## Validation

| Measure | Value |
|---|---|
| validation Sharpe 2021-01-11 to 2022-12-30 | 0.849 (champion 1.3323) |
| champion vs challenger | REJECT: validation Sharpe gain -0.48 below +0.10; the holdout was not touched |

## Limitations

- kernel replay at 1x notional per ETF, not the exact live sizing

**Reason for this version:** without the 20-day trend filter: more trades

## Risk

> [!note]- Risk
> No daily return track for this yet, so there is no risk card. Measurement only (`python -m tools.risk run`).

## Role changes

- 2026-12-04: rejected - REJECT: validation Sharpe gain -0.48 below +0.10; the holdout was not touched (CR-orb-pair@v2b@daytrade_kernels@2026-12-02)

Versions are never overwritten: a change is a new version with its own record.

Related: [[Champion vs Challenger]] · [[00 - Financial Brain 39.0 Trading Learning Command Center]]
