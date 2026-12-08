---
type: strategy-version
categories:
  - "[[Bot docs]]"
  - "[[Decisions]]"
updated: 2026-12-08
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

## Role changes

- 2026-12-04: experimental shadow trial - Financial Brain 40.0 (ACT-long-term-1): did not meet the activation standard; runs every session without orders, judged on its pre-registered prospective criteria

Versions are never overwritten: a change is a new version with its own record.

Related: [[Champion vs Challenger]] · [[00 - Financial Brain 39.0 Trading Learning Command Center]]
