---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 315852
ticker: RRC
sic: "1311"
research_profile: ENERGY_PRODUCER
as_of: 2019-06-28
fiscal_year: 2018-12-31
tags:
  - sector/energy
  - type/company
sources:
  - data/fb64/cases/FB64-B-2019-06-28-XLE/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000315852.json
---

# Range Resources Corp (RRC)

> [!info] Built only from SEC filings filed on or before 2019-06-28 (source: `data/fb64/cases/FB64-B-2019-06-28-XLE/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: RANGE RESOURCES CORP; CIK 315852; SIC 1311
- ticker used here: RRC
- research profile: **ENERGY_PRODUCER** (SIC 1311 -> ENERGY_PRODUCER)
- methods: [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]

## Fiscal year ending 2018-12-31 (10-K filed 2019-02-25)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $3.28bn | revenue | `Revenues` 0001564590-19-004113 |
| Net income | -$1.75bn | net_income | `NetIncomeLoss` 0001564590-19-004113 |
| Operating cash flow | $990.7m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001564590-19-004113 |
| Capital expenditure | $1.5m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-19-004113 |
| Total assets | $9.71bn | assets | `Assets` 0001564590-19-004113 |
| Equity | $4.06bn | equity | `StockholdersEquity` 0001564590-19-004113 |
| Cash | $545,000 | cash | `CashAndCashEquivalentsAtCarryingValue` 0001564590-19-004113 |
| Free cash flow | $989.2m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001564590-19-004113; `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-19-004113 |
| Total debt | $3.87bn | long-term debt (non-current) + current debt | `LongTermDebtNoncurrent` 0001564590-19-004113 |
| Net margin | -53.2% | net income / revenue | `NetIncomeLoss` 0001564590-19-004113; `Revenues` 0001564590-19-004113 |
| Gross margin | 84.9% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `Revenues` 0001564590-19-004113; `CostOfGoodsAndServicesSold` 0001564590-19-004113 |
| Revenue growth | 25.7% | revenue / prior-year revenue - 1 | `Revenues` 0001564590-19-004113; `Revenues` 0001564590-19-004113 |
| Operating cash flow / debt | 25.6% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001564590-19-004113; `LongTermDebtNoncurrent` 0001564590-19-004113 |
| Long-term debt / equity | 0.95x | total debt / equity | `LongTermDebtNoncurrent` 0001564590-19-004113; `StockholdersEquity` 0001564590-19-004113 |
| Capex / depreciation | 0.00x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-19-004113; `DepreciationDepletionAndAmortization` 0001564590-19-004113 |
| Capex / operating cash flow | 0.1% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-19-004113; `NetCashProvidedByUsedInOperatingActivities` 0001564590-19-004113 |
| Capex / revenue | 0.0% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-19-004113; `Revenues` 0001564590-19-004113 |
| Shares outstanding (cover page) | 250.2m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001564590-19-004113 |

Not reported as a number, with the reason:

- Operating margin: UNAVAILABLE: missing operating_income (concepts ['OperatingIncomeLoss'])
- EBITDA: UNAVAILABLE: no operating income
- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: UNAVAILABLE: no interest expense or operating income
- Dividend payout: SUPPRESSED: a payout ratio on a loss is meaningless

## Five fiscal years

| Item | 2014 | 2015 | 2016 | 2017 | 2018 |
|---|---|---|---|---|---|
| Revenue | $2.43bn | $1.60bn | $1.10bn | $2.61bn | $3.28bn |
| Net income | $634.4m | -$713.7m | -$521.4m | $333.1m | -$1.75bn |
| Operating cash flow | $974.4m | $691.4m | $387.1m | $816.3m | $990.7m |
| Capex | $11.9m | $4.4m | $3.1m | $5.7m | $1.5m |
| Long-term debt | $3.07bn | $2.69bn | $4.14bn | $4.11bn | $3.87bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +7.9% a year from fiscal 2014 to 2018 ($2.43bn to $3.28bn).
- Free cash flow was $989.2m against net income of -$1.75bn: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- **PRIORITY_PICKS_SMALLER**: year ending 2018-12-31: the map picks Revenues 3,282,645,000; RevenueFromContractWithCustomerExcludingAssessedTax 3,333,836,000 (+1.6%); likely cause: total Revenues smaller than contract revenue: usually derivative losses or other non-contract items netted into the total (energy producers' commodity hedges, utilities' alternative revenue programs); check the income statement
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2019-06-28-XLE | 2019-06-28 | NO TRADE | G2 two negative lines | NEGATIVE / NEGATIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Energy sector research]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
