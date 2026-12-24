---
type: strategy-version
categories:
  - "[[Bot docs]]"
  - "[[Decisions]]"
updated: 2026-12-24
tags:
  - financial-brain-39
  - learning
role: rejected
family: day-trader (any kernel)
bot: day-trader
hypothesis:
---

# Strategy search-gap-aapl c4

> [!info] Role: **rejected**

## Specification

GAP kernel {"gap": 0.005, "mode": "go"} on AAPL: the best development-period (2016-2020) Sharpe of 5242 kernel x symbol combinations

## Parameters

| Parameter | Value |
|---|---|
| gap | 0.005 |
| mode | go |
| family | GAP |
| symbol | AAPL |

**Code:** kernel genotype 131 in tools/daytrade_kernels.py  
**Data:** daytrade_kernels@2026-12-02  


## Validation

| Measure | Value |
|---|---|
| dev_sharpe | 1.701 |
| combinations_searched | 5242 |
| deflated_sharpe_dev | 0.65 |
| validation Sharpe 2021-01-11 to 2022-12-30 | 0.2985 (champion 1.3323) |
| champion vs challenger | REJECT: validation Sharpe gain -1.03 below +0.10; the holdout was not touched |

## Limitations

- chosen as the maximum of a large search: selection bias expected

**Reason for this version:** Example E: what a broad search finds when it is judged on its own training data

## Risk

> [!note]- Risk
> No daily return track for this yet, so there is no risk card. Measurement only (`python -m tools.risk run`).

## Role changes

- 2026-12-04: rejected - REJECT: validation Sharpe gain -1.03 below +0.10; the holdout was not touched (CR-search-gap-aapl@c4@daytrade_kernels@2026-12-02)

Versions are never overwritten: a change is a new version with its own record.

Related: [[Champion vs Challenger]] · [[00 - Financial Brain 39.0 Trading Learning Command Center]]
