---
type: strategy-version
categories:
  - "[[Bot docs]]"
  - "[[Decisions]]"
updated: 2026-12-31
tags:
  - financial-brain-39
  - learning
role: experimental shadow trial
family: long-term rotation
bot: long-term
hypothesis: H-008
---

# Strategy core v1

> [!info] Role: **experimental shadow trial** · approved by the owner: hypothesis ledger H-008 marked alive (1 Dec 2026)

## Specification

Each month-end, rank 7 asset-class ETFs by the average of their 3-, 6- and 12-month returns and hold the top three that beat T-bills, inverse-volatility weighted, portfolio volatility capped at 22.34%, at most 80% in one ETF, the rest in T-bills; 10% no-trade band; halt at a 25% drawdown.

## Parameters

| Parameter | Value |
|---|---|
| universe | ["VOO", "IEFA", "IEF", "TLT", "VNQ", "GLDM", "PDBC"] |
| cash | SGOV |
| lookbacks_days | [63, 126, 252] |
| top_k | 3 |
| vol_cap | 0.2234 |
| max_single | 0.8 |
| no_trade_band | 0.1 |
| rebalance | month-end signal |
| halt_drawdown | 0.25 |

**Code:** 4927196 (12 Nov 2026), bot/strategies.py  
**Data:** daily adjusted closes 1986-2026 (data/history.csv, proxies before the ETFs existed)  
**Hypothesis:** [[H-008]]

## Validation

| Measure | Value |
|---|---|
| cagr_1987_2026 | 0.096 |
| worst_month_end_fall | -0.176 |
| walk_forward_family_sharpe_1999_2026 | [0.61, 0.6] |

## Limitations

- trailed the S&P 500 fund in 2017-2026 (+7.8% vs +13.9% a year in the ecosystem test)
- paper equity misses fund payouts (see L-003)

**Reason for this version:** the long-term rule of the one-quarter paper trial

## Risk

> [!warning] Risk (Long-term bot (paper)): outside range
> - Beta vs SPY: inside: 0.42 over the latest 24 days; backtest band -0.20 to 1.02, extremes -0.74 to 1.33 · low confidence (under 60 days)
> - CVaR 95% (1 day): inside: 2.2% over the latest 24 days; backtest band 0.4% to 2.4%, extremes 0.2% to 3.2% · low confidence (under 60 days)
> - Max drawdown: **OUTSIDE** (higher): 7.0% over the latest 24 days; backtest band 0.7% to 6.3%, extremes 0.2% to 12.3% · low confidence (under 60 days)
>
> | live paper account | |
> |---|---|
> | Period | 2026-11-12 to 2026-12-30 (24 days) · low confidence |
> | Volatility (log returns) | 0.99% a day · 15.8% a year |
> | Rolling 60-day volatility, latest | – (under 60 days) |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.95% · 1.75% · 1.76% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.25% · 2.42% · 2.46% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 2.19% · 2.16% · 2.21% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.29% · 2.75% · 2.86% |
> | Max drawdown | 7.0% (peak start of the record, low 2026-11-25, not recovered) |
> | Current drawdown | 3.1% (24 days below the peak at start of the record) |
> | Beta vs SPY · alpha a year (t) | 0.42 · -42.8% (-1.3) · R² 0.52 |
> | Rolling 126-day beta, latest | – (under 126 days) |
>
> | CORE backtest 1997-06 to 2026-11-11 | |
> |---|---|
> | Period | 1997-06-02 to 2026-11-11 (7409 days) |
> | Volatility (log returns) | 0.66% a day · 10.5% a year |
> | Rolling 60-day volatility, latest | 9.1% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.04% · 1.04% · 1.00% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.90% · 1.49% · 1.68% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.57% · 1.32% · 1.43% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.50% · 1.71% · 2.15% |
> | Max drawdown | 17.6% (peak 2015-01-26, low 2016-01-20, recovered 2018-01-03 after 493 trading days) |
> | Current drawdown | 2.9% (10 days below the peak at 2026-10-28) |
> | Beta vs SPY · alpha a year (t) | 0.18 · +8.1% (4.5) · R² 0.12 |
> | Rolling 126-day beta, latest | 0.54 |
>
> fund payouts the paper broker never credits (state/distributions.json) are added back from their ex-date, so a payout is not measured as a loss (lesson L-003)
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

## Role changes

- 2026-12-04: experimental shadow trial - Financial Brain 40.0 (ACT-long-term-1): did not meet the activation standard; runs every session without orders, judged on its pre-registered prospective criteria

Versions are never overwritten: a change is a new version with its own record.

Related: [[Champion vs Challenger]] · [[00 - Financial Brain 39.0 Trading Learning Command Center]]
