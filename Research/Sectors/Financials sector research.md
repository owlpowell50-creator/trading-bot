---
categories:
  - "[[Research]]"
type: sector
generated: tools/fb68/sectors.py (framework written by BOT 2; tables computed)
tags:
  - sector/financials
  - type/sector
---

# Financials sector research

## What drives the sector

Banks and insurers are balance sheets: a bank earns a spread and bears credit and interest-rate risk, an insurer is paid first and learns its costs later. Revenue, gross margin and debt / EBITDA do not apply. The FB64 decision engine excluded the sector because it has no bank or insurer metrics; the measures here are research knowledge, not a validated decision method.

Measures that fit: net interest income, provision / loans, loans / deposits, equity / assets, efficiency (banks); loss, expense and combined ratios, investment income, reserves / equity (insurers); unrealised securities losses against equity.

Methods: [[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]] · [[Insurers are analysed through underwriting results and reserves, not margins on revenue]] · [[Interest-rate changes reach every sector through a different channel]]

## Companies with current statements (latest 10-K)

Profile **BANK**:

| Company | FY | Net interest income | Loans / deposits | Equity / assets | Efficiency ratio | Return on equity |
|---|---|---|---|---|---|---|
| [[Bank Of America Corp (BAC)]] | 2025-12 | $60.10bn | 58.1% | 8.9% | 61.7% | 10.1% |
| [[Citigroup Inc (C)]] | 2025-12 | $59.79bn | 52.2% | 8.0% | 64.7% | 6.7% |
| [[JPMorgan Chase & Co (JPM)]] | 2025-12 | $95.44bn | 57.3% | 8.2% | 52.4% | 15.7% |
| [[PNC Financial Services Group, Inc. (PNC)]] | 2025-12 | $14.41bn | 74.2% | 10.6% | 59.9% | 11.5% |
| [[SVB Financial Group (SIVB)]] | 2022-12 | $4.49bn | 42.5% | 7.6% | 58.3% | 10.1% |
| [[US Bancorp (USB)]] | 2025-12 | $16.65bn | 73.5% | 9.4% | 59.0% | 11.6% |
| [[Wells Fargo & Company (WFC)]] | 2025-12 | $47.48bn | n/a | 8.4% | 65.5% | 11.8% |
| median (7) | | $47.48bn | 57.7% | 8.4% | 59.9% | 11.5% |

Profile **INSURER**:

| Company | FY | Premiums earned | Loss ratio | Combined ratio (approx.) | Net investment income |
|---|---|---|---|---|---|
| [[Allstate Corp (ALL)]] | 2025-12 | $61.45bn | 91.3% | 105.0% | $3.45bn |
| [[Chubb Ltd (CB)]] | 2025-12 | $53.01bn | 50.4% | 77.4% | $6.46bn |
| [[Progressive Corp (PGR)]] | 2025-12 | $81.66bn | 66.1% | 87.4% | $3.55bn |
| [[Travelers Companies, Inc. (TRV)]] | 2025-12 | $43.91bn | 62.0% | 78.5% | $3.96bn |
| median (4) | | $57.23bn | 64.0% | 83.0% | $3.75bn |

## The FB64 record for the sector

- no case: the FB64 decision engine has no bank, insurer or REIT metrics and the protocol made the sector ineligible (14 strata in cohort B, 4 in cohort A). These research measures do not change that until a decision method using them is built and tested.

## Connected concepts

- [[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]]: bank measures: net interest income, provisions, deposits, capital
- [[Insurers are analysed through underwriting results and reserves, not margins on revenue]]: insurer measures: loss and combined ratios, reserves, float income
- [[A bond portfolio's loss from a rise in yields is about its duration times the change in yield]]: held-to-maturity losses and implied duration of seven banks' securities books at the end of 2022
- [[Interest-rate changes reach every sector through a different channel]]: the same rate rise helps net interest income and hurts securities values
- [[The yield curve inverted before each recession since 2000, and the date of a recession is known only months later]]: the yield curve as a credit-cycle signal, used point in time
- [[Demo 9 - Two banks compared with bank measures (JPMorgan, Bank of America)]]: a like-for-like bank comparison
- [[Demo 8 - Cross-sector effects of the 2022 rate increases]]: net interest income and funding costs in 2022

## Data limits found in this sector

- none in the registry

## Related

[[Financial data defect registry]] · [[Why FB64 approved no investments]] · [[00 - Financial Brain 68.0 Vault Intelligence Command Center]]
