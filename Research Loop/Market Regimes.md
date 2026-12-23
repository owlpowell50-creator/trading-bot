---
categories:
  - "[[Research]]"
type: regime-report
updated: 2026-12-23
generated: tools/regime/report.py
tags:
  - regime
  - research-loop
---

# Market regimes

> [!info] Description, not a signal
> This note describes the market; no bot reads it to trade. Switching strategies or sizes by regime is a strategy change: it goes through the version gate and Oliver's approval (PLAYBOOK section 37).

## Today: **volatile** (close of 2026-12-21)

Hidden Markov model, filtered (uses no later data); in this regime since 2026-12-10. K-Means says **sideways** (disagrees).

| Regime | Probability |
|---|---|
| calm uptrend | 0.0% |
| sideways | 0.0% |
| volatile | 100.0% |
| crash | 0.0% |

| Feature | Today |
|---|---|
| spy 1m return pct | 2.51 |
| spy 1m volatility pct | 29.3 |
| spy vs 200d pct | -0.05 |
| sectors above 200d pct | 56.0 |
| hyg minus ief 3m pct | -2.11 |
| vix over vix3m | 0.855 |

Models fitted on 4837 days to 2026-09-30 (refit 2026-10-01; re-fitted every quarter on past data only).

What each regime looked like in that fit (average features of the HMM state):

| Regime | 1m return | 1m volatility | vs 200-day | sectors above 200-day | HYG − IEF 3m | VIX / VIX3M | share of days |
|---|---|---|---|---|---|---|---|
| calm uptrend | 2.02% | 10.1% | 9.73% | 97% | 2.46% | 0.872 | 42% |
| sideways | 1.09% | 13.2% | 5.13% | 76% | 0.5% | 0.896 | 33% |
| volatile | -0.39% | 23.2% | -3.39% | 38% | -1.42% | 0.95 | 22% |
| crash | -7.29% | 53.4% | -24.11% | 0% | -14.29% | 1.061 | 3% |

## How it works

- **Features** (daily, each from closes up to that day): S&P 500 one-month return and volatility, S&P 500 vs its 200-day average (trend), share of the nine sector SPDRs above their 200-day average (breadth), HYG minus IEF three-month return (credit spreads, ETF proxy) and VIX over VIX3M (term structure).
- **Models**: K-Means and a Gaussian hidden Markov model with four states, written in numpy, fitted on standardised features of every day before the refit date. Refits: the first trading day of each quarter from 2010; a fit is never redone (`state/regime/fits.json`).
- **Words**: each state is named from its own averages: the most stressed one is *crash*, the most volatile of the rest *volatile*, the higher trend of the last two *calm uptrend*, the other *sideways*.
- **Point in time**: the HMM's word for a day is its filtered probability (forward pass only); K-Means uses the nearest centre. Labels: `state/regime/labels.csv`; today: `state/regime/today.json`.

## Do strategies behave differently by regime?

Strategies: version 1 of the 18 tested library strategies plus SPY bought and held; the regime known at the previous close; 2010-01 to 2025-11-28. Annual return over cash by regime (HMM):

| Strategy | calm uptrend | sideways | volatile | crash | different? (Holm p) |
|---|---|---|---|---|---|
| bll_ma | 6.1% (1648d) | 8.5% (1641d) | 2.0% (693d) | 0.0% (19d) | no (1.000) |
| country_mom | -9.0% (1648d) | 16.9% (1641d) | 7.2% (693d) | 20.6% (19d) | no (0.324) |
| country_reversal | -1.9% (1648d) | 11.8% (1641d) | 18.1% (693d) | 77.5% (19d) | no (1.000) |
| donchian | 1.3% (1648d) | 4.1% (1641d) | 4.0% (693d) | 10.2% (19d) | no (1.000) |
| halloween | 6.3% (1648d) | 3.1% (1641d) | 9.3% (693d) | 127.5% (19d) | no (0.054) |
| high52 | 7.4% (1648d) | 7.1% (1641d) | 24.9% (693d) | 151.1% (19d) | no (0.056) |
| industry_lead | 6.9% (1648d) | 4.8% (1641d) | 11.6% (693d) | 60.0% (19d) | no (1.000) |
| intermediate_mom | -2.9% (1648d) | 8.7% (1641d) | 36.3% (693d) | 119.6% (19d) | no (0.054) |
| low_beta_sectors | 5.7% (1648d) | 8.2% (1641d) | 18.4% (693d) | 154.0% (19d) | no (0.054) |
| min_var | 2.5% (1648d) | 5.5% (1641d) | 2.8% (693d) | 47.4% (19d) | no (1.000) |
| oil_signal | 5.7% (1648d) | 7.9% (1641d) | 25.3% (693d) | 139.7% (19d) | no (0.056) |
| risk_parity | 2.3% (1648d) | 4.8% (1641d) | 10.0% (693d) | 63.7% (19d) | no (0.451) |
| seasonality | 1.8% (1648d) | 9.4% (1641d) | 13.4% (693d) | 212.4% (19d) | yes (0.019) |
| sector_mom_ma | 5.6% (1648d) | 11.3% (1641d) | 5.8% (693d) | 0.0% (19d) | no (1.000) |
| term_spread | 1.5% (1648d) | 0.6% (1641d) | -1.9% (693d) | 6.5% (19d) | no (1.000) |
| trend_broad | 0.7% (1648d) | 3.4% (1641d) | 3.5% (693d) | 28.3% (19d) | no (0.830) |
| tsmom | 2.9% (1648d) | 10.3% (1641d) | 2.4% (693d) | 48.5% (19d) | no (1.000) |
| volmanaged | 5.2% (1648d) | 8.7% (1641d) | 14.4% (693d) | 33.7% (19d) | no (1.000) |
| spy_hold | 7.4% (1648d) | 9.8% (1641d) | 31.8% (693d) | 172.4% (19d) | no (0.054) |

SPY's annual volatility by regime (HMM): calm uptrend 12%; sideways 16%; volatile 25%; crash 83%. The *crash* column has only 19 days, so its annualised numbers are noise.

Mean returns differ by regime beyond chance (999 circular shifts of the labels, Holm) for 1 of 19 with the HMM and 2 with K-Means. Volatility differs a lot by regime (that is how the regimes are built); average returns mostly do not, and the days after a *crash* or *volatile* label were on average the best days, not the worst (rebounds).

## Does switching by regime beat always-on?

78 comparisons, rules fixed on 2010-2020, judged out of sample (2021 to 2025-11-28) after costs; pass = Sharpe gain at least 0.1, Holm-corrected bootstrap p below 0.05, still ahead at 2x costs.

| Model | Switch portfolio (regime: strategy) | Out-of-sample Sharpe vs always-on best | Holm p | vs SPY (CAGR) | Evidence harness |
|---|---|---|---|---|---|
| HMM | calm uptrend: term_spread; sideways: min_var; volatile: intermediate_mom; crash: cash | 0.38 vs -0.05 (min_var) | 1.000 | 7.3% vs 14.7% | rejected f2c4830fecb98429 |
| KMEANS | calm uptrend: halloween; sideways: min_var; volatile: term_spread; crash: sector_mom_ma | -0.39 vs -0.05 (min_var) | 1.000 | 0.3% vs 14.7% | rejected 6ff3b5caa465abd1 |
- HMM, cash in crash: best out-of-sample Sharpe gain none (no change in exposure); passes: 0
- HMM, sized by regime: best out-of-sample Sharpe gain country_reversal 0.22; passes: 0
- KMEANS, cash in crash: best out-of-sample Sharpe gain country_reversal 0.03; passes: 0
- KMEANS, sized by regime: best out-of-sample Sharpe gain country_reversal 0.55; passes: 0

**Result: 0 of 78 switching rules beat always-on.** Nothing to propose.

Dec 2025 onward, replay only (decides nothing): HMM switch -0.3% vs SPY 6.7% (258 days); KMEANS switch -4.7% vs SPY 6.7% (258 days)

## Related

- [[00 - Research Loop]]
- [[Strategy Library]]
- [[A small sample cannot tell skill from luck]]
