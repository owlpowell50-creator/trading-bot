---
categories:
  - "[[Bot docs]]"
tags: [firm, research, study]
---
# Polaris Greystone study (9 Dec 2026)

Research only, paper only. Requested by Oliver: look up Polaris Greystone Financial Group (led by Jeff Powell, later Polaris Wealth Advisory Group, since sold) and test its strategy.

## What is documented

- SEC filer CIK 1582968: Polaris Wealth Advisers (2013-2015), Polaris Greystone Financial Group (2016-2020), Polaris Wealth Advisory Group (to 2023). It filed **42 quarterly 13F holdings reports**, June 2013 to September 2023. Formed by the October 2015 merger of Polaris Wealth Advisers and Greystone Financial Group; Jeff Powell was CEO, managing partner and CIO.
- No written strategy document was found in public sources. The 13F reports are the record of what it actually held.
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
