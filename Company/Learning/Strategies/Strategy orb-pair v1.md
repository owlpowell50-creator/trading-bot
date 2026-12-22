---
type: strategy-version
categories:
  - "[[Bot docs]]"
  - "[[Decisions]]"
updated: 2026-12-22
tags:
  - financial-brain-39
  - learning
role: experimental shadow trial
family: day-trader ORB
bot: day-trader
hypothesis: H-006
---

# Strategy orb-pair v1

> [!info] Role: **experimental shadow trial** · approved by the owner: hypothesis ledger H-006 marked alive (2 Dec 2026)

## Specification

SPY and QQQ must both close a 5-minute bar outside their 09:30-09:45 range the same way, each on that side of its 20-day average; stop at the far side, target 3x the range, flat by 15:55; $500 risk, half on a second same-direction trade, position up to 2x the account, $5,000 a day, no entries after 15:00.

## Parameters

| Parameter | Value |
|---|---|
| symbols | ["SPY", "QQQ"] |
| range | 09:30-09:45 |
| pair_confirmation | true |
| trend_filter | 20-day average |
| target_x_range | 3.0 |
| stop | far side of the range |
| flat_by | 15:55 |
| risk_usd | 500 |
| second_same_direction | half risk |
| position_cap_x_equity | 2.0 |
| daily_risk_usd | 5000 |
| no_new_entries_after | 15:00 |

**Code:** 1ef9def + 98f7b1a (27 Nov 2026), bot/daytrade_live.py  
**Data:** Alpaca SIP 5-minute bars, SPY and QQQ, 2016-01-04 to 2026-12-02 (research-data branch, 3 Dec 2026)  
**Hypothesis:** [[H-006]]

## Validation

| Measure | Value |
|---|---|
| trades | 2368 |
| avg_r | 0.083 |
| deflated_avg_r | 0.027 |
| variants_tried | 57 |
| last_30pct_avg_r | 0.144 |
| double_cost_avg_r | 0.089 |
| walk_forward_sharpe_2017_2026 | 0.67 |

## Limitations

- chosen on the same 2016-2026 history (in-sample)
- first half 2016-2020 flat (+0.002R)

**Reason for this version:** pair confirmation and the trend filter beat single-symbol breakouts in both halves of the history

## Risk

> [!note]- Risk
> No daily return track for this yet, so there is no risk card. Measurement only (`python -m tools.risk run`).

## Role changes

- 2026-12-04: experimental shadow trial - Financial Brain 40.0 (ACT-day-trader-1): did not meet the activation standard; runs every session without orders, judged on its pre-registered prospective criteria

Versions are never overwritten: a change is a new version with its own record.

Related: [[Champion vs Challenger]] · [[00 - Financial Brain 39.0 Trading Learning Command Center]]
