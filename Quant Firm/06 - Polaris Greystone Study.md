---
categories:
  - "[[Bot docs]]"
tags: [firm, research, study]
---
# Polaris Greystone study (9 Dec 2026)

Research only, paper only. Requested by Oliver: look up Polaris Greystone Financial Group (led by Jeff Powell, later Polaris Wealth Advisory Group, since sold) and test its strategy.

## What is documented

- SEC filer CIK 1582968: Polaris Wealth Advisers (2013-2015), Polaris Greystone Financial Group (2016-2020), Polaris Wealth Advisory Group (to 2023). It filed **42 quarterly 13F holdings reports**, June 2013 to September 2023. Formed by the October 2015 merger of Polaris Wealth Advisers and Greystone Financial Group; Jeff Powell was CEO, managing partner and CIO.
- No written strategy document was found in public sources on 9 Dec. On 22 Dec a published rule by the firm's ETF manager turned up (Test 3). The 13F reports are the record of what it actually held.
- What the reports show (2016-2023): 100 to 180 positions, mostly US large-cap blue chips with a dividend and quality tilt (Walmart, Apple, Microsoft, J&J, AbbVie, P&G, NextEra, Lockheed Martin...), plus style and bond ETFs. Funds were 28-41% of reported value; bond funds about 3-14%. 13F reports leave out cash, individual bonds and non-US holdings, so client portfolios likely held more bonds than shown.

## Test 1: replay the real holdings (documented)

Each quarter's reported long positions, weighted by reported value, held from the day **after the report was filed** until the next one (no look-ahead), on free Alpaca adjusted prices. 82-91% of reported value could be priced. Feb 2016 to Feb 2024:

| | Per year | Sharpe | Worst drop | Beta to SPY |
|---|---|---|---|---|
| Polaris holdings replay | +10.7% | 0.63 | 32.6% | 0.85 |
| SPY | +15.0% | 0.79 | 33.8% | 1.00 |
| 60/40 SPY / AGG | +9.6% | 0.74 | 21.9% | |

## Test 2: the style as a rule (my approximation, family QF-POLARIS-1, registered before testing)

P1-polaris-style: 90% VIG (US dividend growers) and 10% IEF, rebalanced quarterly, 10 bps costs. March 2016 to November 2026:

| | Per year | Sharpe | Out-of-sample Sharpe | Worst drop | Correlation with SPY | Deflated Sharpe (family / of record) | Gate |
|---|---|---|---|---|---|---|---|
| P1-polaris-style | +12.3% | 0.84 | 0.92 | 19.7% | 0.93 | 0.995 / 0.408 | FAIL: deflated_sharpe |
| SPY | +14.9% | 0.86 | 1.00 | 23.9% | 1.00 | benchmark | |
| 60/40 | +9.7% | 0.76 | 0.83 | 20.0% | 0.98 | benchmark | |

## Verdict

A sound, conservative wealth-manager book: blue-chip dividend stocks, a little calmer than the market. It is not an edge. The real holdings earned less than SPY with a slightly lower Sharpe than both SPY and a plain 60/40 mix; the rule version moves 93% with SPY and fails the deflated-Sharpe bar, and the Skeptic blocks it for not beating plain SPY. Nothing goes to a paper account.

## Test 3: its tactical moves as rules (22 Dec 2026)

Requested by Oliver on 22 Dec 2026: use Polaris's strategies in the long-term bot. The tests above cover its stock side; these cover how it moved between stocks and bonds. Both rules were committed before they were tested and went through the research loop ([[00 - Research Loop]]).

**Documented.** The firm called its approach "proprietary tactical investment management" with 18 tactical portfolios ([press release, 12 Apr 2022](https://www.globenewswire.com/en/news-release/2022/04/12/2421069/0/en/ADVISER-INVESTMENTS-AND-POLARIS-WEALTH-ADVISORY-GROUP-TO-JOIN-FORCES.html)). Matt Erickson, its senior and tactical ETF portfolio manager, published a four-fund rotation in 2017 ([article](https://seekingalpha.com/article/4079932-building-better-tactical-portfolio)), which he called an illustration and not a recommended strategy. Polaris's own brochure could not be read.

**Inferred from the 42 filings.** About 80% of the disclosed money sat in stocks and stock funds from 2016. In the first quarter of 2020 disclosed holdings fell from $1.50 billion to $0.92 billion while the S&P 500 fell about 20%, high-yield and similar credit went from 7.8% to zero, and Treasuries went from 3% to 15%; credit was back by June 2020. Growth and value funds swapped places in 2014.

- **H-100, `polaris_rotation`:** the published rule. Monthly, the best 3 of SPY, EFA, TLT and SHY by 3-month return.
- **H-101, `polaris_tactical`:** our reconstruction. 80% stocks and 20% credit while SPY is above its long average, otherwise fewer stocks and the rest in Treasuries, tilted to the stronger of growth and value.

After 10 bp costs, same days, each rule at its final settings (chosen on data to 2020; the repaired version's extra filter was chosen on trades to 2022):

| | 2 Jul 2007 to 28 Nov 2025, per year | Worst fall | 2021 to 28 Nov 2025, per year | Worst fall |
|---|---|---|---|---|
| Live rule, core@v1 | 7.9% | -17.6% | 12.2% | -12.2% |
| Published rotation (v1) | 5.9% | -24.4% | 4.5% | -24.4% |
| Rebuilt mix (v1) | 10.4% | -24.7% | 7.6% | -24.7% |
| Rebuilt mix, best repair (v2: no fund below its 200-day average) | 10.2% | -15.0% | 9.0% | -15.0% |
| S&P 500 (SPY) | 10.5% | -55.2% | 14.7% | -24.5% |
| 60/40 (SPY / AGG) | 7.8% | -35.8% | 8.6% | -20.8% |
| Half core@v1, half rebuilt mix v2 | 9.2% | -12.8% | 10.6% | -11.0% |

**Verdict: both rejected, nothing goes to a paper account.** The rotation trails everything it was compared with over the whole period. The rebuilt mix looks good to 2020, the years its settings were chosen on, then falls behind core@v1 in the years after; its deflated Sharpe at the repository-wide trial count is 0.10 (v1) and 0.20 (v2) against the 0.95 the bar asks. In 2022 stocks and bonds fell together and v1 lost 22.5%, against 6.9% for core@v1. The overfitting audit reads "looks like noise" for the rotation and "not significant" for the mix. The half-and-half line is a comparison only: it was not registered, and since 2021 it also earned less than core@v1 with a lower Sharpe.
