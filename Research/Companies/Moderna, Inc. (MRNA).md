---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1682852
ticker: MRNA
sic: "2836"
research_profile: BIOPHARMA
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/health-care
  - type/company
sources:
  - data/fb68/sec/CIK0001682852.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001682852.json
---

# Moderna, Inc. (MRNA)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0001682852.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Moderna, Inc.; CIK 1682852; SIC 2836 (Biological Products, (No Diagnostic Substances)); fiscal year ends 12-31
- ticker used here: MRNA; tickers on file now: MRNA
- names on file over time: Moderna Therapeutics, Inc. (2016-08-24 to 2016-08-24). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **BIOPHARMA** (SIC 2836 -> BIOPHARMA)
- methods: [[A pre-revenue company is analysed by cash runway, burn and dilution, not by margins]]

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-20)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $1.94bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001682852-26-000033 |
| Net income | -$2.82bn | net_income | `NetIncomeLoss` 0001682852-26-000033 |
| Operating cash flow | -$1.87bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001682852-26-000033 |
| Capital expenditure | $192.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001682852-26-000033 |
| Total assets | $12.34bn | assets | `Assets` 0001682852-26-000033 |
| Equity | $8.65bn | equity | `StockholdersEquity` 0001682852-26-000033 |
| Cash | $2.60bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0001682852-26-000033 |
| Free cash flow | -$2.06bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001682852-26-000033; `PaymentsToAcquirePropertyPlantAndEquipment` 0001682852-26-000033 |
| Total debt | $590.0m | long-term debt (non-current) + current debt | `LongTermDebtNoncurrent` 0001682852-26-000033 |
| Net margin | -145.2% | net income / revenue | `NetIncomeLoss` 0001682852-26-000033; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001682852-26-000033 |
| Gross margin | 55.3% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001682852-26-000033; `CostOfGoodsAndServicesSold` 0001682852-26-000033 |
| Operating margin | -158.1% | operating income / revenue | `OperatingIncomeLoss` 0001682852-26-000033; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001682852-26-000033 |
| Revenue growth | -39.9% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001682852-26-000033; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001682852-26-000033 |
| EBITDA | -$2.86bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001682852-26-000033; `DepreciationDepletionAndAmortization` 0001682852-26-000033 |
| Operating cash flow / debt | -317.5% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001682852-26-000033; `LongTermDebtNoncurrent` 0001682852-26-000033 |
| Long-term debt / equity | 0.07x | total debt / equity | `LongTermDebtNoncurrent` 0001682852-26-000033; `StockholdersEquity` 0001682852-26-000033 |
| R&D expense | $3.13bn | rnd | `ResearchAndDevelopmentExpense` 0001682852-26-000033 |
| R&D / revenue | 161.1% | R&D / revenue | `ResearchAndDevelopmentExpense` 0001682852-26-000033; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001682852-26-000033 |
| Shares outstanding (cover page) | 394.9m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001682852-26-000033 |

Not reported as a number, with the reason:

- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: SUPPRESSED: operating loss: there is no operating profit to cover interest
- Dividend payout: SUPPRESSED: a payout ratio on a loss is meaningless

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $18.47bn | $19.26bn | $6.85bn | $3.24bn | $1.94bn |
| Net income | $12.20bn | $8.36bn | -$4.71bn | -$3.56bn | -$2.82bn |
| Operating cash flow | $13.62bn | $4.98bn | -$3.12bn | -$3.00bn | -$1.87bn |
| Capex | $284.0m | $400.0m | $707.0m | $1.05bn | $192.0m |
| Long-term debt | n/a | n/a | n/a | $0 | $590.0m |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew -43.0% a year from fiscal 2021 to 2025 ($18.47bn to $1.94bn).
- Free cash flow was -$2.06bn against net income of -$2.82bn: cash earnings exceeded accounting earnings.
- R&D / revenue of 161.1% is above the median of the 3 biopharma companies in this set (127.2%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Health Care sector research]] · [[A pre-revenue company is analysed by cash runway, burn and dilution, not by margins]] · [[Financial data defect registry]]
