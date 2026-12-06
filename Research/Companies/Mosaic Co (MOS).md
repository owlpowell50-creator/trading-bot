---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1285785
ticker: MOS
sic: "2870"
research_profile: MATERIALS
as_of: 2021-12-31
fiscal_year: 2020-12-31
tags:
  - sector/materials
  - type/company
sources:
  - data/fb64/cases/FB64-B-2021-12-31-XLB/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001285785.json
---

# Mosaic Co (MOS)

> [!info] Built only from SEC filings filed on or before 2021-12-31 (source: `data/fb64/cases/FB64-B-2021-12-31-XLB/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: MOSAIC CO; CIK 1285785; SIC 2870
- ticker used here: MOS
- research profile: **MATERIALS** (SIC 2870 -> MATERIALS)
- methods: [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]

## Fiscal year ending 2020-12-31 (10-K filed 2021-02-22)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $8.68bn | revenue | `Revenues` 0001618034-21-000003 |
| Net income | $666.1m | net_income | `NetIncomeLoss` 0001618034-21-000003 |
| Operating cash flow | $1.58bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001618034-21-000003 |
| Capital expenditure | $1.17bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001618034-21-000003 |
| Total assets | $19.79bn | assets | `Assets` 0001618034-21-000003 |
| Equity | $9.58bn | equity | `StockholdersEquity` 0001618034-21-000003 |
| Cash | $574.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001618034-21-000003 |
| Free cash flow | $412.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001618034-21-000003; `PaymentsToAcquirePropertyPlantAndEquipment` 0001618034-21-000003 |
| Total debt | $4.07bn | long-term debt (non-current) + current debt | `LongTermDebtAndCapitalLeaseObligations` 0001618034-21-000003 |
| Net margin | 7.7% | net income / revenue | `NetIncomeLoss` 0001618034-21-000003; `Revenues` 0001618034-21-000003 |
| Gross margin | 12.3% | gross profit / revenue | `GrossProfit` 0001618034-21-000003; `Revenues` 0001618034-21-000003 |
| Operating margin | 4.8% | operating income / revenue | `OperatingIncomeLoss` 0001618034-21-000003; `Revenues` 0001618034-21-000003 |
| Revenue growth | -2.5% | revenue / prior-year revenue - 1 | `Revenues` 0001618034-21-000003; `Revenues` 0001618034-21-000003 |
| EBITDA | $1.26bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001618034-21-000003; `DepreciationDepletionAndAmortization` 0001618034-21-000003 |
| Debt / EBITDA | 3.23x | total debt / EBITDA | `LongTermDebtAndCapitalLeaseObligations` 0001618034-21-000003; `OperatingIncomeLoss` 0001618034-21-000003 |
| Interest coverage | 1.93x | operating income / interest expense | `OperatingIncomeLoss` 0001618034-21-000003; `InterestExpense` 0001618034-21-000003 |
| Operating cash flow / debt | 38.8% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001618034-21-000003; `LongTermDebtAndCapitalLeaseObligations` 0001618034-21-000003 |
| Long-term debt / equity | 0.43x | total debt / equity | `LongTermDebtAndCapitalLeaseObligations` 0001618034-21-000003; `StockholdersEquity` 0001618034-21-000003 |
| Capex / depreciation | 1.38x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001618034-21-000003; `DepreciationDepletionAndAmortization` 0001618034-21-000003 |
| Capex / operating cash flow | 74.0% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001618034-21-000003; `NetCashProvidedByUsedInOperatingActivities` 0001618034-21-000003 |
| Capex / revenue | 13.5% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001618034-21-000003; `Revenues` 0001618034-21-000003 |
| Inventory days | 83 days | inventory / cost of revenue x 365 | `InventoryNet` 0001618034-21-000003; `CostOfGoodsAndServicesSold` 0001618034-21-000003 |
| Shares outstanding (cover page) | 379.1m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001618034-21-000003 |

Not reported as a number, with the reason:

- Receivable days: UNAVAILABLE: missing receivables (concepts ['AccountsReceivableNetCurrent'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2020-12-31

## Five fiscal years

| Item | 2016 | 2017 | 2018 | 2019 | 2020 |
|---|---|---|---|---|---|
| Revenue | $7.16bn | $7.41bn | $9.59bn | $8.91bn | $8.68bn |
| Net income | $297.8m | -$107.2m | $470.0m | -$1.07bn | $666.1m |
| Operating cash flow | $1.26bn | $935.5m | $1.41bn | $1.10bn | $1.58bn |
| Capex | $843.1m | $820.1m | $954.5m | $1.27bn | $1.17bn |
| Long-term debt | $3.78bn | $4.88bn | $4.49bn | $4.53bn | $4.07bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +4.9% a year from fiscal 2016 to 2020 ($7.16bn to $8.68bn).
- Free cash flow was $412.0m against net income of $666.1m: cash earnings fell short of accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2021-12-31-XLB | 2021-12-31 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Materials sector research]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
