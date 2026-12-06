---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1157601
ticker: MDGL
sic: "2834"
research_profile: BIOPHARMA
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/health-care
  - type/company
sources:
  - data/fb68/sec/CIK0001157601.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001157601.json
---

# Madrigal Pharmaceuticals, Inc. (MDGL)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0001157601.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: MADRIGAL PHARMACEUTICALS, INC.; CIK 1157601; SIC 2834 (Pharmaceutical Preparations); fiscal year ends 12-31
- ticker used here: MDGL; tickers on file now: MDGL
- names on file over time: SYNTA PHARMACEUTICALS CORP (2002-05-31 to 2016-08-01). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **BIOPHARMA** (SIC 2834 -> BIOPHARMA)
- methods: [[A pre-revenue company is analysed by cash runway, burn and dilution, not by margins]]

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-19)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $958.4m | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-26-009514 |
| Net income | -$288.3m | net_income | `NetIncomeLoss` 0001628280-26-009514 |
| Operating cash flow | -$189.6m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001628280-26-009514 |
| Capital expenditure | $467,000 | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001628280-26-009514 |
| Total assets | $1.26bn | assets | `Assets` 0001628280-26-009514 |
| Equity | $602.7m | equity | `StockholdersEquity` 0001628280-26-009514 |
| Cash | $198.7m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001628280-26-009514 |
| Free cash flow | -$190.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001628280-26-009514; `PaymentsToAcquirePropertyPlantAndEquipment` 0001628280-26-009514 |
| Total debt | $339.9m | LongTermDebt | `LongTermDebt` 0001628280-26-009514 |
| Net margin | -30.1% | net income / revenue | `NetIncomeLoss` 0001628280-26-009514; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-26-009514 |
| Operating margin | -31.3% | operating income / revenue | `OperatingIncomeLoss` 0001628280-26-009514; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-26-009514 |
| Revenue growth | 432.1% | revenue / prior-year revenue - 1 | `Revenues` 0001628280-25-007980; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-26-009514 |
| EBITDA | -$298.6m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001628280-26-009514; `DepreciationDepletionAndAmortization` 0001628280-26-009514 |
| Operating cash flow / debt | -55.8% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001628280-26-009514; `LongTermDebt` 0001628280-26-009514 |
| Long-term debt / equity | 0.56x | total debt / equity | `LongTermDebt` 0001628280-26-009514; `StockholdersEquity` 0001628280-26-009514 |
| R&D expense | $388.5m | rnd | `ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost` 0001628280-26-009514 |
| R&D / revenue | 40.5% | R&D / revenue | `ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost` 0001628280-26-009514; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-26-009514 |
| Shares outstanding (cover page) | 22.9m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001628280-26-009514 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: SUPPRESSED: operating loss: there is no operating profit to cover interest
- Dividend payout: SUPPRESSED: a payout ratio on a loss is meaningless

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $0 | $0 | $0 | $180.1m | $958.4m |
| Net income | -$241.8m | -$295.4m | -$373.6m | -$465.9m | -$288.3m |
| Operating cash flow | -$183.9m | -$224.9m | -$324.2m | -$455.6m | -$189.6m |
| Capex | $209,000 | $217,000 | $1.5m | $1.5m | $467,000 |
| Long-term debt | $0 | $49.3m | $115.5m | $117.6m | $339.9m |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Free cash flow was -$190.0m against net income of -$288.3m: cash earnings exceeded accounting earnings.
- R&D / revenue of 40.5% is below the median of the 3 biopharma companies in this set (127.2%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Health Care sector research]] · [[A pre-revenue company is analysed by cash runway, burn and dilution, not by margins]] · [[Financial data defect registry]]
