---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1158324
ticker: CCOI
sic: "4899"
research_profile: COMMUNICATION
as_of: 2020-06-30
fiscal_year: 2019-12-31
tags:
  - sector/communication-services
  - type/company
sources:
  - data/fb64/cases/FB64-B-2020-06-30-XLC/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001158324.json
---

# Cogent Communications Holdings, Inc. (CCOI)

> [!info] Built only from SEC filings filed on or before 2020-06-30 (source: `data/fb64/cases/FB64-B-2020-06-30-XLC/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: COGENT COMMUNICATIONS HOLDINGS, INC.; CIK 1158324; SIC 4899
- ticker used here: CCOI
- research profile: **COMMUNICATION** (SIC 4899 -> COMMUNICATION)
- methods: [[Share classes change who controls a company but not how its earnings are divided]]

## Fiscal year ending 2019-12-31 (10-K filed 2020-02-28)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $546.2m | revenue | `RevenueFromContractWithCustomerIncludingAssessedTax` 0001104659-20-026777 |
| Net income | $37.5m | net_income | `ProfitLoss` 0001104659-20-026777 |
| Operating cash flow | $148.8m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001104659-20-026777 |
| Capital expenditure | $47.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001104659-20-026777 |
| Total assets | $932.1m | assets | `Assets` 0001104659-20-026777 |
| Equity | -$203.7m | equity | `StockholdersEquity` 0001104659-20-026777 |
| Cash | $399.4m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001104659-20-026777 |
| Free cash flow | $101.9m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001104659-20-026777; `PaymentsToAcquirePropertyPlantAndEquipment` 0001104659-20-026777 |
| Total debt | $798.1m | LongTermDebt | `LongTermDebt` 0001104659-20-026777 |
| Net margin | 6.9% | net income / revenue | `ProfitLoss` 0001104659-20-026777; `RevenueFromContractWithCustomerIncludingAssessedTax` 0001104659-20-026777 |
| Gross margin | 59.8% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `RevenueFromContractWithCustomerIncludingAssessedTax` 0001104659-20-026777; `CostOfGoodsAndServicesSold` 0001104659-20-026777 |
| Operating margin | 18.4% | operating income / revenue | `OperatingIncomeLoss` 0001104659-20-026777; `RevenueFromContractWithCustomerIncludingAssessedTax` 0001104659-20-026777 |
| Revenue growth | 5.0% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerIncludingAssessedTax` 0001104659-20-026777; `RevenueFromContractWithCustomerIncludingAssessedTax` 0001104659-20-026777 |
| EBITDA | $180.5m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001104659-20-026777; `DepreciationDepletionAndAmortization` 0001104659-20-026777 |
| Debt / EBITDA | 4.42x | total debt / EBITDA | `LongTermDebt` 0001104659-20-026777; `OperatingIncomeLoss` 0001104659-20-026777 |
| Interest coverage | 1.75x | operating income / interest expense | `OperatingIncomeLoss` 0001104659-20-026777; `InterestExpense` 0001104659-20-026777 |
| Operating cash flow / debt | 18.6% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001104659-20-026777; `LongTermDebt` 0001104659-20-026777 |
| Capex / depreciation | 0.59x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001104659-20-026777; `DepreciationDepletionAndAmortization` 0001104659-20-026777 |
| Capex / operating cash flow | 31.6% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001104659-20-026777; `NetCashProvidedByUsedInOperatingActivities` 0001104659-20-026777 |
| Capex / revenue | 8.6% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001104659-20-026777; `RevenueFromContractWithCustomerIncludingAssessedTax` 0001104659-20-026777 |
| Dividend payout | 300.2% | dividends paid / net income | `PaymentsOfDividends` 0001104659-20-026777; `ProfitLoss` 0001104659-20-026777 |
| Shares outstanding (cover page) | 46.9m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001104659-20-026777 |

Not reported as a number, with the reason:

- Long-term debt / equity: SUPPRESSED: negative equity (buybacks or losses): the ratio is meaningless

## Five fiscal years

| Item | 2015 | 2016 | 2017 | 2018 | 2019 |
|---|---|---|---|---|---|
| Revenue | $404.2m | $446.9m | $485.2m | $520.2m | $546.2m |
| Net income | $4.9m | $14.9m | $5.9m | $28.7m | $37.5m |
| Operating cash flow | $83.8m | $108.0m | $111.7m | $133.9m | $148.8m |
| Capex | $35.6m | $45.2m | $45.8m | $49.9m | $47.0m |
| Long-term debt | $471.2m | $569.7m | $575.0m | $645.5m | $798.1m |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +7.8% a year from fiscal 2015 to 2019 ($404.2m to $546.2m).
- Free cash flow was $101.9m against net income of $37.5m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2020-06-30-XLC | 2020-06-30 | NO TRADE | G3 track record not validated | SUPPORTIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Communication Services sector research]] · [[Share classes change who controls a company but not how its earnings are divided]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
