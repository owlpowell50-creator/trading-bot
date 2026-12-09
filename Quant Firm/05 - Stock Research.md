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
| E1-momentum | +12.8% | 0.59 | 0.80 | 21.2% | 0.887 / 0.177 | FAIL: deflated_sharpe |
| E2-low-vol | +9.1% | 0.55 | 0.52 | 20.7% | 0.854 / 0.161 | FAIL: deflated_sharpe |
| E3-mom-lowvol | +9.4% | 0.56 | 0.74 | 19.1% | 0.857 / 0.166 | FAIL: deflated_sharpe |
| E4-momentum-trend | +4.1% | 0.18 | 0.43 | 26.9% | 0.475 / 0.015 | FAIL: deflated_sharpe, max_drawdown |
| SPY | +14.3% | 0.79 | 1.15 | 23.9% | benchmark |  |
| EW-members | +11.6% | 0.59 | 0.91 | 27.6% | benchmark |  |

## How honest is this?

Share of each year's index members with free price data: 2017: 97%, 2018: 98%, 2019: 98%, 2020: 98%, 2021: 99%, 2022: 99%, 2023: 99%, 2024: 99%, 2025: 99%, 2026: 99%. Missing members are mostly stocks that were later bought out, went bust or changed ticker, so these results are flattered (survivorship bias). Stage 2 cross-checks on QuantConnect's free survivorship-free data before any rule can be proposed for paper trading.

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

## Theme baskets (family QF-THEME-1, Oliver's ideas, registered 2026-12-09)

Picked with today's knowledge, so the history below is flattered by hindsight. The honest test is the months after 2026-12-09, which every weekly run adds.

| Basket | CAGR | Sharpe | Out-of-sample Sharpe | Worst drop | Correlation with SPY | Deflated Sharpe (family / of record) |
|---|---|---|---|---|---|---|
| T1-musk-ecosystem | +34.8% | 1.13 | 0.79 | 25.7% | 0.78 | 0.993 / 0.035 |
| T2-ai-compute-power | +37.5% | 1.35 | 1.27 | 29.7% | 0.82 | 0.999 / 0.135 |
| T3-musk-plus-ai | +35.6% | 1.30 | 1.11 | 20.0% | 0.85 | 0.999 / 0.103 |
| T4-us-grid | +26.5% | 1.04 | 0.92 | 29.8% | 0.74 | 0.985 / 0.019 |
| T5-space | +23.2% | 0.61 | 1.06 | 60.5% | 0.46 | 0.815 / 0.000 |
| SPY | +14.9% | 0.86 | 1.00 | 23.9% | 1.00 | benchmark |
| QQQ | +19.8% | 0.94 | 0.83 | 32.5% | 0.91 | benchmark |

## The firm's own strategy (family QF-CUSTOM-1, registered before testing)

| Rule | CAGR | Sharpe | Out-of-sample Sharpe | Worst drop | Correlation with SPY | Deflated Sharpe (family / of record) | Gate |
|---|---|---|---|---|---|---|---|
| C1-trend-riskparity | +5.7% | 0.52 | 0.58 | 9.7% | 0.69 | 0.938 / 0.271 | FAIL: deflated_sharpe |
| SPY | +14.3% | 0.79 | 1.15 | 23.9% | 1.00 | benchmark |  |

- **C1-trend-riskparity**: Monthly, at the last close of the month: every asset in the 11 SPDR sector ETFs plus IEF, TLT and GLD with 12 months of history gets a weight proportional to 1 / its 63-day volatility (weights sum to 100%); an asset whose close is not above its 10-month average hands its weight to BIL (cash). 10 bps cost per unit of turnover. Holds now: BIL 57%, XLF 8%, XLRE 8%, XLB 7%, XLP 6%, XLV 6%, XLE 5%, XLK 4%
