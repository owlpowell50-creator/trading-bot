---
categories:
  - "[[Research]]"
  - "[[Hypotheses]]"
created: 2026-12-14
verdict: insufficient evidence
protocol: 1344bbb7fc73e510
tags: [research-loop, statistical-arbitrage]
---
# Statistical arbitrage across S&P 500 stocks

> [!failure] Verdict: **insufficient evidence**
> min_track_record_confidence: the track has 4634 days; its Sharpe ratio needs 92427 to be told from zero at 95% confidence; dsr_family_min: deflated Sharpe at 6 family trial(s) >= threshold (value 0.17570063473047287, threshold 0.95); dsr_global_min: deflated Sharpe at 668 global trial(s) >= threshold (value 0.0028002008212988927, threshold 0.95)
> Research only. This book needs short selling, which the paper accounts' locked limits forbid (`bot/risk_lock.py`: long only), so it could not be run on paper even if it passed. Nothing here is promoted: a survivor would only be a candidate for Claude 3's and the Auditor's review and Oliver's decision.

**In plain words.** The idea works before costs and not after them. In 2007-2020 the hedged book earned about 3.6% a year over cash before costs, and trading and borrowing took 2.5% of it (after 2020: 2.1% earned, 2.5% costs), because the signal lives for days (median half-life 4.2 days) and so the book turns over about 38 times its capital a year. What is left (Sharpe 0.09 against SPY's 0.54) cannot be told from luck, does not survive doubled costs, and shrinks to nothing above about $1M of capital. The market neutrality did work: beta to SPY 0.03. The pipeline's word is "insufficient evidence" only because a Sharpe this close to zero would need decades more data to judge; on every performance line it fails.

## What was tested

Oliver's request of 14 Dec 2026: extend pairs trading into statistical arbitrage across many stocks. Coded from Avellaneda and Lee (2010), *Statistical arbitrage in the US equities market* (Quantitative Finance 10(7); SSRN 1153505), our reading. Code `tools/statarb/`, tests `tests/test_statarb.py`.

1. **Universe**: S&P 500 members on each day (point-in-time list since 1996 from the MIT-licensed GitHub repository fja05680/sp500), price at least $5 and median dollar volume at least $5M in the previous month.
2. **Residual returns**, each day from the last 60 days only: `etf` = regression on SPY and the stock's sector SPDR made orthogonal to SPY; `pca` = regression on the top 15 eigenportfolios of the 252-day correlation matrix. Sectors are assigned statistically each month (the SPDR whose market-removed returns correlate best over the previous year); against today's GICS sectors they agree for 71% of 474 current members.
3. **Ornstein-Uhlenbeck** fit to the running sum of the residuals (AR(1)); s-score = distance from the fitted mean in equilibrium standard deviations. Only stocks with a mean-reversion time under 30 trading days may open.
4. **Trades**: buy when s < -entry, short when s > +entry; close a long when s > -0.50, a short when s < +0.75. 1% of capital per stock, at most 50 longs and 50 shorts. **Hedge**: every day SPY and the nine sector SPDRs are set to minus each holding's betas, so the book is market- and sector-neutral before the fact; the rest of the capital sits in T-bills (BIL).
5. **Costs**: half-spread by liquidity tier (2-15 bp), square-root market impact, sell fees, short borrow 30-100 bp a year on stocks and 30 bp on ETFs (`tools/statarb/costs.py`, shared with the pairs thread). Costed at $1M of capital; capacity re-prices the same trades at other sizes.
6. **Choice**: the grid is factor model (etf, pca) x entry level (1.0, 1.25, 1.5) = 6 books. Each year from 2010 to 2020 uses the point with the best smoothed Sharpe on the years before; frozen after 2020. Walk-forward picks: 2010: method=etf,s_open=1.5, 2011: method=etf,s_open=1.5, 2012: method=etf,s_open=1.5, 2013: method=etf,s_open=1.5, 2014: method=etf,s_open=1.5, 2015: method=etf,s_open=1.5, 2016: method=etf,s_open=1.5, 2017: method=etf,s_open=1.5, 2018: method=etf,s_open=1.5, 2019: method=etf,s_open=1.5, 2020: method=etf,s_open=1.5. Frozen: **method=etf,s_open=1.5**. Validation 2021-2022 and the holdout Jan 2023 to 28 Nov 2025 chose nothing.

## Results (walk-forward track, net of all costs)

The track uses the paper's own setting (pca, entry 1.25) until 2009 and the walk-forward pick after; Sharpe as the evidence harness computes it.

| | Strategy | SPY |
|---|---|---|
| Period | 2007-07-02 to 2025-11-28 | same days |
| CAGR | 1.5% | 10.6% |
| Sharpe | 0.09 | 0.54 |
| Worst fall | -12.9% | -55.2% |
| Sharpe, development | 0.16 | 0.49 |
| Sharpe, validation | -0.48 | 0.15 |
| Sharpe, holdout | 0.24 | 1.13 |

Deflated Sharpe: 0.176 counting this family's 6 trials, 0.003 counting all 668 trials in the repository (the bar is 0.95). Probability of backtest overfitting over the 6 books: 0.51.

Every grid point (each its own book, whole period 2007-07 to 2025-11, Sharpe over cash):

| Grid point | Sharpe 2007-2020 | Sharpe all | CAGR all | Gross CAGR (before costs) | Worst fall |
|---|---|---|---|---|---|
| method=etf,s_open=1.0 | 0.14 | 0.04 | 1.4% | 4.5% | -15.9% |
| method=etf,s_open=1.25 | 0.23 | 0.10 | 1.7% | 4.6% | -12.4% |
| method=etf,s_open=1.5 | 0.26 | 0.17 | 1.9% | 4.5% | -14.6% |
| method=pca,s_open=1.0 | 0.03 | -0.09 | 0.9% | 4.3% | -14.8% |
| method=pca,s_open=1.25 | -0.02 | -0.13 | 0.8% | 4.0% | -13.1% |
| method=pca,s_open=1.5 | 0.14 | -0.02 | 1.2% | 4.0% | -10.5% |

Parameter surface: broad plateau (plateau share 0.33).

### Why the pipeline said so

- min_track_record_confidence: the track has 4634 days; its Sharpe ratio needs 92427 to be told from zero at 95% confidence
- dsr_family_min: deflated Sharpe at 6 family trial(s) >= threshold (value 0.17570063473047287, threshold 0.95)
- dsr_global_min: deflated Sharpe at 668 global trial(s) >= threshold (value 0.0028002008212988927, threshold 0.95)
- sharpe_gain_vs_benchmark_min: Sharpe minus the benchmark's Sharpe >= threshold (value -0.454254815807348, threshold 0.1)
- sharpe_diff_ci_level: lower end of the 95% block-bootstrap interval of the Sharpe difference > 0 (value -1.0551367105526066, threshold 0.0)
- sharpe_at_double_costs_above: Sharpe at twice the stated cost > threshold (value -0.5868290705054444, threshold 0.0)
- risk_review_must_pass: failed model risk / overfitting; operational

## The measures Oliver asked for

| | 2007-2020 | 2021 to Nov 2025 |
|---|---|---|
| Half-life at entry, median (days) | 4.17 | 4.13 |
| Half-life at entry, 25-75% | 2.77-6.36 | 2.75-6.24 |
| Holding period, median (days) | 9.00 | 9.00 |
| Round trips per year | 1910 | 2116 |
| Average longs / shorts held | 45 / 38 | 49 / 46 |
| Stock turnover per year (x capital) | 38.24 | 42.41 |
| Hedge turnover per year (x capital) | 29.55 | 31.51 |
| Earned over cash before costs (bp of capital a year) | 362 | 213 |
| Trading costs (bp of capital a year) | 236 | 228 |
| Borrow (bp of capital a year) | 18 | 20 |
| Hit rate (price moved the traded way) | 56.1% | 54.4% |

**Beta** (daily excess return on SPY's, the risk scorecard's measure until that thread's module lands): 0.031 (standard error 0.003) over the whole track, 0.006 in the holdout; rolling 126-day beta between -0.04 and 0.12; correlation with SPY 0.15. Largest sector-ETF beta (made orthogonal to SPY): 0.026. Yearly betas: 2007 -0.00, 2008 0.03, 2009 0.00, 2010 0.01, 2011 0.03, 2012 0.00, 2013 -0.00, 2014 0.03, 2015 0.03, 2016 0.04, 2017 0.04, 2018 0.01, 2019 0.01, 2020 0.07, 2021 0.06, 2022 0.06, 2023 0.03, 2024 -0.03, 2025 0.01.

**Capacity** (the frozen pick's book over the whole period, same trades re-priced; impact grows with the square root of trade size over dollar volume):

| Capital | CAGR | Sharpe over cash |
|---|---|---|
| $100k | 2.3% | 0.26 |
| $1M | 1.9% | 0.17 |
| $10M | 0.6% | -0.15 |
| $100M | -3.6% | -1.14 |
| $1B | -15.5% | -4.29 |
| $250M | -6.9% | -1.99 |
| $50M | -1.8% | -0.72 |
| $500M | -10.6% | -2.95 |

Largest capital keeping at least half the $1M Sharpe: $1M. At $1M a trade is a median 0.0060% of the stock's daily dollar volume (95th percentile 0.022%).

**Risk scorecard** (measures from tools/risk/metrics.py (risk scorecard thread, branch claude/project-thread-ckssmd at 14fb9344)): beta 0.028 (alpha 1.3% a year, t 1.37, R-squared 0.019); in the holdout beta 0.005; rolling 126-day beta -0.06 to 0.14; volatility 4.0% a year (SPY 20.0%); max drawdown 12.9% from 2009-08-11 to 2020-03-18.

**Overfitting audit**: the evidence harness's deflated Sharpe (above), probability of backtest overfitting 0.51 over the 6 books (0.5 = the in-sample best is no better than a coin flip out of sample), and the minimum track record. The overfitting-audit thread's extra checks were not on any branch when this ran.

## What could make these numbers wrong

- **Survivorship**: 18.0% of S&P 500 member-days from 2007 to 2025 have no prices (250 tickers: mostly companies taken over or bankrupt, which Yahoo no longer serves). The book never sees them, so it never shorted a stock into a takeover premium and never held one into bankruptcy. Direction of the bias for a long/short book: unknown.
- A ticker later reused by another company carries the later company's prices on the earlier dates.
- Hard-to-borrow fees (5-50% a year on some names), recalls and the uptick rule are not in free data; the 2x and 3x cost stresses are the only cover.
- The paper's sample ended in 2007 and it reported the edge shrinking after 2002; we start in mid-2007.
- The 2007-2025 market has been studied by many earlier tests in this repository (every trial is counted in the deflated Sharpe).

**Dec 2025 onward (replay only, decides nothing)**: 2025-12-01 to 2026-12-11, strategy 6.4%, SPY 4.3%.

## Status

Hypothesis ledger: testing (only Oliver marks anything alive). Experiment memory: `loop:statarb:residual-ou@v1:1344bbb7fc73e510`. Protocol `1344bbb7fc73e510` on `state/evidence/registry.jsonl`.

See also: [[00 - Research Loop]] · [[Strategy Library]] · [[PLAYBOOK]]
