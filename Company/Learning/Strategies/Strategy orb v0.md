---
type: strategy-version
categories:
  - "[[Bot docs]]"
  - "[[Decisions]]"
updated: 2026-12-04
tags:
  - financial-brain-39
  - learning
role: retired
family: day-trader ORB
bot: day-trader
hypothesis: H-001
---

# Strategy orb v0

> [!info] Role: **retired**

## Specification

Opening-range breakout on SPY and QQQ separately: a 5-minute close outside the 09:30-09:45 range, stop at the far side, target 1.5x the range, flat by 15:55 New York.

## Parameters

| Parameter | Value |
|---|---|
| symbols | ["SPY", "QQQ"] |
| range | 09:30-09:45 |
| pair_confirmation | false |
| trend_filter | null |
| target_x_range | 1.5 |
| stop | far side of the range |
| flat_by | 15:55 |
| risk_usd | 76-236 until 21 Nov 2026, 500 from 22 Nov |
| second_same_direction | half risk from 24 Nov |
| no_new_entries_after | 15:00 |

**Code:** 78ae1e1 (16 Nov 2026) to def8a5f (24 Nov 2026), bot/daytrade_live.py  
**Data:** Alpaca SIP 5-minute bars, SPY and QQQ, 2016-2026 (tools/orb_research.py)  
**Hypothesis:** [[H-001]]

## Validation

| Measure | Value |
|---|---|
| trades | 5352 |
| avg_r | -0.021 |
| profit_factor | 0.96 |
| verdict | dead |

## Limitations

- single-symbol breakouts were a coin flip after costs

**Reason for this version:** the first live day-trading rule (paper)

Versions are never overwritten: a change is a new version with its own record.

Related: [[Champion vs Challenger]] · [[00 - Financial Brain 39.0 Trading Learning Command Center]]
