---
categories:
  - "[[Research]]"
generated: 2026-12-23T12:47:36Z
source: python -m tools.loop overfit (tools/loop/overfit.py); do not edit by hand
---
# Overfitting check

> [!info] Research only. The audit judges how far a back-test can be believed; it chooses no rule and trades nothing.

Three rules ([[PLAYBOOK]] section 29): don't fit to noise, test once, count the tries. Also: how each strategy did when the market changed. Dashboard: *Overfitting check* in [[Research Loop Dashboard.html]].

## The whole loop

- Rules tried by the loop (every grid point of every version): **473** in 29 families.
- Tries counted repository-wide: **247754** (247733 on the registries + 21 extra holdout looks).
- Best in-sample Sharpe of all of them (2007-2020, over cash): 1.21 (loop:min_var).
- The same search on noise: p = 0.19 (shuffled days), 1.00 (random walk). A p above 0.05 means the loop's best rule is no better than the best rule on random data.
- Probability of backtest overfitting over all loop rules (build period, CSCV): 0.31.
- The bar at 247754 tries: an in-sample Sharpe of 1.70 before the deflated Sharpe reaches 0.95.

How the bar rises with the tries (14 years of daily data, normal returns):

| tries | Sharpe needed |
|---|---|
| 1 | 0.45 |
| 10 | 0.88 |
| 100 | 1.14 |
| 1000 | 1.33 |
| 10000 | 1.50 |

## Per strategy

| strategy | ver | verdict | tries (family / global) | Sharpe in / out | DSR global | PBO | noise p (shuffle / walk) | holdout looks |
|---|---|---|---|---|---|---|---|---|
| asset_growth | 1 | looks like noise | 12 / 247754 | 0.73 / 0.45 | 0.05 | 0.54 | 0.10 / 1.00 | 1 |
| bll_ma | 1 | looks like noise | 12 / 247754 | 0.60 / 0.98 | 0.03 | 0.48 | 0.10 / 0.10 | 1 |
| country_mom | 3 | looks like noise | 51 / 247754 | 0.30 / -0.05 | 0.00 | 0.54 | 0.38 / 0.62 | 4 |
| country_reversal | 1 | looks like noise | 17 / 247754 | 0.19 / 0.91 | 0.00 | 0.42 | 0.29 / 0.43 | 2 |
| credit_lead | 1 | looks like noise | 9 / 247754 | 0.65 / 0.56 | 0.00 | 0.30 | 0.10 / 0.14 | 2 |
| donchian | 1 | looks like noise | 12 / 247754 | 0.64 / 0.59 | 0.01 | 0.10 | 0.33 / 0.57 | 1 |
| gross_profit | 1 | looks like noise | 12 / 247754 | 0.94 / 0.69 | 0.13 | 0.45 | 0.24 / 1.00 | 1 |
| halloween | 1 | looks like noise | 1 / 247754 | 0.46 / 0.54 | 0.00 | – | 0.29 / 0.38 | 1 |
| high52 | 1 | looks like noise | 17 / 247754 | 0.56 / 0.34 | 0.01 | 0.14 | 0.05 / 0.14 | 2 |
| ibs | 1 | not significant after 247754 tries | 13 / 247754 | 0.67 / 0.81 | 0.09 | 0.18 | 0.05 / 0.05 | 2 |
| industry_lead | 2 | looks like noise | 20 / 247754 | 0.68 / 0.91 | 0.06 | 0.60 | 0.14 / 0.29 | 3 |
| intermediate_mom | 1 | looks like noise | 10 / 247754 | 0.21 / 0.59 | 0.00 | 0.64 | 0.29 / 0.33 | 2 |
| low_beta_sectors | 1 | looks like noise | 13 / 247754 | 0.58 / 0.32 | 0.01 | 0.53 | 0.10 / 0.43 | 2 |
| min_var | 3 | looks like noise | 39 / 247754 | 0.66 / -0.06 | 0.01 | 0.11 | 0.19 / 0.52 | 4 |
| oil_signal | 1 | looks like noise | 13 / 247754 | 0.51 / 1.12 | 0.01 | 0.07 | 0.62 / 0.71 | 2 |
| pead | 1 | looks like noise | 9 / 247754 | 0.52 / 0.81 | 0.01 | 0.48 | 0.71 / 1.00 | 1 |
| polaris_rotation | 2 | looks like noise | 17 / 247754 | 0.55 / 0.52 | 0.01 | 0.92 | 0.10 / 0.19 | 2 |
| polaris_tactical | 4 | not significant after 247754 tries | 27 / 247754 | 0.65 / 0.63 | 0.04 | 0.24 | 0.05 / 0.05 | 4 |
| risk_parity | 1 | looks like noise | 8 / 247754 | 0.61 / 0.77 | 0.01 | 0.77 | 0.43 / 0.76 | 1 |
| seasonality | 2 | looks like noise | 26 / 247754 | 0.48 / 0.58 | 0.01 | 0.56 | 0.10 / 0.38 | 3 |
| sector_mom_ma | 1 | looks like noise | 13 / 247754 | 0.70 / 0.46 | 0.03 | 0.70 | 0.10 / 0.14 | 2 |
| term_spread | 1 | looks like noise | 9 / 247754 | 0.54 / -0.07 | 0.00 | 0.02 | 0.14 / 0.67 | 2 |
| three_ma | 1 | looks like noise | 13 / 247754 | 0.40 / 1.26 | 0.02 | 0.36 | 0.10 / 0.38 | 2 |
| trend_broad | 2 | looks like noise | 26 / 247754 | 0.71 / 0.50 | 0.03 | 0.24 | 0.10 / 0.43 | 3 |
| tsmom | 1 | looks like noise | 15 / 247754 | 0.55 / 0.30 | 0.01 | 0.49 | 0.19 / 0.48 | 1 |
| user_e_956e9d7d | 1 | looks like noise | 1 / 247754 | 0.00 / 1.03 | 0.00 | – | 0.62 / 0.74 | 1 |
| vix_reversal | 1 | looks like noise | 13 / 247754 | 0.20 / 0.57 | 0.00 | 0.70 | 0.71 / 0.52 | 2 |
| vix_ts | 1 | looks like noise | 13 / 247754 | 0.41 / 0.96 | 0.00 | 0.82 | 0.05 / 0.24 | 2 |
| volmanaged | 3 | looks like noise | 62 / 247754 | 0.60 / 0.71 | 0.03 | 0.90 | 0.14 / 0.19 | 3 |

## After the market changed

Strategy minus SPY in each phase of every SPY fall of 15% or more (calm = 126 days before the peak, crash = peak to low, after = 126 days after the low). A fall counts from the last peak, so 2011 sits inside the 2007-2012 episode (SPY's total return regained its 2007 peak only in 2012). Falls after 2020 are in the validation or holdout years.

| strategy | calm | crash | after | lost less than SPY in the crash |
|---|---|---|---|---|
| asset_growth | -3.2% | +13.3% | -13.5% | 3/5 |
| bll_ma | -2.1% | +20.5% | -28.7% | 5/5 |
| country_mom | -8.6% | +25.2% | -33.0% | 5/5 |
| country_reversal | -8.3% | +17.4% | -13.3% | 4/5 |
| credit_lead | -5.9% | +15.7% | -27.6% | 4/5 |
| donchian | -9.3% | +28.8% | -29.3% | 5/5 |
| gross_profit | +0.7% | +10.8% | -9.6% | 3/5 |
| halloween | -6.3% | +12.0% | -19.1% | 5/5 |
| high52 | -1.6% | +8.4% | -10.0% | 5/5 |
| ibs | -9.1% | +33.2% | -19.9% | 5/5 |
| industry_lead | -8.5% | +30.1% | -33.2% | 5/5 |
| intermediate_mom | -6.9% | +4.2% | -4.5% | 4/5 |
| low_beta_sectors | -3.6% | +12.1% | -14.8% | 5/5 |
| min_var | -9.3% | +32.0% | -34.5% | 5/5 |
| oil_signal | -1.4% | +6.0% | -9.4% | 5/5 |
| pead | -3.8% | +16.3% | -18.2% | 4/5 |
| polaris_rotation | -7.6% | +23.6% | -27.4% | 5/5 |
| polaris_tactical | -7.2% | +29.7% | -33.7% | 5/5 |
| risk_parity | -7.3% | +21.4% | -22.9% | 5/5 |
| seasonality | -1.8% | +12.8% | -12.5% | 4/5 |
| sector_mom_ma | -2.5% | +21.4% | -27.7% | 4/5 |
| term_spread | -10.2% | +31.2% | -33.9% | 5/5 |
| three_ma | -4.1% | +26.1% | -32.8% | 5/5 |
| trend_broad | -8.1% | +26.7% | -30.4% | 5/5 |
| tsmom | -8.9% | +27.0% | -29.3% | 5/5 |
| user_e_956e9d7d | -9.9% | +27.4% | -31.1% | 5/5 |
| vix_reversal | -6.4% | +14.7% | -20.6% | 5/5 |
| vix_ts | -1.8% | +10.8% | -18.9% | 5/5 |
| volmanaged | -6.8% | +27.7% | -32.2% | 5/5 |

Falls found: 2007-10-09 to 2009-03-09 (-55%, build); 2018-09-20 to 2018-12-24 (-19%, build); 2020-02-19 to 2020-03-23 (-34%, build); 2022-01-03 to 2022-10-12 (-24%, validation); 2025-02-19 to 2025-04-08 (-19%, holdout).

## Method

- Noise: 20 datasets of each kind per family, made from the build period only (shuffled days with the cross-section kept; correlated normal random walks with each series' own mean and volatility). p = (1 + noise winners at or above the real winner) / (1 + draws). Seed 73.
- Holdout: every look is in `state/loop/holdout_looks.jsonl` (hash chain, `python -m tools.loop overfit verify`). The 12 Dec 2026 hunt's quick checks are recorded as informal looks with time_known false; patched versions are second looks. From now on the pipeline refuses a second look by the same version, adds one declared trial for any later look at an idea's holdout, and never passes it.
- Thresholds: noise p above 0.05; PBO at or above 0.5; holdout Sharpe at or below 0 or below 50% of the in-sample Sharpe; deflated Sharpe below 0.95 at the repository-wide count.
- In-sample and holdout Sharpe are the pipeline's recorded split; the deflated Sharpe is recomputed on the same evaluated track at the counts above (extra looks included).

Related: [[A backtest must beat the best rule on random data, not zero]] · [[A patch that fixes a backtest's losers is one more trial, not a cure]] · [[00 - Research Loop]]
