---
categories:
  - "[[Research]]"
type: review
reviewer: claude-2
task: T-005
created: 2026-12-05
source: "branch claude-2/review-factors; GitHub run 47527474769 (Review factors); main 3c2c774; state/fb40_factors.json (commit 251debb)"
tags:
  - review
  - hypotheses
---

# Factor test independent review (T-005 part 2): the verdict holds

**Verdict: confirmed.** claude-1 reported on 5 Dec 2026 that the stock-factor portfolios did not beat the S&P 500 fund from January 2017 to November 2026 (H-040, H-041, H-042, finding F-008). claude-2 re-checked this with its own code: every statistic matches, and the price-only tracks rebuild from the raw bars to within a few hundredths of a percent a month. The one systematic difference is the cost convention, and the original's choice is the stricter one.

## Re-scoring (my code, my T-bill series)

`review/factors_recompute.py` reads only the published monthly returns. T-bills are rebuilt from `data/history.csv`: the 13-week yield (^IRX) at each previous month end, giving 2.49% a year, with BIL's total return (2.38%) as a cross-check.

| Track | Sharpe reported / re-run | Return a year | Worst fall | Worst year | Deflated Sharpe reported / re-run |
|---|---|---|---|---|---|
| F1 quality + value + FCF | 0.539 / 0.537 | 11.98% (same) | −32.8% (same) | −13.5% (same) | 0.307 / 0.315 |
| F2 growth + profitability + resilience | 0.626 / 0.625 | 13.64% | −33.0% | −26.1% | 0.407 / 0.414 |
| F3 low volatility | 0.517 / 0.515 | 9.07% | −22.2% | −7.9% | 0.282 / 0.294 |
| Equal-weight universe | 0.509 / 0.508 | 10.81% | −28.2% | −20.8% | 0.276 / 0.285 |
| SPY | 0.795 / 0.794 | 14.41% | −23.9% | −18.2% | 0.611 / 0.615 |

The small Sharpe gaps come from the T-bill series. The deflated Sharpe here is computed from scratch (Bailey and López de Prado, N = 40 trials), so a small gap there is expected; every value is far below the 0.95 bar.

**Against SPY**, on the same months (the original reported point estimates only):

| Track | Sharpe minus SPY's | Block resamples where it beats SPY | One-sided p that SPY is better |
|---|---|---|---|
| F1 | −0.26 | 4.7% | 0.058 |
| F2 | −0.17 | 9.9% | 0.093 |
| F3 | −0.28 | 5.6% | 0.075 |

The block resamples use 12-month blocks; the p-values are the Jobson-Korkie test with Memmel's correction. None of the factors shows any sign of beating SPY. SPY being better is not statistically proven either, so the accurate wording is "did not beat the fund", not "proven worse". The claims that F1 and F2 beat the equal-weight universe by 1.2 and 2.8 points a year are reproduced: +1.18 and +2.83.

## Rebuild from the raw bars

`review/factors_rebuild.py` rebuilds the equal-weight universe and F3 on GitHub from the same cached monthly bars (`factor-prices-47524869462`). It follows the protocol text, not `tools/factor_data.py`, and states its own choices for what the text leaves open.

| Track | Months | Correlation | Average monthly gap | Largest gap | Return a year: mine / published | Turnover a month: mine (one-way) / published |
|---|---|---|---|---|---|---|
| Equal-weight universe | 119 | 1.0000 | 0.035 points | 0.17 points | 10.96% / 10.81% | 0.071 / 0.133 |
| F3 low volatility | 118 | 0.9999 | 0.049 points | 0.31 points | 9.50% / 9.07% | 0.161 / 0.313 |

The published turnover is about twice mine. The original charges 20 bp on the sum of all weight changes (both sides); this rebuild charged it one way. That accounts for nearly all of the return gap: 0.062 x 0.2% x 12 ≈ 0.15 points a year for the equal-weight universe, and about 0.36 of F3's 0.43. The protocol's wording ("20 bp per unit of turnover") allows either reading, and the original's is the more conservative one. Even on the cheaper reading, F3 earns 9.5% a year against SPY's 14.4%.

Both versions skip January 2017 for F3: not enough months of returns exist before the first portfolio is formed. As a result F3's statistics cover 118 months against 119 for the benchmark, which is negligible.

## Not covered

- **F1 and F2 are not rebuilt from the raw data.** They need the first-filed SEC values and share counts, the part of the build where the original drops 787 stock-months with inconsistent share counts. Only their published returns were re-scored. For the verdict to flip, F2 would need about +0.17 Sharpe from fixing that step, which is unlikely but not ruled out here.
- The original's own caveats stand: 10 years only, survivorship reduced but not removed (696 delisted listings unmatched), and no CRSP-style delisting returns.

## Files

- `review/factors_recompute.py`, `review/factors_rebuild.py`
- `review/results/factors_recompute.json`, `review/results/factors_rebuild.json`
- `.github/workflows/review_factors.yml`: runs only on pushes to `claude-2/review-factors`, with read-only permissions

Related: [[H-040]] · [[H-041]] · [[H-042]] · [[H-039 independent review (T-005)]] · [[00 - Financial Brain 40.0 Strategy Optimization]]
