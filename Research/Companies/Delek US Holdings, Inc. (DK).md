---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1694426
ticker: DK
sic: "2911"
research_profile: ENERGY_PRODUCER
as_of: 2023-09-29
fiscal_year: 2022-12-31
tags:
  - sector/energy
  - type/company
sources:
  - data/fb631/cases/FB631-2023-09-29-S3/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001694426.json
---

# Delek US Holdings, Inc. (DK)

> [!info] Built only from SEC filings filed on or before 2023-09-29 (source: `data/fb631/cases/FB631-2023-09-29-S3/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Delek US Holdings, Inc.; CIK 1694426; SIC 2911
- ticker used here: DK
- research profile: **ENERGY_PRODUCER** (SIC 2911 -> ENERGY_PRODUCER)
- methods: [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]

## Fiscal year ending 2022-12-31 (10-K filed 2023-03-01)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $20.25bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001694426-23-000007 |
| Net income | $257.1m | net_income | `NetIncomeLoss` 0001694426-23-000007 |
| Operating cash flow | $425.3m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001694426-23-000007 |
| Capital expenditure | $311.4m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001694426-23-000007 |
| Total assets | $8.19bn | assets | `Assets` 0001694426-23-000007 |
| Equity | $1.07bn | equity | `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest` 0001694426-23-000007 |
| Cash | $841.3m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001694426-23-000007 |
| Free cash flow | $113.9m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001694426-23-000007; `PaymentsToAcquirePropertyPlantAndEquipment` 0001694426-23-000007 |
| Total debt | $3.05bn | LongTermDebt | `LongTermDebt` 0001694426-23-000007 |
| Net margin | 1.3% | net income / revenue | `NetIncomeLoss` 0001694426-23-000007; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001694426-23-000007 |
| Gross margin | 4.6% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001694426-23-000007; `CostOfRevenue` 0001694426-23-000007 |
| Operating margin | 2.4% | operating income / revenue | `OperatingIncomeLoss` 0001694426-23-000007; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001694426-23-000007 |
| Revenue growth | 90.1% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001694426-23-000007; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001694426-23-000007 |
| EBITDA | $776.5m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001694426-23-000007; `DepreciationDepletionAndAmortization` 0001694426-23-000007 |
| Debt / EBITDA | 3.93x | total debt / EBITDA | `LongTermDebt` 0001694426-23-000007; `OperatingIncomeLoss` 0001694426-23-000007 |
| Interest coverage | 2.62x | operating income / interest expense | `OperatingIncomeLoss` 0001694426-23-000007; `InterestPaidNet` 0001694426-23-000007 |
| Operating cash flow / debt | 13.9% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001694426-23-000007; `LongTermDebt` 0001694426-23-000007 |
| Long-term debt / equity | 2.86x | total debt / equity | `LongTermDebt` 0001694426-23-000007; `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest` 0001694426-23-000007 |
| Capex / depreciation | 1.09x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001694426-23-000007; `DepreciationDepletionAndAmortization` 0001694426-23-000007 |
| Capex / operating cash flow | 73.2% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001694426-23-000007; `NetCashProvidedByUsedInOperatingActivities` 0001694426-23-000007 |
| Capex / revenue | 1.5% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001694426-23-000007; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001694426-23-000007 |
| Dividend payout | 16.6% | dividends paid / net income | `PaymentsOfDividends` 0001694426-23-000007; `NetIncomeLoss` 0001694426-23-000007 |
| Shares outstanding (cover page) | 66.9m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001694426-23-000007 |

## Five fiscal years

| Item | 2018 | 2019 | 2020 | 2021 | 2022 |
|---|---|---|---|---|---|
| Revenue | $10.23bn | $9.30bn | $7.30bn | $10.65bn | $20.25bn |
| Net income | $340.1m | $310.6m | -$611.4m | -$128.3m | $257.1m |
| Operating cash flow | $560.3m | $575.2m | -$282.9m | $371.4m | $425.3m |
| Capex | $322.0m | $413.0m | $269.4m | $222.2m | $311.4m |
| Long-term debt | $1.75bn | $2.03bn | $2.31bn | $2.13bn | $2.98bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +18.6% a year from fiscal 2018 to 2022 ($10.23bn to $20.25bn).
- Free cash flow was $113.9m against net income of $257.1m: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 3.93x is above the median of the 3 energy producer companies in this set (0.93x).
- Interest coverage of 2.62x is below the median of the 3 energy producer companies in this set (17.22x).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2023-09-29-S3 | 2023-09-29 | NO TRADE | FB63.1 case | SUPPORTIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Energy sector research]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
