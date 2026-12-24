---
categories:
  - "[[Research]]"
type: research-loop
title: "Research Loop"
tags:
  - research-loop
generated: tools/loop/report.py (never edit by hand)
---

# Research Loop (Financial Brain 73.0)

> [!info] Research only. The loop tests ideas from published research and the owner's confirmed rules, writes post-mortems, patches losers as new versions and remembers everything. It proposes; it never trades, never changes a bot or a limit, and never marks an idea alive. Promotion needs Claude 3's and the Auditor's review and the owner's grant.

Updated 2026-12-24T12:36:16Z. Agents online: **6/6**.

| agent | online | detail |
|---|---|---|
| Library | yes | 62 entries, 22 coded |
| Coder | yes | 29 modules import |
| Backtester | yes | prices to 2026-12-23; 0 errors this cycle |
| Critic | yes | 0 post-mortems this cycle |
| Memory | yes | log chain intact, 108 records |
| Risk lock | yes | limits as approved; no stop active |

## Experiment memory

Loop experiments: tested 47, dead 42, survivors 0, inconclusive 5, promoted 0. Whole memory: 383 experiments and ideas from every registry, 258 failure records, 41 post-mortems.

| source | rows | trials |
|---|---|---|
| loop | 47 | 1351 |
| ledger | 103 | 88511 |
| evidence | 55 | 1575 |
| autopsy | 258 | - |
| yearsim | 10 | 0 |
| tradelearn | 0 | 0 |
| fb40 | 16 | 5306 |
| fb46 | 1 | 4 |
| titan | 2 | 4 |
| fb70 | 93 | 25 |
| fb71 | 42 | 24 |
| fb64 | 4 | 0 |
| fb691 | 1 | 12 |
| evolution | 3 | 144745 |
| daytrade | 2 | 93442 |
| orb | 1 | 57 |
| coregrid | 1 | 36 |
| strategy_search | 1 | 523 |
| gh_strategies | 1 | 6 |

## Scoreboard (latest version of each idea, 2007-07 to 2025-11, net of costs)

| idea | v | verdict | CAGR | Sharpe | SPY Sharpe | worst fall | deflated Sharpe (family) | (global) | PBO | surface | holdout Sharpe |
|---|---|---|---|---|---|---|---|---|---|---|---|
| loop:asset_growth | 1 | rejected | 11.3% | 0.69 | 0.54 | -39.7% | 0.895 at 12 | 0.048 at 247485 | 0.61 | broad plateau | 0.45 |
| loop:bll_ma | 1 | rejected | 7.1% | 0.63 | 0.54 | -17.8% | 0.835 at 12 | 0.368 at 390 | 0.60 | narrow ridge | 0.98 |
| loop:country_mom | 3 | rejected | 3.3% | 0.21 | 0.54 | -33.1% | 0.089 at 48 | 0.017 at 464 | 0.43 | broad plateau | -0.05 |
| loop:country_reversal | 1 | rejected | 5.0% | 0.29 | 0.54 | -38.3% | 0.282 at 16 | 0.035 at 480 | 0.25 | narrow ridge | 0.91 |
| loop:credit_lead | 1 | rejected | 5.4% | 0.44 | 0.54 | -32.2% | 0.642 at 9 | 0.003 at 247560 | 0.52 | sharp peak | 0.56 |
| loop:donchian | 1 | rejected | 4.2% | 0.52 | 0.54 | -15.3% | 0.716 at 12 | 0.226 at 403 | 0.47 | narrow ridge | 0.59 |
| loop:gross_profit | 1 | rejected | 14.2% | 0.81 | 0.54 | -33.2% | 0.962 at 12 | 0.126 at 247461 | 0.04 | broad plateau | 0.69 |
| loop:halloween | 1 | rejected | 5.7% | 0.43 | 0.54 | -28.5% | 0.967 at 1 | 0.124 at 405 | - | single point | 0.54 |
| loop:high52 | 1 | rejected | 9.1% | 0.55 | 0.54 | -37.4% | 0.699 at 16 | 0.228 at 522 | 0.16 | narrow ridge | 0.34 |
| loop:ibs | 1 | rejected | 8.9% | 0.73 | 0.54 | -21.2% | 0.941 at 13 | 0.095 at 247514 | 0.02 | narrow ridge | 0.81 |
| loop:industry_lead | 2 | rejected | 5.0% | 0.71 | 0.54 | -10.9% | 0.873 at 18 | 0.462 at 567 | 0.39 | narrow ridge | 0.91 |
| loop:intermediate_mom | 1 | rejected | 4.9% | 0.27 | 0.54 | -52.4% | 0.363 at 9 | 0.026 at 622 | 0.46 | broad plateau | 0.59 |
| loop:low_beta_sectors | 1 | rejected | 8.7% | 0.56 | 0.54 | -34.4% | 0.761 at 12 | 0.225 at 648 | 0.87 | broad plateau | 0.32 |
| loop:merger_arb_cash | 1 | insufficient evidence | 2.7% | 0.24 | 0.76 | -4.5% | 0.146 at 16 | 0.008 at 678 | 0.25 | narrow ridge | -0.26 |
| loop:merger_arb_hedged | 1 | rejected | 1.6% | -0.27 | 0.76 | -5.2% | 0.004 at 16 | 0.000 at 695 | 0.60 | narrow ridge | 0.23 |
| loop:min_var | 3 | rejected | 3.1% | 0.49 | 0.54 | -6.9% | 0.476 at 36 | 0.153 at 613 | 0.79 | broad plateau | -0.06 |
| loop:oil_signal | 1 | rejected | 9.2% | 0.56 | 0.54 | -40.6% | 0.761 at 12 | 0.223 at 661 | 0.42 | broad plateau | 1.12 |
| loop:pead | 1 | rejected | 7.4% | 0.53 | 0.54 | -34.8% | 0.761 at 9 | 0.009 at 247506 | 0.57 | broad plateau | 0.81 |
| loop:polaris_rotation | 2 | rejected | 5.7% | 0.49 | 0.54 | -15.5% | 0.609 at 17 | 0.007 at 247670 | 0.60 | broad plateau | 0.52 |
| loop:polaris_tactical | 4 | rejected | 6.2% | 0.66 | 0.54 | -11.4% | 0.782 at 27 | 0.038 at 247723 | 0.91 | broad plateau | 0.63 |
| loop:risk_parity | 1 | rejected | 5.5% | 0.57 | 0.54 | -17.7% | 0.828 at 8 | 0.278 at 414 | 0.75 | broad plateau | 0.77 |
| loop:seasonality | 2 | rejected | 7.5% | 0.50 | 0.54 | -32.1% | 0.560 at 24 | 0.171 at 548 | 0.22 | broad plateau | 0.58 |
| loop:sector_mom_ma | 1 | rejected | 9.0% | 0.63 | 0.54 | -22.6% | 0.844 at 12 | 0.327 at 635 | 0.62 | broad plateau | 0.46 |
| loop:statarb:residual-ou | 1 | insufficient evidence | 1.5% | 0.09 | 0.54 | -12.9% | 0.176 at 6 | 0.003 at 668 | - | broad plateau | - |
| loop:term_spread | 1 | insufficient evidence | 1.9% | 0.20 | 0.54 | -13.1% | 0.278 at 8 | 0.013 at 575 | 0.00 | broad plateau | -0.07 |
| loop:three_ma | 1 | rejected | 5.7% | 0.57 | 0.54 | -18.1% | 0.766 at 13 | 0.016 at 247462 | 0.46 | narrow ridge | 1.26 |
| loop:trend_broad | 2 | rejected | 3.7% | 0.63 | 0.54 | -8.9% | 0.746 at 24 | 0.339 at 506 | 0.19 | broad plateau | 0.50 |
| loop:tsmom | 1 | rejected | 5.9% | 0.57 | 0.54 | -20.5% | 0.740 at 15 | 0.309 at 316 | 0.87 | narrow ridge | 0.30 |
| loop:user_e_956e9d7d | 1 | insufficient evidence | 1.4% | 0.06 | 0.54 | -22.6% | 0.593 at 1 | 0.000 at 247448 | - | single point | 1.03 |
| loop:vix_reversal | 1 | rejected | 3.4% | 0.24 | 0.54 | -26.6% | 0.244 at 13 | 0.000 at 247487 | 0.42 | broad plateau | 0.57 |
| loop:vix_ts | 1 | rejected | 6.2% | 0.46 | 0.54 | -33.6% | 0.601 at 13 | 0.004 at 247539 | 0.79 | broad plateau | 0.96 |
| loop:volmanaged | 3 | rejected | 6.1% | 0.64 | 0.54 | -12.5% | 0.647 at 60 | 0.404 at 378 | 0.74 | broad plateau | 0.71 |
| pairs:cointegration | 1 | rejected | 2.3% | 0.40 | 0.54 | -8.9% | 0.068 at 840 | 0.049 at 1502 | 0.49 | None | - |

Repository-wide trial count used for the deflated Sharpe ratio: 247736 (complete). Pass bar: deflated Sharpe at least 0.95 at both counts, plus every other criterion of the evidence bar (tools/evidence).

## Parameter surfaces

![asset_growth v1](charts/asset_growth-v1-surface.svg)
![bll_ma v1](charts/bll_ma-v1-surface.svg)
![country_mom v3](charts/country_mom-v3-surface.svg)
![country_reversal v1](charts/country_reversal-v1-surface.svg)
![credit_lead v1](charts/credit_lead-v1-surface.svg)
![donchian v1](charts/donchian-v1-surface.svg)
![gross_profit v1](charts/gross_profit-v1-surface.svg)
![halloween v1](charts/halloween-v1-surface.svg)
![high52 v1](charts/high52-v1-surface.svg)
![ibs v1](charts/ibs-v1-surface.svg)
![industry_lead v2](charts/industry_lead-v2-surface.svg)
![intermediate_mom v1](charts/intermediate_mom-v1-surface.svg)
![low_beta_sectors v1](charts/low_beta_sectors-v1-surface.svg)
![min_var v3](charts/min_var-v3-surface.svg)
![oil_signal v1](charts/oil_signal-v1-surface.svg)
![pead v1](charts/pead-v1-surface.svg)
![polaris_rotation v2](charts/polaris_rotation-v2-surface.svg)
![polaris_tactical v4](charts/polaris_tactical-v4-surface.svg)
![risk_parity v1](charts/risk_parity-v1-surface.svg)
![seasonality v2](charts/seasonality-v2-surface.svg)
![sector_mom_ma v1](charts/sector_mom_ma-v1-surface.svg)
![term_spread v1](charts/term_spread-v1-surface.svg)
![three_ma v1](charts/three_ma-v1-surface.svg)
![trend_broad v2](charts/trend_broad-v2-surface.svg)
![tsmom v1](charts/tsmom-v1-surface.svg)
![user_e_956e9d7d v1](charts/user_e_956e9d7d-v1-surface.svg)
![vix_reversal v1](charts/vix_reversal-v1-surface.svg)
![vix_ts v1](charts/vix_ts-v1-surface.svg)
![volmanaged v3](charts/volmanaged-v3-surface.svg)

## Portfolio

No portfolio: 0 surviving strategies; a portfolio needs at least 2.
Benchmarks over the same window: SPY CAGR 10.6%, Sharpe 0.60, worst fall -55.2%; 60/40 CAGR 8.1%, Sharpe 0.75, worst fall -32.6%.

Correlation of daily returns, every tested idea (information only):

| | asset_growth | bll_ma | country_mom | country_reversal | credit_lead | donchian | gross_profit | halloween | high52 | ibs | industry_lead | intermediate_mom | low_beta_sectors | min_var | oil_signal | pead | polaris_rotation | polaris_tactical | risk_parity | seasonality | sector_mom_ma | term_spread | three_ma | trend_broad | tsmom | user_e_956e9d7d | vix_reversal | vix_ts | volmanaged |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| asset_growth | 1.00 | 0.61 | 0.40 | 0.74 | 0.42 | 0.26 | 0.85 | 0.58 | 0.84 | 0.43 | 0.38 | 0.63 | 0.75 | 0.15 | 0.71 | 0.90 | 0.52 | 0.41 | 0.55 | 0.88 | 0.59 | -0.08 | 0.52 | 0.63 | 0.27 | 0.49 | 0.52 | 0.62 | 0.39 |
| bll_ma | 0.61 | 1.00 | 0.63 | 0.54 | 0.61 | 0.38 | 0.64 | 0.40 | 0.69 | 0.36 | 0.55 | 0.51 | 0.54 | 0.33 | 0.59 | 0.59 | 0.70 | 0.75 | 0.43 | 0.57 | 0.84 | -0.17 | 0.85 | 0.65 | 0.45 | 0.17 | 0.27 | 0.70 | 0.71 |
| country_mom | 0.40 | 0.63 | 1.00 | 0.52 | 0.45 | 0.36 | 0.40 | 0.29 | 0.46 | 0.27 | 0.38 | 0.42 | 0.35 | 0.25 | 0.42 | 0.36 | 0.58 | 0.59 | 0.38 | 0.36 | 0.61 | -0.16 | 0.60 | 0.55 | 0.44 | 0.06 | 0.15 | 0.50 | 0.59 |
| country_reversal | 0.74 | 0.54 | 0.52 | 1.00 | 0.35 | 0.30 | 0.63 | 0.43 | 0.61 | 0.31 | 0.37 | 0.55 | 0.54 | 0.16 | 0.54 | 0.67 | 0.48 | 0.37 | 0.52 | 0.67 | 0.46 | -0.03 | 0.46 | 0.54 | 0.31 | 0.35 | 0.35 | 0.50 | 0.36 |
| credit_lead | 0.42 | 0.61 | 0.45 | 0.35 | 1.00 | 0.51 | 0.44 | 0.28 | 0.48 | 0.26 | 0.35 | 0.33 | 0.37 | 0.30 | 0.44 | 0.41 | 0.67 | 0.54 | 0.45 | 0.43 | 0.58 | -0.04 | 0.60 | 0.55 | 0.52 | 0.02 | 0.17 | 0.57 | 0.49 |
| donchian | 0.26 | 0.38 | 0.36 | 0.30 | 0.51 | 1.00 | 0.25 | 0.20 | 0.30 | 0.12 | 0.25 | 0.25 | 0.27 | 0.46 | 0.24 | 0.26 | 0.54 | 0.36 | 0.73 | 0.23 | 0.35 | 0.22 | 0.36 | 0.53 | 0.72 | -0.06 | -0.00 | 0.40 | 0.33 |
| gross_profit | 0.85 | 0.64 | 0.40 | 0.63 | 0.44 | 0.25 | 1.00 | 0.59 | 0.86 | 0.47 | 0.37 | 0.68 | 0.76 | 0.15 | 0.78 | 0.88 | 0.55 | 0.44 | 0.57 | 0.82 | 0.62 | -0.06 | 0.55 | 0.66 | 0.22 | 0.45 | 0.56 | 0.71 | 0.42 |
| halloween | 0.58 | 0.40 | 0.29 | 0.43 | 0.28 | 0.20 | 0.59 | 1.00 | 0.57 | 0.45 | 0.21 | 0.64 | 0.52 | 0.08 | 0.73 | 0.59 | 0.36 | 0.27 | 0.43 | 0.60 | 0.37 | -0.12 | 0.35 | 0.44 | 0.14 | 0.43 | 0.57 | 0.56 | 0.31 |
| high52 | 0.84 | 0.69 | 0.46 | 0.61 | 0.48 | 0.30 | 0.86 | 0.57 | 1.00 | 0.49 | 0.39 | 0.71 | 0.87 | 0.20 | 0.78 | 0.81 | 0.61 | 0.53 | 0.58 | 0.80 | 0.72 | -0.13 | 0.60 | 0.74 | 0.32 | 0.44 | 0.55 | 0.71 | 0.49 |
| ibs | 0.43 | 0.36 | 0.27 | 0.31 | 0.26 | 0.12 | 0.47 | 0.45 | 0.49 | 1.00 | 0.19 | 0.58 | 0.43 | 0.07 | 0.67 | 0.42 | 0.32 | 0.29 | 0.34 | 0.42 | 0.39 | -0.12 | 0.34 | 0.38 | 0.15 | 0.17 | 0.60 | 0.54 | 0.32 |
| industry_lead | 0.38 | 0.55 | 0.38 | 0.37 | 0.35 | 0.25 | 0.37 | 0.21 | 0.39 | 0.19 | 1.00 | 0.28 | 0.31 | 0.40 | 0.33 | 0.37 | 0.41 | 0.66 | 0.24 | 0.35 | 0.50 | -0.08 | 0.53 | 0.35 | 0.31 | 0.05 | 0.08 | 0.40 | 0.68 |
| intermediate_mom | 0.63 | 0.51 | 0.42 | 0.55 | 0.33 | 0.25 | 0.68 | 0.64 | 0.71 | 0.58 | 0.28 | 1.00 | 0.63 | 0.14 | 0.86 | 0.62 | 0.44 | 0.40 | 0.57 | 0.59 | 0.53 | -0.16 | 0.43 | 0.58 | 0.21 | 0.35 | 0.73 | 0.66 | 0.38 |
| low_beta_sectors | 0.75 | 0.54 | 0.35 | 0.54 | 0.37 | 0.27 | 0.76 | 0.52 | 0.87 | 0.43 | 0.31 | 0.63 | 1.00 | 0.17 | 0.68 | 0.74 | 0.51 | 0.39 | 0.56 | 0.74 | 0.56 | -0.05 | 0.47 | 0.65 | 0.23 | 0.46 | 0.51 | 0.59 | 0.38 |
| min_var | 0.15 | 0.33 | 0.25 | 0.16 | 0.30 | 0.46 | 0.15 | 0.08 | 0.20 | 0.07 | 0.40 | 0.14 | 0.17 | 1.00 | 0.13 | 0.15 | 0.38 | 0.51 | 0.36 | 0.16 | 0.28 | 0.14 | 0.37 | 0.35 | 0.54 | 0.02 | -0.03 | 0.20 | 0.45 |
| oil_signal | 0.71 | 0.59 | 0.42 | 0.54 | 0.44 | 0.24 | 0.78 | 0.73 | 0.78 | 0.67 | 0.33 | 0.86 | 0.68 | 0.13 | 1.00 | 0.70 | 0.50 | 0.46 | 0.56 | 0.69 | 0.58 | -0.20 | 0.52 | 0.59 | 0.21 | 0.36 | 0.77 | 0.80 | 0.49 |
| pead | 0.90 | 0.59 | 0.36 | 0.67 | 0.41 | 0.26 | 0.88 | 0.59 | 0.81 | 0.42 | 0.37 | 0.62 | 0.74 | 0.15 | 0.70 | 1.00 | 0.47 | 0.41 | 0.55 | 0.86 | 0.54 | -0.04 | 0.50 | 0.60 | 0.23 | 0.50 | 0.51 | 0.62 | 0.39 |
| polaris_rotation | 0.52 | 0.70 | 0.58 | 0.48 | 0.67 | 0.54 | 0.55 | 0.36 | 0.61 | 0.32 | 0.41 | 0.44 | 0.51 | 0.38 | 0.50 | 0.47 | 1.00 | 0.61 | 0.61 | 0.51 | 0.73 | -0.04 | 0.64 | 0.79 | 0.61 | 0.15 | 0.26 | 0.54 | 0.57 |
| polaris_tactical | 0.41 | 0.75 | 0.59 | 0.37 | 0.54 | 0.36 | 0.44 | 0.27 | 0.53 | 0.29 | 0.66 | 0.40 | 0.39 | 0.51 | 0.46 | 0.41 | 0.61 | 1.00 | 0.34 | 0.38 | 0.70 | -0.17 | 0.70 | 0.51 | 0.47 | 0.07 | 0.14 | 0.57 | 0.91 |
| risk_parity | 0.55 | 0.43 | 0.38 | 0.52 | 0.45 | 0.73 | 0.57 | 0.43 | 0.58 | 0.34 | 0.24 | 0.57 | 0.56 | 0.36 | 0.56 | 0.55 | 0.61 | 0.34 | 1.00 | 0.52 | 0.42 | 0.23 | 0.37 | 0.73 | 0.61 | 0.28 | 0.39 | 0.47 | 0.32 |
| seasonality | 0.88 | 0.57 | 0.36 | 0.67 | 0.43 | 0.23 | 0.82 | 0.60 | 0.80 | 0.42 | 0.35 | 0.59 | 0.74 | 0.16 | 0.69 | 0.86 | 0.51 | 0.38 | 0.52 | 1.00 | 0.53 | -0.04 | 0.51 | 0.61 | 0.25 | 0.50 | 0.52 | 0.59 | 0.35 |
| sector_mom_ma | 0.59 | 0.84 | 0.61 | 0.46 | 0.58 | 0.35 | 0.62 | 0.37 | 0.72 | 0.39 | 0.50 | 0.53 | 0.56 | 0.28 | 0.58 | 0.54 | 0.73 | 0.70 | 0.42 | 0.53 | 1.00 | -0.19 | 0.76 | 0.71 | 0.43 | 0.09 | 0.29 | 0.68 | 0.66 |
| term_spread | -0.08 | -0.17 | -0.16 | -0.03 | -0.04 | 0.22 | -0.06 | -0.12 | -0.13 | -0.12 | -0.08 | -0.16 | -0.05 | 0.14 | -0.20 | -0.04 | -0.04 | -0.17 | 0.23 | -0.04 | -0.19 | 1.00 | -0.14 | 0.01 | 0.07 | -0.02 | -0.12 | -0.19 | -0.21 |
| three_ma | 0.52 | 0.85 | 0.60 | 0.46 | 0.60 | 0.36 | 0.55 | 0.35 | 0.60 | 0.34 | 0.53 | 0.43 | 0.47 | 0.37 | 0.52 | 0.50 | 0.64 | 0.70 | 0.37 | 0.51 | 0.76 | -0.14 | 1.00 | 0.62 | 0.45 | 0.10 | 0.21 | 0.60 | 0.64 |
| trend_broad | 0.63 | 0.65 | 0.55 | 0.54 | 0.55 | 0.53 | 0.66 | 0.44 | 0.74 | 0.38 | 0.35 | 0.58 | 0.65 | 0.35 | 0.59 | 0.60 | 0.79 | 0.51 | 0.73 | 0.61 | 0.71 | 0.01 | 0.62 | 1.00 | 0.56 | 0.28 | 0.38 | 0.57 | 0.47 |
| tsmom | 0.27 | 0.45 | 0.44 | 0.31 | 0.52 | 0.72 | 0.22 | 0.14 | 0.32 | 0.15 | 0.31 | 0.21 | 0.23 | 0.54 | 0.21 | 0.23 | 0.61 | 0.47 | 0.61 | 0.25 | 0.43 | 0.07 | 0.45 | 0.56 | 1.00 | -0.03 | -0.01 | 0.33 | 0.43 |
| user_e_956e9d7d | 0.49 | 0.17 | 0.06 | 0.35 | 0.02 | -0.06 | 0.45 | 0.43 | 0.44 | 0.17 | 0.05 | 0.35 | 0.46 | 0.02 | 0.36 | 0.50 | 0.15 | 0.07 | 0.28 | 0.50 | 0.09 | -0.02 | 0.10 | 0.28 | -0.03 | 1.00 | 0.42 | 0.07 | 0.07 |
| vix_reversal | 0.52 | 0.27 | 0.15 | 0.35 | 0.17 | -0.00 | 0.56 | 0.57 | 0.55 | 0.60 | 0.08 | 0.73 | 0.51 | -0.03 | 0.77 | 0.51 | 0.26 | 0.14 | 0.39 | 0.52 | 0.29 | -0.12 | 0.21 | 0.38 | -0.01 | 0.42 | 1.00 | 0.46 | 0.13 |
| vix_ts | 0.62 | 0.70 | 0.50 | 0.50 | 0.57 | 0.40 | 0.71 | 0.56 | 0.71 | 0.54 | 0.40 | 0.66 | 0.59 | 0.20 | 0.80 | 0.62 | 0.54 | 0.57 | 0.47 | 0.59 | 0.68 | -0.19 | 0.60 | 0.57 | 0.33 | 0.07 | 0.46 | 1.00 | 0.59 |
| volmanaged | 0.39 | 0.71 | 0.59 | 0.36 | 0.49 | 0.33 | 0.42 | 0.31 | 0.49 | 0.32 | 0.68 | 0.38 | 0.38 | 0.45 | 0.49 | 0.39 | 0.57 | 0.91 | 0.32 | 0.35 | 0.66 | -0.21 | 0.64 | 0.47 | 0.43 | 0.07 | 0.13 | 0.59 | 1.00 |

## Latest post-mortems

### Volatility-managed stock market exposure v1: what went wrong

- Over the whole track it returned 8.4% a year with a worst fall of -32.2%; the verdict was **rejected**.
- 26 of the 78 trades that ended by 2022-12-31 lost money (an average loss of -5.4% each).
  - SPY bought 2008-09-30, sold 2008-12-31: -21.6%
  - SPY bought 2020-02-28, sold 2020-03-31: -12.5%
  - SPY bought 2022-03-31, sold 2022-04-29: -8.8%
- Regimes where it lost money (and did worse than SPY or SPY rose): bear: lost -2.2% (SPY 3.4%).

**The evidence** (trades carrying each entry-time tag against the rest; Holm-corrected permutation test):

| tag | trades | mean return | rest | gap | Holm p |
|---|---|---|---|---|---|
| bought a falling knife: the price was below its 200-day average and that average was still sinking | 15 | 0.4% | 2.2% | 1.8% | 0.223 |
| bought below the 200-day average | 23 | -0.4% | 2.8% | 3.2% | 0.144 |
| bought while the 20-day volatility was above its one-year median | 43 | 0.7% | 3.3% | 2.6% | 0.157 |
| bought after a losing month (21-day return below zero) | 36 | 0.8% | 2.8% | 2.1% | 0.223 |
| bought after a run-up: more than 8% above the 50-day average | 2 | 6.8% | 1.8% | -5.0% | - |
| bought while the US market (SPY) was below its 200-day average | 23 | -0.4% | 2.8% | 3.2% | 0.144 |

**Diagnosis:** the losers share one entry-time trait: bought below the 200-day average. **Patch (v2):** do not hold an ETF while it is below its 200-day average. It is tested as a new version through the whole pipeline and counts as one more trial.

**Did the patch survive?** no: v2 rejected; validation Sharpe 0.20 -> 0.27.

### Volatility-managed stock market exposure v2 (patched: below_200d): what went wrong

- Over the whole track it returned 7.7% a year with a worst fall of -17.1%; the verdict was **rejected**.
- 18 of the 43 trades that ended by 2022-12-31 lost money (an average loss of -3.2% each).
  - SPY bought 2018-11-30, sold 2018-12-31: -8.8%
  - SPY bought 2022-03-31, sold 2022-04-29: -8.8%
  - SPY bought 2010-03-31, sold 2010-05-28: -6.5%

**The evidence** (trades carrying each entry-time tag against the rest; Holm-corrected permutation test):

| tag | trades | mean return | rest | gap | Holm p |
|---|---|---|---|---|---|
| bought a falling knife: the price was below its 200-day average and that average was still sinking | 0 | - | 3.2% | - | - |
| bought while the 20-day volatility was above its one-year median | 18 | 0.7% | 5.0% | 4.3% | 0.086 |
| bought after a losing month (21-day return below zero) | 13 | 1.8% | 3.8% | 2.0% | 0.255 |
| bought after a run-up: more than 8% above the 50-day average | 1 | 1.8% | 3.2% | 1.4% | - |
| bought while the US market (SPY) was below its 200-day average | 0 | - | 3.2% | - | - |

**Diagnosis:** the losers share one entry-time trait: bought while the 20-day volatility was above its one-year median. **Patch (v3):** do not hold an ETF while its 20-day volatility is above its one-year median. It is tested as a new version through the whole pipeline and counts as one more trial.

**Did the patch survive?** no: v3 rejected; validation Sharpe 0.27 -> 0.77.

### Country momentum (single-country ETFs) v1: what went wrong

- Over the whole track it returned 1.3% a year with a worst fall of -45.5%; the verdict was **rejected**.
- 250 of the 557 trades that ended by 2022-12-31 lost money (an average loss of -4.9% each).
  - EWZ bought 2020-02-28, sold 2020-03-31: -38.6%
  - EWW bought 2020-02-28, sold 2020-03-31: -31.9%
  - EWZ bought 2014-08-29, sold 2014-09-30: -19.1%
- Regimes where it lost money (and did worse than SPY or SPY rose): high volatility: lost -23.4% (SPY -5.4%); window 2020-02 to 2020-03: lost -26.8% (SPY -19.4%).

**The evidence** (trades carrying each entry-time tag against the rest; Holm-corrected permutation test):

| tag | trades | mean return | rest | gap | Holm p |
|---|---|---|---|---|---|
| bought a falling knife: the price was below its 200-day average and that average was still sinking | 77 | 0.7% | 0.5% | -0.2% | 1.0 |
| bought below the 200-day average | 111 | 0.6% | 0.5% | -0.0% | 1.0 |
| bought while the 20-day volatility was above its one-year median | 215 | 0.5% | 0.5% | -0.0% | 1.0 |
| bought after a losing month (21-day return below zero) | 274 | 1.0% | 0.1% | -0.9% | 1.0 |
| bought after a run-up: more than 8% above the 50-day average | 48 | -0.5% | 0.6% | 1.1% | 0.639 |
| bought while the US market (SPY) was below its 200-day average | 78 | -0.8% | 0.8% | 1.5% | 0.198 |

**Diagnosis:** the losers share one entry-time trait: bought while the US market (SPY) was below its 200-day average. **Patch (v2):** hold nothing but cash while SPY is below its 200-day average. It is tested as a new version through the whole pipeline and counts as one more trial.

**Did the patch survive?** no: v2 rejected; validation Sharpe -0.09 -> -0.27.

### Country momentum (single-country ETFs) v2 (patched: market_below_200d): what went wrong

- Over the whole track it returned 2.6% a year with a worst fall of -32.1%; the verdict was **rejected**.
- 209 of the 479 trades that ended by 2022-12-31 lost money (an average loss of -4.3% each).
  - EWZ bought 2014-08-29, sold 2014-09-30: -19.1%
  - EWW bought 2018-09-28, sold 2018-10-31: -17.9%
  - EWA bought 2010-04-30, sold 2010-05-28: -14.2%
- Regimes where it lost money (and did worse than SPY or SPY rose): sideways: lost -18.1% (SPY 25.8%).

**The evidence** (trades carrying each entry-time tag against the rest; Holm-corrected permutation test):

| tag | trades | mean return | rest | gap | Holm p |
|---|---|---|---|---|---|
| bought a falling knife: the price was below its 200-day average and that average was still sinking | 38 | 2.3% | 0.6% | -1.7% | 1.0 |
| bought below the 200-day average | 58 | 2.7% | 0.4% | -2.3% | 1.0 |
| bought while the 20-day volatility was above its one-year median | 162 | 1.1% | 0.5% | -0.5% | 1.0 |
| bought after a losing month (21-day return below zero) | 215 | 1.5% | 0.1% | -1.4% | 1.0 |
| bought after a run-up: more than 8% above the 50-day average | 42 | -1.9% | 1.0% | 2.9% | 0.005 |

**Diagnosis:** the losers share one entry-time trait: bought after a run-up: more than 8% above the 50-day average. **Patch (v3):** do not buy or keep an ETF more than 8% above its 50-day average. It is tested as a new version through the whole pipeline and counts as one more trial.

**Did the patch survive?** no: v3 rejected; validation Sharpe -0.27 -> -0.15.

### Trend following on a broad ETF set v1: what went wrong

- Over the whole track it returned 2.8% a year with a worst fall of -8.6%; the verdict was **rejected**.
- 994 of the 2358 trades that ended by 2022-12-31 lost money (an average loss of -3.5% each).
  - SLV bought 2011-08-31, sold 2011-09-30: -28.5%
  - SLV bought 2011-04-29, sold 2011-06-30: -27.8%
  - DBC bought 2008-09-30, sold 2008-10-31: -25.1%
- Regimes where it lost money (and did worse than SPY or SPY rose): sideways: lost -0.6% (SPY 25.8%).

**The evidence** (trades carrying each entry-time tag against the rest; Holm-corrected permutation test):

| tag | trades | mean return | rest | gap | Holm p |
|---|---|---|---|---|---|
| bought a falling knife: the price was below its 200-day average and that average was still sinking | 120 | -0.9% | 0.7% | 1.6% | 0.002 |
| bought below the 200-day average | 389 | -0.0% | 0.8% | 0.8% | 0.011 |
| bought while the 20-day volatility was above its one-year median | 1013 | 0.4% | 0.9% | 0.5% | 0.03 |
| bought after a losing month (21-day return below zero) | 829 | 0.8% | 0.6% | -0.2% | 0.941 |
| bought after a run-up: more than 8% above the 50-day average | 58 | 0.6% | 0.7% | 0.0% | 0.941 |
| bought while the US market (SPY) was below its 200-day average | 366 | 0.1% | 0.8% | 0.7% | 0.03 |

**Diagnosis:** the losers share one entry-time trait: bought a falling knife: the price was below its 200-day average and that average was still sinking. **Patch (v2):** do not hold an ETF while it is below a falling 200-day average. It is tested as a new version through the whole pipeline and counts as one more trial.

**Did the patch survive?** no: v2 rejected; validation Sharpe 0.19 -> 0.25.

## What the failures teach (across strategies)

- patch `high_vol`: tried 4, improved the validation years 4, survived 0
- patch `below_200d`: tried 2, improved the validation years 2, survived 0
- patch `market_below_200d`: tried 2, improved the validation years 0, survived 0
- patch `stretched`: tried 2, improved the validation years 2, survived 0
- patch `falling_knife`: tried 2, improved the validation years 2, survived 0
- patch `down_month`: tried 1, improved the validation years 1, survived 0
- regimes in which strategies lost money: bear (9 strategies); high volatility (4 strategies); window 2020-02 to 2020-03 (5 strategies); sideways (7 strategies); window 2022-01 to 2022-10 (5 strategies)

## Memory map

```mermaid
graph LR
  loop_tsmom_v1["loop:tsmom@v1 rejected"]
  loop_volmanaged_v1["loop:volmanaged@v1 rejected"]
  loop_volmanaged_v2["loop:volmanaged@v2 rejected"]
  loop_volmanaged_v3["loop:volmanaged@v3 rejected"]
  loop_bll_ma_v1["loop:bll_ma@v1 rejected"]
  loop_donchian_v1["loop:donchian@v1 rejected"]
  loop_halloween_v1["loop:halloween@v1 rejected"]
  loop_risk_parity_v1["loop:risk_parity@v1 rejected"]
  loop_country_mom_v1["loop:country_mom@v1 rejected"]
  loop_country_mom_v2["loop:country_mom@v2 rejected"]
  loop_country_mom_v3["loop:country_mom@v3 rejected"]
  loop_country_reversal_v1["loop:country_reversal@v1 rejected"]
  loop_trend_broad_v1["loop:trend_broad@v1 rejected"]
  loop_trend_broad_v2["loop:trend_broad@v2 rejected"]
  loop_high52_v1["loop:high52@v1 rejected"]
  loop_seasonality_v1["loop:seasonality@v1 rejected"]
  loop_seasonality_v2["loop:seasonality@v2 rejected"]
  loop_industry_lead_v1["loop:industry_lead@v1 rejected"]
  loop_industry_lead_v2["loop:industry_lead@v2 rejected"]
  loop_term_spread_v1["loop:term_spread@v1 insufficient evidence"]
  loop_min_var_v1["loop:min_var@v1 rejected"]
  loop_min_var_v2["loop:min_var@v2 rejected"]
  loop_min_var_v3["loop:min_var@v3 rejected"]
  loop_intermediate_mom_v1["loop:intermediate_mom@v1 rejected"]
  loop_sector_mom_ma_v1["loop:sector_mom_ma@v1 rejected"]
  loop_low_beta_sectors_v1["loop:low_beta_sectors@v1 rejected"]
  loop_oil_signal_v1["loop:oil_signal@v1 rejected"]
  pairs_cointegration_v1["pairs:cointegration@v1 insufficient evidence"]
  pairs_cointegration_v1["pairs:cointegration@v1 rejected"]
  loop_statarb_residual-ou_v1["loop:statarb:residual-ou@v1 insufficient evidence"]
  loop_merger_arb_cash_v1["loop:merger_arb_cash@v1 insufficient evidence"]
  loop_merger_arb_hedged_v1["loop:merger_arb_hedged@v1 rejected"]
  loop_three_ma_v1["loop:three_ma@v1 rejected"]
  loop_vix_reversal_v1["loop:vix_reversal@v1 rejected"]
  loop_ibs_v1["loop:ibs@v1 rejected"]
  loop_vix_ts_v1["loop:vix_ts@v1 rejected"]
  loop_credit_lead_v1["loop:credit_lead@v1 rejected"]
  loop_user_e_956e9d7d_v1["loop:user_e_956e9d7d@v1 insufficient evidence"]
  loop_gross_profit_v1["loop:gross_profit@v1 rejected"]
  loop_asset_growth_v1["loop:asset_growth@v1 rejected"]
  loop_pead_v1["loop:pead@v1 rejected"]
  loop_polaris_rotation_v1["loop:polaris_rotation@v1 rejected"]
  loop_polaris_rotation_v2["loop:polaris_rotation@v2 rejected"]
  loop_polaris_tactical_v1["loop:polaris_tactical@v1 rejected"]
  loop_polaris_tactical_v2["loop:polaris_tactical@v2 rejected"]
  loop_polaris_tactical_v3["loop:polaris_tactical@v3 rejected"]
  loop_polaris_tactical_v4["loop:polaris_tactical@v4 rejected"]
  loop_volmanaged_v1 --> loop_volmanaged_v2
  loop_volmanaged_v2 --> loop_volmanaged_v3
  loop_country_mom_v1 --> loop_country_mom_v2
  loop_country_mom_v2 --> loop_country_mom_v3
  loop_trend_broad_v1 --> loop_trend_broad_v2
  loop_seasonality_v1 --> loop_seasonality_v2
  loop_industry_lead_v1 --> loop_industry_lead_v2
  loop_min_var_v1 --> loop_min_var_v2
  loop_min_var_v2 --> loop_min_var_v3
  loop_polaris_rotation_v1 --> loop_polaris_rotation_v2
  loop_polaris_tactical_v1 --> loop_polaris_tactical_v2
  loop_polaris_tactical_v2 --> loop_polaris_tactical_v3
  loop_polaris_tactical_v3 --> loop_polaris_tactical_v4
```

## Library

| id | strategy | source | status |
|---|---|---|---|
| MOP2012-TSMOM | Time-series momentum across asset classes | T. J. Moskowitz, Y. H. Ooi, L. H. Pedersen (2012), whole paper | implemented |
| MM2017-VOLMAN | Volatility-managed stock market exposure | A. Moreira, T. Muir (2017), whole paper | implemented |
| BLL1992-VMA | Variable-length moving-average rule | W. Brock, J. Lakonishok, B. LeBaron (1992), whole paper | implemented |
| KS2018-3.15-CHANNEL | Channel (Donchian) breakout | Z. Kakushadze, J. A. Serur (2018), 3.15 Channel | implemented |
| BJ2002-HALLOWEEN | Halloween indicator (sell in May) | S. Bouman, B. Jacobsen (2002), whole paper | implemented |
| AFP2012-RP | Risk parity (unlevered) | C. S. Asness, A. Frazzini, L. H. Pedersen (2012), whole paper | implemented |
| F2007-GTAA | Tactical asset allocation with a 10-month average | M. T. Faber (2007), whole paper | already tested: H-060 dead |
| A2012-GEM | Dual momentum (global equities momentum) | G. Antonacci (2012), whole paper | already tested: H-059 dead |
| KS2018-4.1-SECTOR | Sector momentum rotation | Z. Kakushadze, J. A. Serur (2018), 4.1 Sector momentum rotation | already tested: H-048, H-049 dead |
| KS2018-4.1.1-SECTOR-MA | Sector momentum rotation with a moving-average filter | Z. Kakushadze, J. A. Serur (2018), 4.1.1 Sector momentum rotation with MA filter | blocked: sector ETF prices not in the repository |
| CA2009-RSI2 | Short-term RSI(2) pullbacks | L. Connors, C. Alvarez (2009), RSI(2) chapter | already tested: H-029 dead |
| LS1988-TOM | Turn of the month | J. Lakonishok, S. Smidt (1988), whole paper | already tested: H-024 (testing; forward shadow) |
| KS2018-4.4-IBS | ETF mean reversion on the internal bar strength | Z. Kakushadze, J. A. Serur (2018), 4.4 Mean-reversion (ETFs) | blocked: needs daily high and low |
| KS2018-3.14-PIVOT | Support and resistance (pivot points) | Z. Kakushadze, J. A. Serur (2018), 3.14 Support and resistance | blocked: needs daily high and low |
| KS2018-3.13-3MA | Three moving averages | Z. Kakushadze, J. A. Serur (2018), 3.13 Three moving averages | queued: a later cycle (close relative of BLL1992-VMA, counted in the same family) |
| AHXZ2006-LOWVOL | Low-volatility anomaly | A. Ang, R. J. Hodrick, Y. Xing, X. Zhang (2006), whole paper | already tested: H-042 dead |
| KS2018-7.2-VIXBASIS | VIX futures basis | Z. Kakushadze, J. A. Serur (2018), 7.2 VIX futures basis trading | out of scope: futures |
| KS2018-2-OPTIONS | Option strategies (chapter 2: spreads, straddles, condors...) | Z. Kakushadze, J. A. Serur (2018), 2 Options | out of scope: options |
| ERICKSON2017-ROTATION | Polaris Greystone manager's four-fund rotation | M. Erickson (Polaris Greystone Financial Group) (2017), model rules | implemented |
| POLARIS-13F-TACTICAL | Polaris-style tactical stock and bond mix | Polaris Wealth Advisory Group (SEC filer 1582968) (2023), holdings by type of fund | implemented |

How it works: PLAYBOOK section 29 and `tools/loop/__init__.py`. Cycles: `Research Loop/Cycles/`.
