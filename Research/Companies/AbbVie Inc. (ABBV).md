---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1551152
ticker: ABBV
sic: "2834"
research_profile: BIOPHARMA
as_of: 2024-09-30
fiscal_year: 2023-12-31
tags:
  - sector/health-care
  - type/company
sources:
  - data/fb631/cases/FB631-2024-09-30-S1/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001551152.json
---

# AbbVie Inc. (ABBV)

> [!info] Built only from SEC filings filed on or before 2024-09-30 (source: `data/fb631/cases/FB631-2024-09-30-S1/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: AbbVie Inc.; CIK 1551152; SIC 2834
- ticker used here: ABBV
- research profile: **BIOPHARMA** (SIC 2834 -> BIOPHARMA)
- methods: [[A pre-revenue company is analysed by cash runway, burn and dilution, not by margins]]

## Fiscal year ending 2023-12-31 (10-K filed 2024-02-20)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $54.32bn | revenue | `Revenues` 0001551152-24-000011 |
| Net income | $4.86bn | net_income | `NetIncomeLoss` 0001551152-24-000011 |
| Operating cash flow | $22.84bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001551152-24-000011 |
| Capital expenditure | $777.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001551152-24-000011 |
| Total assets | $134.71bn | assets | `Assets` 0001551152-24-000011 |
| Equity | $10.36bn | equity | `StockholdersEquity` 0001551152-24-000011 |
| Cash | $12.81bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0001551152-24-000011 |
| Free cash flow | $22.06bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001551152-24-000011; `PaymentsToAcquirePropertyPlantAndEquipment` 0001551152-24-000011 |
| Total debt | $59.38bn | DebtAndCapitalLeaseObligations | `DebtAndCapitalLeaseObligations` 0001551152-24-000011 |
| Net margin | 9.0% | net income / revenue | `NetIncomeLoss` 0001551152-24-000011; `Revenues` 0001551152-24-000011 |
| Gross margin | 62.4% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `Revenues` 0001551152-24-000011; `CostOfGoodsAndServicesSold` 0001551152-24-000011 |
| Operating margin | 23.5% | operating income / revenue | `OperatingIncomeLoss` 0001551152-24-000011; `Revenues` 0001551152-24-000011 |
| Revenue growth | -6.4% | revenue / prior-year revenue - 1 | `Revenues` 0001551152-24-000011; `Revenues` 0001551152-24-000011 |
| EBITDA | $13.51bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001551152-24-000011; `Depreciation` 0001551152-24-000011 |
| Debt / EBITDA | 4.40x | total debt / EBITDA | `DebtAndCapitalLeaseObligations` 0001551152-24-000011; `OperatingIncomeLoss` 0001551152-24-000011 |
| Interest coverage | 5.74x | operating income / interest expense | `OperatingIncomeLoss` 0001551152-24-000011; `InterestExpense` 0001551152-24-000011 |
| Operating cash flow / debt | 38.5% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001551152-24-000011; `DebtAndCapitalLeaseObligations` 0001551152-24-000011 |
| Long-term debt / equity | 5.73x | total debt / equity | `DebtAndCapitalLeaseObligations` 0001551152-24-000011; `StockholdersEquity` 0001551152-24-000011 |
| Dividend payout | 216.7% | dividends paid / net income | `PaymentsOfDividends` 0001551152-24-000011; `NetIncomeLoss` 0001551152-24-000011 |
| R&D expense | $7.67bn | rnd | `ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost` 0001551152-24-000011 |
| R&D / revenue | 14.1% | R&D / revenue | `ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost` 0001551152-24-000011; `Revenues` 0001551152-24-000011 |
| Shares outstanding (cover page) | 1,766.5m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001551152-24-000011 |

## Five fiscal years

| Item | 2019 | 2020 | 2021 | 2022 | 2023 |
|---|---|---|---|---|---|
| Revenue | $33.27bn | $45.80bn | $56.20bn | $58.05bn | $54.32bn |
| Net income | $7.88bn | $4.62bn | $11.54bn | $11.84bn | $4.86bn |
| Operating cash flow | $13.32bn | $17.59bn | $22.78bn | $24.94bn | $22.84bn |
| Capex | $552.0m | $798.0m | $787.0m | $695.0m | $777.0m |
| Long-term debt | $67.23bn | $84.95bn | $75.96bn | $63.13bn | $59.24bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +13.0% a year from fiscal 2019 to 2023 ($33.27bn to $54.32bn).
- Free cash flow was $22.06bn against net income of $4.86bn: cash earnings exceeded accounting earnings.
- R&D / revenue of 14.1% is below the median of the 3 biopharma companies in this set (127.2%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2020-12-31-XLV | 2020-12-31 | NO TRADE | G3 track record not validated | SUPPORTIVE / SUPPORTIVE |
| FB631-2024-09-30-S1 | 2024-09-30 | NO TRADE | FB63.1 case | NEGATIVE / SUPPORTIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Health Care sector research]] · [[A pre-revenue company is analysed by cash runway, burn and dilution, not by margins]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
