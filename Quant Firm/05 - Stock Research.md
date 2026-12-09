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

Research only, paper only: nothing here places orders. Family **QF-EQ-1**, 4 rules registered before testing. Data through 2026-11-30. Universe: S&P 500, point in time.

| Rule | CAGR | Sharpe | Out-of-sample Sharpe | Worst drop | Deflated Sharpe (family / of record) | Gate |
|---|---|---|---|---|---|---|
| E1-momentum | +12.7% | 0.58 | 0.78 | 21.5% | 0.885 / 0.177 | FAIL: deflated_sharpe |
| E2-low-vol | +9.0% | 0.54 | 0.50 | 20.7% | 0.848 / 0.157 | FAIL: deflated_sharpe |
| E3-mom-lowvol | +9.3% | 0.56 | 0.69 | 18.7% | 0.856 / 0.167 | FAIL: deflated_sharpe |
| E4-momentum-trend | +4.0% | 0.18 | 0.42 | 27.1% | 0.472 / 0.015 | FAIL: deflated_sharpe, max_drawdown |
| SPY | +14.3% | 0.79 | 1.15 | 23.9% | benchmark |  |
| EW-members | +11.5% | 0.59 | 0.91 | 27.7% | benchmark |  |

## How honest is this?

Share of each year's index members with free price data: 2017: 97%, 2018: 98%, 2019: 98%, 2020: 98%, 2021: 98%, 2022: 99%, 2023: 99%, 2024: 99%, 2025: 99%, 2026: 99%. Missing members are mostly stocks that were later bought out, went bust or changed ticker, so these results are flattered (survivorship bias). Stage 2 cross-checks on QuantConnect's free survivorship-free data before any rule can be proposed for paper trading.

Gates: out-of-sample Sharpe at least 0.3 on the last 30% of months, deflated Sharpe at least 0.95, worst drop at most 25%, at least 10 changes. Costs: 10 bps per unit of turnover. A pass only makes a rule a candidate: paper trading still needs Oliver's written OK.


## Sector rotation (family QF-SEC-1, the 11 SPDR sector ETFs)

| Rule | CAGR | Sharpe | Out-of-sample Sharpe | Worst drop | Correlation with SPY | Deflated Sharpe (family / of record) | Gate |
|---|---|---|---|---|---|---|---|
| S1-sector-top3 | +11.0% | 0.68 | 0.85 | 11.3% | 0.77 | 0.973 / 0.815 | FAIL: deflated_sharpe |
| S2-sector-top3-volsized | +8.6% | 0.56 | 0.86 | 15.0% | 0.66 | 0.944 / 0.708 | FAIL: deflated_sharpe |
| SPY | +14.3% | 0.79 | 1.15 | 23.9% | 1.00 | benchmark |  |

- **S1-sector-top3**: Top 3 of the 11 SPDR sector ETFs by 12-1 month return, equal weight, monthly; a pick below its 10-month average is replaced by BIL. Holds now: XLE, XLK, XLV
- **S2-sector-top3-volsized**: S1's picks weighted by inverse 63-day volatility (volatility sizing), monthly. Holds now: XLE, XLK, XLV

## Rules and what they hold now

- **E1-momentum**: Top 50 S&P 500 members by 12-1 month return (12 months ago to 1 month ago), equal weight, monthly. Holds now: SNDK, MRNA, LITE, MU, STX, DELL, WDC, INTC, MRVL, HPE, AMD, VLO …
- **E2-low-vol**: Lowest 50 S&P 500 members by 252-day volatility of daily returns, equal weight, monthly. Holds now: BRK.B, REG, ATO, L, FE, FRT, EVRG, DUK, WEC, PNW, O, AFL …
- **E3-mom-lowvol**: Top 50 by the average of the momentum rank and the low-volatility rank, equal weight, monthly. Holds now: JNJ, TRV, NDSN, KO, BNY, STT, PFG, HST, IEX, CSX, GL, USB …
- **E4-momentum-trend**: E1 while SPY closes above its 10-month average at month end, else BIL. Holds now: SNDK, MRNA, LITE, MU, STX, DELL, WDC, INTC, MRVL, HPE, AMD, VLO …
