---
type: evaluation
categories:
  - "[[Research]]"
updated: 2026-12-31
tags:
  - financial-brain-39
  - learning
---

# Champion vs Challenger

Acceptance criteria are written to `state/learn/challengers.jsonl` before each challenger is measured. The test period (holdout) is touched only when validation passes, and every touch is logged in `state/learn/holdout.jsonl`. The best possible verdict is RECOMMEND; promotion is the owner's decision.

| Challenger | Family | Validation gain | Test gain | Decision | Why |
|---|---|---|---|---|---|
| orb-pair@v2a | day-trader ORB | -0.15 | not touched | REJECT | validation Sharpe gain -0.15 below +0.10; the holdout was not touched |
| orb-pair@v2b | day-trader ORB | -0.48 | not touched | REJECT | validation Sharpe gain -0.48 below +0.10; the holdout was not touched |
| orb-pair@v2c | day-trader ORB | +0.09 | not touched | REJECT | validation Sharpe gain +0.09 below +0.10; the holdout was not touched |
| search-gap-aapl@c4 | day-trader (any kernel) | -1.03 | not touched | REJECT | validation Sharpe gain -1.03 below +0.10; the holdout was not touched |

## Holdout use

| Data set | Holdout period | Family | Looks |
|---|---|---|---|
| daytrade_kernels@2026-12-02 | 2023-01-10 to 2026-12-02 | day-trader ORB | 4 (reused: no longer independent) |
| daytrade_kernels@2026-12-02 | 2023-01-10 to 2026-12-02 | day-trader (any kernel) | 4 (reused: no longer independent) |
| statarb_kernels@2026-12-02 | 2023-01-10 to 2026-12-02 | day-trader (pairs) | 4 (reused: no longer independent) |
| fb40_factors@2026-11 | 2017-01 to 2026-11 | long-term (stock factors) | 3 (reused: no longer independent) |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:tsmom | 1 |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:volmanaged | 3 (reused: no longer independent) |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:bll_ma | 1 |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:donchian | 1 |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:halloween | 1 |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:risk_parity | 1 |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:country_mom | 3 (reused: no longer independent) |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:country_reversal | 1 |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:trend_broad | 2 (reused: no longer independent) |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:high52 | 1 |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:seasonality | 2 (reused: no longer independent) |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:industry_lead | 2 (reused: no longer independent) |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:term_spread | 1 |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:min_var | 3 (reused: no longer independent) |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:intermediate_mom | 1 |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:sector_mom_ma | 1 |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:low_beta_sectors | 1 |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:oil_signal | 1 |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | regime:switch | 2 (reused: no longer independent) |
| data/pairs/prices.csv (daily stock closes) | 2023-01-01 to 2025-11-28 | pairs:cointegration | 2 (reused: no longer independent) |
| data/statarb/closes.csv.gz (daily S&P 500 member closes) | 2023-01-01 to 2025-11-28 | statarb:residual-ou | 1 |
| data/history.csv and the index-rebalancing data | 2023-01-01 to 2025-11-28 | indexrebal:russell_runup | 1 |
| data/history.csv and the index-rebalancing data | 2023-01-01 to 2025-11-28 | indexrebal:month_end_flows | 1 |
| data/history.csv and the index-rebalancing data | 2023-01-01 to 2025-11-28 | indexrebal:sp_add_run | 1 |
| data/history.csv and the index-rebalancing data | 2023-01-01 to 2025-11-28 | indexrebal:sp_del_rebound | 1 |
| data/mergerarb/tracks.json (derived daily returns) | 2023-01-01 to 2025-11-28 | loop:merger_arb_cash | 1 |
| data/mergerarb/tracks.json (derived daily returns) | 2023-01-01 to 2025-11-28 | loop:merger_arb_hedged | 1 |
| data/loop/prices.csv (^GSPC, ^VIX, ^VIX3M, SPY, BIL) | 2023-01-01 to 2025-11-28 | volpremium | 1 |
| data/loop/prices.csv (daily ETF OHLC) | 2023-01-01 to 2025-11-28 | candles:patterns | 1 |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:three_ma | 1 |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:vix_reversal | 1 |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:ibs | 1 |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:vix_ts | 1 |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:credit_lead | 1 |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:user_e_956e9d7d | 1 |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:gross_profit | 1 |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:asset_growth | 1 |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:pead | 1 |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:polaris_rotation | 2 (reused: no longer independent) |
| data/history.csv (daily ETF closes) | 2023-01-01 to 2025-11-28 | loop:polaris_tactical | 4 (reused: no longer independent) |

## Independent risk review: orb-pair@v1

Verdict: **does not pass**. Recomputed from the raw daily returns by evaluate.risk_review (independent of the proposal); it is never given the proposal's own summary.

| Check | Result | Detail |
|---|---|---|
| drawdown | pass | worst fall -17.3% (champion -17.3%, limit -20%) |
| concentration | pass | 2 symbol(s): SPY, QQQ |
| exposure overlap | pass | the skill pack trades 30 large US stocks in the same account: both are long US large caps on up days |
| transaction costs (double) | pass | Sharpe after doubling costs 0.93 |
| liquidity | pass | all symbols in the liquid universe |
| model risk / overfitting | **fail** | deflated Sharpe on the holdout 0.61 with 57 trials |
| development vs later years | **fail** | Sharpe -0.24 in development (2016-2020), 1.25 after: the record rests on the later years only |
| data leakage | **fail** | chosen with data up to 2026-11-26; development ends 2020-12-31 (chosen in the 27 Nov 2026 research on 2016-2026 data) |
| worst case | pass | worst calendar year 2020: -8.4% |
| operational | pass | no new data, keys or order types |
| unintended changes | pass | declared [], found [] |

| Period | Days | Sharpe | Total | Worst fall |
|---|---|---|---|---|
| dev | 1259 | -0.24 | -8.2% | -17.3% |
| validation | 498 | 1.33 | +24.9% | -9.1% |
| test | 978 | 1.23 | +31.9% | -5.7% |

## Walk-forward selection inside the day-trader ORB family

Selection among the 6 ORB pair variants by trailing Sharpe, each year 2017-2022; the holdout (2023 onward) is not used (embargo 5 sessions).

| Year | Variant picked on the years before | Its Sharpe before | Its Sharpe that year |
|---|---|---|---|
| 2017 | g51 {"target_x": 3.0, "trend": true} | 0.158 | -0.829 |
| 2018 | g51 {"target_x": 3.0, "trend": true} | -0.235 | 0.175 |
| 2019 | g53 {"target_x": null, "trend": true} | 0.079 | -0.888 |
| 2020 | g51 {"target_x": 3.0, "trend": true} | 0.036 | -0.987 |
| 2021 | g53 {"target_x": null, "trend": true} | -0.194 | 1.132 |
| 2022 | g53 {"target_x": null, "trend": true} | 0.03 | 1.796 |

Chained out-of-sample Sharpe of picking that way: 0.29; the fixed live rule over the same days: 0.30. Re-picking each year did not beat keeping the rule.

## What a broad search finds (regression to the mean)

5242 kernel x symbol combinations ranked by their 2016-2020 Sharpe. The 20 best averaged 1.286 there and **0.107** in 2021-2022; 6 of 20 were negative. The holdout stays sealed.

| Kernel | Sharpe 2016-2020 | Sharpe 2021-2022 |
|---|---|---|
| g131 GAP AAPL | 1.701 | 0.299 |
| g67 VWAP_REVERT IWM | 1.615 | -0.206 |
| g72 VWAP_TREND PLTR | 1.442 | 0.651 |
| g14 ORB AMD | 1.432 | 0.343 |
| g133 GAP AAPL | 1.419 | 0.513 |
| g12 ORB AMD | 1.359 | 0.441 |
| g8 ORB AMD | 1.325 | 0.464 |
| g67 VWAP_REVERT QQQ | 1.278 | -0.128 |
| g67 VWAP_REVERT MSFT | 1.276 | 0.363 |
| g15 ORB AMD | 1.275 | 0.613 |

## Stability (method S1): search-gap-aapl@c4 and the live rule

2016-01-04 to 2022-12-30 only (the holdout stays sealed). Yearly Sharpe ratios swing by about 1.0 from noise alone; spread here: 0.96 (candidate), 0.9 (live rule). Rolling one-year Sharpe below 0 for half a year from: 2021-12-01 (candidate), 2017-01-12 (live rule).

- search-gap-aapl@c4: **unstable**: after it was chosen (on data to 2020-12-31) it kept 13% of its Sharpe (1.70 -> 0.22)
- orb-pair@v1 (live): **not flagged by S1**

| Year | search-gap-aapl@c4 Sharpe | Live rule Sharpe |
|---|---|---|
| 2016 | 1.25 | 0.16 |
| 2017 | 0.25 | -0.92 |
| 2018 | 2.36 | 0.33 |
| 2019 | 1.77 | 0.01 |
| 2020 | 2.3 | -0.89 |
| 2021 | -0.33 | 1.46 |
| 2022 | 0.62 | 1.44 |

## Prospective test of orb-pair@v1 (criteria registered 2026-12-04, before the data)

Counts paper trades and, under the no-trade policy, shadow entries replayed on 5-minute bars (no fills).

From 2026-12-07: 4 trades so far, average +0.75R. Expected +0.027R a trade (the deflated average from the 27 Nov research (57 variants tried); the raw backtest said +0.083R). Review points: 100, 250, 500, 1000 trades. Verdict: **collecting: 4 trades, first review at 100 (no verdict before then)**.

Rule: z-test of the mean R against the expectation at each review point; below -1.96 = inconsistent with the research (reported to the owner); 95% lower bound above zero = edge confirmed. Excluded: trades before 7 Dec 2026, because they were seen when these criteria were written.

## Prospective test of skill-pack@v1 (criteria registered 2026-12-04, before the data)

Counts paper trades and, under the no-trade policy, shadow entries replayed on 5-minute bars (no fills).

From 2026-12-07: 3 trades so far, average -0.63R. Expected -0.054R a trade (the mechanical core's average on 2016-2026 (8,110 trades, H-033); the news filter and time machine must beat it). Review points: 100, 250, 500 trades. Verdict: **collecting: 3 trades, first review at 100 (no verdict before then)**.

Rule: z-test of the mean R of shadow entries against -0.054; above +1.96 = the filters add value (report to the owner); a 95% lower bound above zero = an edge worth a paper trial with orders. Excluded: entries before 7 Dec 2026, because they were seen when these criteria were written.

## Prospective test of core@v1 (criteria registered 2026-12-04, before the data)

Shadow NAV -0.14% since 2026-12-07 (1 days, worst fall -0.1%; simulated from closing prices) Expectation: family walk-forward 1999-2026: Sharpe 0.61, 7.9% a year, worst fall -16.9% (state/fb40_longterm.json). Review points: 12, 24, 36 months.

Rule: at each review point compare the shadow NAV's Sharpe and worst fall with the expectation and with the S&P 500 fund over the same months; a worst fall beyond 25% or a Sharpe below 0 over 36 months = inconsistent with the research (report to the owner).

Related: [[Strategy orb-pair v1]] · [[00 - Financial Brain 39.0 Trading Learning Command Center]]
