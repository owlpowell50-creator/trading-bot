---
type: strategy-version
categories:
  - "[[Bot docs]]"
  - "[[Decisions]]"
updated: 2026-12-24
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

## Risk

> [!note] Risk (ORB rules, one-year replay (SPY and QQQ)): not judged
> - Beta vs SPY: not judged (no backtest range)
> - CVaR 95% (1 day): not judged (no backtest range)
> - Max drawdown: not judged (no backtest range)
>
> | one-year replay (learning only) | |
> |---|---|
> | Period | 2025-12-09 to 2026-12-08 (251 days) |
> | Volatility (log returns) | 0.18% a day · 2.9% a year |
> | Rolling 60-day volatility, latest | 3.7% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.25% · 0.30% · 0.29% |
> | VaR 99% (historical · parametric · Monte Carlo) | 0.31% · 0.42% · 0.44% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 0.29% · 0.37% · 0.39% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 0.35% · 0.48% · 0.57% |
> | Max drawdown | 4.2% (peak 2026-03-02, low 2026-11-04, not recovered) |
> | Current drawdown | 3.1% (195 days below the peak at 2026-03-02) |
> | Beta vs SPY · alpha a year (t) | -0.03 · -0.2% (-0.1) · R² 0.02 |
> | Rolling 126-day beta, latest | -0.04 |
>
> the replay is the only daily track of these rules, so there is no separate backtest range and nothing is flagged
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

Versions are never overwritten: a change is a new version with its own record.

Related: [[Champion vs Challenger]] · [[00 - Financial Brain 39.0 Trading Learning Command Center]]
