---
categories:
  - "[[Bot docs]]"
tags: [firm, research, equities]
---
# Stock Research (Stage 1: S&P 500)

## Verdicts

- **2026-12-09: E1-momentum, E4-momentum-trend RETIRED.** Two independent QuantConnect cross-checks on survivorship-free data found no edge over SPY, matching the Stage 1 FAIL. Live paper bots unchanged.
  - QuantConnect run `97aa0c81dc11c3641b81d1a74f081953` (top 50 of 500 largest by 12-1 momentum, monthly, next-open fills, signal about 1 month stale): CAGR +17.3%, Sharpe 0.53, worst drop 35.0%, beta 1.18, alpha p 0.26, PSR 2.7%
  - QuantConnect run `1b2a4c4d095830cfbebe56c5d9e44557` (same picks, month-end signal, market-on-close fills, SHY when SPY below its 200-day average, 2016 to Sep 2026): CAGR +7.8%, Sharpe 0.27, worst drop 25.4%, beta 0.44, alpha p 0.09, PSR 0.2%

Research only, paper only: nothing here places orders. Family **QF-EQ-1**, 4 rules registered before testing. Data through 2026-12-31. Universe: S&P 500, point in time.

| Rule | CAGR | Sharpe | Out-of-sample Sharpe | Worst drop | Deflated Sharpe (family / of record) | Gate |
|---|---|---|---|---|---|---|
| E1-momentum | +12.6% | 0.58 | 0.73 | 21.4% | 0.886 / 0.195 | FAIL: deflated_sharpe |
| E2-low-vol | +8.7% | 0.52 | 0.43 | 20.7% | 0.840 / 0.162 | FAIL: deflated_sharpe |
| E3-mom-lowvol | +8.9% | 0.53 | 0.65 | 18.9% | 0.841 / 0.164 | FAIL: deflated_sharpe |
| E4-momentum-trend | +4.0% | 0.17 | 0.35 | 27.0% | 0.475 / 0.018 | FAIL: deflated_sharpe, max_drawdown |
| SPY | +14.1% | 0.78 | 0.99 | 23.9% | benchmark |  |
| EW-members | +11.3% | 0.58 | 0.70 | 27.6% | benchmark |  |

## How honest is this?

Share of each year's index members with free price data: 2017: 97%, 2018: 98%, 2019: 98%, 2020: 98%, 2021: 99%, 2022: 99%, 2023: 99%, 2024: 99%, 2025: 99%, 2026: 99%. Missing members are mostly stocks that were later bought out, went bust or changed ticker, so these results are flattered (survivorship bias). Stage 2 cross-checks on QuantConnect's free survivorship-free data before any rule can be proposed for paper trading.

Gates: out-of-sample Sharpe at least 0.3 on the last 30% of months, deflated Sharpe at least 0.95, worst drop at most 25%, at least 10 changes. Costs: 10 bps per unit of turnover. A pass only makes a rule a candidate: paper trading still needs Oliver's written OK.


## Sector rotation (family QF-SEC-1, the 11 SPDR sector ETFs)

| Rule | CAGR | Sharpe | Out-of-sample Sharpe | Worst drop | Correlation with SPY | Deflated Sharpe (family / of record) | Gate |
|---|---|---|---|---|---|---|---|
| S1-sector-top3 | +10.7% | 0.66 | 0.70 | 11.3% | 0.77 | 0.970 / 0.822 | FAIL: deflated_sharpe |
| S2-sector-top3-volsized | +8.4% | 0.55 | 0.74 | 15.0% | 0.66 | 0.942 / 0.724 | FAIL: deflated_sharpe |
| SPY | +14.1% | 0.78 | 0.99 | 23.9% | 1.00 | benchmark |  |

- **S1-sector-top3**: Top 3 of the 11 SPDR sector ETFs by 12-1 month return, equal weight, monthly; a pick below its 10-month average is replaced by BIL. Holds now: BIL, XLB, XLE
- **S2-sector-top3-volsized**: S1's picks weighted by inverse 63-day volatility (volatility sizing), monthly. Holds now: BIL, XLB, XLE

## Rules and what they hold now

- **E1-momentum**: Top 50 S&P 500 members by 12-1 month return (12 months ago to 1 month ago), equal weight, monthly. Holds now: MRNA, SNDK, MU, DELL, OKTA, LITE, HPE, STX, MPC, AMD, VLO, WDC …
- **E2-low-vol**: Lowest 50 S&P 500 members by 252-day volatility of daily returns, equal weight, monthly. Holds now: BRK.B, L, REG, ATO, FE, EVRG, FRT, DUK, AFL, O, WEC, CMS …
- **E3-mom-lowvol**: Top 50 by the average of the momentum rank and the low-volatility rank, equal weight, monthly. Holds now: CSX, TRV, CVX, KO, HST, JNJ, BNY, EG, IEX, LIN, GWW, STT …
- **E4-momentum-trend**: E1 while SPY closes above its 10-month average at month end, else BIL. Holds now: MRNA, SNDK, MU, DELL, OKTA, LITE, HPE, STX, MPC, AMD, VLO, WDC …

## Theme baskets (family QF-THEME-1, Oliver's ideas, registered 2026-12-09)

Picked with today's knowledge, so the history below is flattered by hindsight. The honest test is the months after 2026-12-09, which every weekly run adds.

| Basket | CAGR | Sharpe | Out-of-sample Sharpe | Worst drop | Correlation with SPY | Deflated Sharpe (family / of record) |
|---|---|---|---|---|---|---|
| T1-musk-ecosystem | +34.8% | 1.13 | 0.86 | 25.6% | 0.77 | 0.993 / 0.025 |
| T2-ai-compute-power | +37.6% | 1.36 | 1.37 | 29.7% | 0.82 | 0.999 / 0.107 |
| T3-musk-plus-ai | +35.8% | 1.31 | 1.21 | 20.0% | 0.85 | 0.999 / 0.081 |
| T4-us-grid | +26.9% | 1.06 | 1.09 | 29.8% | 0.73 | 0.986 / 0.014 |
| T5-space | +22.3% | 0.59 | 1.12 | 60.5% | 0.47 | 0.790 / 0.000 |
| SPY | +14.7% | 0.85 | 1.13 | 23.9% | 1.00 | benchmark |
| QQQ | +19.7% | 0.94 | 0.95 | 32.5% | 0.91 | benchmark |

## The firm's own strategy (family QF-CUSTOM-1, registered before testing)

| Rule | CAGR | Sharpe | Out-of-sample Sharpe | Worst drop | Correlation with SPY | Deflated Sharpe (family / of record) | Gate |
|---|---|---|---|---|---|---|---|
| C1-trend-riskparity | +5.6% | 0.49 | 0.42 | 9.9% | 0.69 | 0.931 / 0.263 | FAIL: deflated_sharpe |
| SPY | +14.1% | 0.78 | 0.99 | 23.9% | 1.00 | benchmark |  |

- **C1-trend-riskparity**: Monthly, at the last close of the month: every asset in the 11 SPDR sector ETFs plus IEF, TLT and GLD with 12 months of history gets a weight proportional to 1 / its 63-day volatility (weights sum to 100%); an asset whose close is not above its 10-month average hands its weight to BIL (cash). 10 bps cost per unit of turnover. Holds now: BIL 56%, XLRE 7%, XLF 7%, XLP 7%, XLV 6%, XLB 6%, XLY 5%, XLE 5%
