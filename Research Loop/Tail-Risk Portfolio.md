---
categories:
  - "[[Research]]"
type: research-note
updated: 2026-12-14
protocol: TRP-1
status: proposal-only
tags:
  - tail-risk
  - portfolio
  - research-loop
---

# Tail-Risk Portfolio

> [!warning] Proposal only
> Nothing here changes a live allocation. Blocked: version gate (tools/gate, PR 60) and approval list (bot/approval_list.py, PR 63) not merged. A change needs a strategy version through the version gate, Claude 3's and the Auditor's review, and the owner's approval on the approval list.

Minimum-CVaR weights (Rockafellar-Uryasev linear programme, CVXPY) against mean-variance, on the research loop's multi-asset ETFs (SPY, EFA, IEF, TLT, GLD, DBC, VNQ), long only, fully invested, no ETF above 80% (the locked limit from `bot/risk_lock.py`). Every month-end each rule sees only the past 756 trading days and is judged on the month after, with 10 bp per unit of turnover. Measures: tools/tailrisk/measures.py (same definitions as tools/risk/metrics.py, which is not merged yet). Protocol TRP-1 (sha256 `7ca393f4a031c01a`) was registered in `state/tailrisk/log.jsonl` before the run; holdout look: TRP-1-look-1 (the formal one).

## What was included, and what was not

- **Assets:** the seven multi-asset ETFs every loop strategy can hold since 2007 (QQQ left out: its file stops on 2026-11-11; BIL, the cash ETF, is the Sharpe hurdle, not an asset, so the minimum-risk portfolios are not simply 80% cash).
- **Strategies:** none survive the evidence pipeline (the overfitting audit, PR 68, reads all 18 tested families as noise), so there is no surviving strategy to allocate to. The rejected ones are left out: their parameters were chosen on 2007-2020, so walk-forward weights on their tracks would be look-ahead. `core@v1`, the long-term bot's grandfathered rule, is run as a sleeve in a separate variant for information only (its rule was also picked with hindsight, and its look-through ETF weights are not checked against the 80% cap).

## Result (out of sample, 2010-08-02 to 2025-11-28, development + validation + holdout pooled)

| Portfolio | Return/yr | Volatility | VaR95 day | CVaR95 day | Max drawdown | Sharpe | Turnover/yr (whole run) |
|---|---|---|---|---|---|---|---|
| min-CVaR | 4.3% | 5.4% | 0.54% | 0.80% | 16.5% | 0.57 | 0.48 |
| min-variance | 4.1% | 5.3% | 0.54% | 0.79% | 16.8% | 0.54 | 0.25 |
| min-CVaR @ EW return | 5.4% | 6.0% | 0.60% | 0.91% | 18.5% | 0.68 | 1.40 |
| mean-variance @ EW return | 5.2% | 6.0% | 0.61% | 0.91% | 16.9% | 0.66 | 1.23 |
| equal weight | 6.8% | 9.1% | 0.87% | 1.35% | 19.5% | 0.63 | 0.31 |
| 60/40 SPY/IEF | 9.9% | 9.8% | 0.91% | 1.48% | 21.3% | 0.88 | 0.20 |
| SPY | 14.7% | 17.2% | 1.63% | 2.62% | 33.7% | 0.81 | 0.00 |

- **Minimum-risk pair:** min-CVaR minus min-variance CVaR95 = 0.009% a day, 95% interval -0.002% to 0.020% (block bootstrap; 5% of draws below zero).
- **Matched-return pair:** 0.006% a day, 95% interval -0.006% to 0.021% (16% below zero).
- **Verdict:** no reliable difference in worst-5%-day loss between min-CVaR and min-variance (gap 0.009% a day, interval -0.002% to 0.020%); return difference +0.16% a year. Research result only; no strategy, no live change.

## By window

**development** (2010-08-02 to 2020-12-31)

| Portfolio | Return/yr | Volatility | VaR95 day | CVaR95 day | Max drawdown | Sharpe | Turnover/yr (whole run) |
|---|---|---|---|---|---|---|---|
| min-CVaR | 5.6% | 4.4% | 0.42% | 0.66% | 7.4% | 1.15 | 0.48 |
| min-variance | 5.7% | 4.4% | 0.43% | 0.65% | 7.6% | 1.17 | 0.25 |
| min-CVaR @ EW return | 6.0% | 5.0% | 0.49% | 0.75% | 6.8% | 1.10 | 1.40 |
| mean-variance @ EW return | 5.9% | 5.0% | 0.50% | 0.75% | 7.2% | 1.08 | 1.23 |
| equal weight | 6.6% | 8.7% | 0.76% | 1.31% | 19.5% | 0.74 | 0.31 |
| 60/40 SPY/IEF | 10.7% | 9.3% | 0.83% | 1.41% | 18.9% | 1.10 | 0.20 |
| SPY | 14.7% | 17.1% | 1.61% | 2.66% | 33.7% | 0.86 | 0.00 |

**validation** (2021-01-04 to 2022-12-30)

| Portfolio | Return/yr | Volatility | VaR95 day | CVaR95 day | Max drawdown | Sharpe | Turnover/yr (whole run) |
|---|---|---|---|---|---|---|---|
| min-CVaR | -5.4% | 7.5% | 0.74% | 1.10% | 16.5% | -0.80 | 0.48 |
| min-variance | -5.4% | 7.5% | 0.74% | 1.09% | 16.8% | -0.79 | 0.25 |
| min-CVaR @ EW return | -5.8% | 9.1% | 1.05% | 1.35% | 18.5% | -0.68 | 1.40 |
| mean-variance @ EW return | -5.4% | 8.9% | 0.98% | 1.31% | 16.9% | -0.65 | 1.23 |
| equal weight | -0.1% | 11.0% | 1.17% | 1.52% | 18.9% | -0.01 | 0.31 |
| 60/40 SPY/IEF | -2.1% | 12.5% | 1.36% | 1.81% | 21.3% | -0.16 | 0.20 |
| SPY | 2.6% | 19.5% | 2.06% | 2.82% | 24.5% | 0.20 | 0.00 |

**holdout** (2023-01-03 to 2025-11-28)

| Portfolio | Return/yr | Volatility | VaR95 day | CVaR95 day | Max drawdown | Sharpe | Turnover/yr (whole run) |
|---|---|---|---|---|---|---|---|
| min-CVaR | 6.5% | 6.6% | 0.66% | 0.87% | 7.8% | 0.28 | 0.48 |
| min-variance | 5.4% | 6.4% | 0.65% | 0.85% | 7.9% | 0.12 | 0.25 |
| min-CVaR @ EW return | 11.5% | 6.9% | 0.65% | 0.88% | 5.0% | 0.94 | 1.40 |
| mean-variance @ EW return | 10.7% | 6.8% | 0.64% | 0.86% | 5.0% | 0.84 | 1.23 |
| equal weight | 12.3% | 9.0% | 0.87% | 1.26% | 8.7% | 0.81 | 0.31 |
| 60/40 SPY/IEF | 15.6% | 9.7% | 0.88% | 1.31% | 10.6% | 1.06 | 0.20 |
| SPY | 23.7% | 15.4% | 1.43% | 2.13% | 18.8% | 1.15 | 0.00 |

**replay** (2025-12-01 to 2026-12-09)

| Portfolio | Return/yr | Volatility | VaR95 day | CVaR95 day | Max drawdown | Sharpe | Turnover/yr (whole run) |
|---|---|---|---|---|---|---|---|
| min-CVaR | 4.9% | 4.7% | 0.46% | 0.75% | 2.6% | 0.35 | 0.48 |
| min-variance | 4.0% | 4.4% | 0.50% | 0.68% | 2.7% | 0.17 | 0.25 |
| min-CVaR @ EW return | 0.5% | 8.1% | 0.84% | 1.29% | 8.1% | -0.30 | 1.40 |
| mean-variance @ EW return | 0.5% | 8.2% | 0.90% | 1.28% | 8.2% | -0.30 | 1.23 |
| equal weight | 6.2% | 9.1% | 0.97% | 1.32% | 8.4% | 0.34 | 0.31 |
| 60/40 SPY/IEF | 3.0% | 9.5% | 0.98% | 1.34% | 7.0% | 0.01 | 0.20 |
| SPY | 6.5% | 14.9% | 1.50% | 2.16% | 11.5% | 0.28 | 0.00 |

## Variant with the core@v1 sleeve (information only, pooled)

| Portfolio | Return/yr | Volatility | VaR95 day | CVaR95 day | Max drawdown | Sharpe | Turnover/yr (whole run) |
|---|---|---|---|---|---|---|---|
| min-CVaR | 4.3% | 5.3% | 0.54% | 0.79% | 16.6% | 0.58 | 0.55 |
| min-variance | 4.5% | 5.4% | 0.54% | 0.79% | 16.6% | 0.60 | 0.32 |
| min-CVaR @ EW return | 5.5% | 5.9% | 0.58% | 0.89% | 16.3% | 0.71 | 1.58 |
| mean-variance @ EW return | 5.4% | 6.0% | 0.58% | 0.90% | 15.0% | 0.70 | 1.37 |
| equal weight | 6.9% | 8.8% | 0.84% | 1.32% | 17.9% | 0.66 | 0.29 |

## Efficient frontiers (2007-07-03..2020-12-31, in sample, descriptive)

![[Tail-Risk Frontier CVaR.svg]]

![[Tail-Risk Frontier Volatility.svg]]

The same charts are on the HTML page ([[Tail-Risk Portfolio.html]]) and on the research-loop dashboard (card *Tail-risk portfolio*). Each min-CVaR point is at least as good as the mean-variance point of the same return on CVaR, and the reverse on volatility, by construction; the gap between the curves is how much the two risk measures disagree on these assets.

## Proposed weights (rule applied at 2026-11-30, the latest month-end)

- min-CVaR: IEF 80%, DBC 13%, SPY 7%
- min-variance: IEF 78%, DBC 14%, SPY 8%
- min-CVaR @ EW return: IEF 38%, SPY 33%, DBC 17%, GLD 11%
- mean-variance @ EW return: IEF 38%, SPY 32%, DBC 18%, GLD 12%

Limit check (`bot.risk_lock.clip_weights`): inside the limits.

## Flags

- min-CVaR: out-of-sample max drawdown 16.5% is beyond the 8% kill-switch drawdown (that limit is the day trader's; the long-term halt is 25%)
- min-variance: out-of-sample max drawdown 16.8% is beyond the 8% kill-switch drawdown (that limit is the day trader's; the long-term halt is 25%)
- min-CVaR @ EW return: out-of-sample max drawdown 18.5% is beyond the 8% kill-switch drawdown (that limit is the day trader's; the long-term halt is 25%)
- mean-variance @ EW return: out-of-sample max drawdown 16.9% is beyond the 8% kill-switch drawdown (that limit is the day trader's; the long-term halt is 25%)

## How to rerun

`python -m tools.tailrisk run` (needs `pip install cvxpy`), `python -m tools.tailrisk status`, `python -m tools.tailrisk verify`. PLAYBOOK section *Tail-risk portfolio construction*.

Related: [[00 - Research Loop]] · [[Risk Scorecard]] · [[02 - Risk Limits]]
