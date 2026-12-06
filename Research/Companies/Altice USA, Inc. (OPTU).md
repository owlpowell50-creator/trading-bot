---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1702780
ticker: OPTU
sic: "4841"
research_profile: COMMUNICATION
as_of: 2019-12-31
fiscal_year: 2018-12-31
tags:
  - sector/communication-services
  - type/company
sources:
  - data/fb64/cases/FB64-B-2019-12-31-XLC/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001702780.json
---

# Altice USA, Inc. (OPTU)

> [!info] Built only from SEC filings filed on or before 2019-12-31 (source: `data/fb64/cases/FB64-B-2019-12-31-XLC/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Altice USA, Inc.; CIK 1702780; SIC 4841
- ticker used here: OPTU
- research profile: **COMMUNICATION** (SIC 4841 -> COMMUNICATION)
- methods: [[Share classes change who controls a company but not how its earnings are divided]]

## Fiscal year ending 2018-12-31 (10-K filed 2019-03-01)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $9.57bn | revenue | `Revenues` 0001628280-19-002370 |
| Net income | $18.8m | net_income | `NetIncomeLoss` 0001628280-19-002370 |
| Operating cash flow | $2.51bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001628280-19-002370 |
| Capital expenditure | $1.15bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001628280-19-002370 |
| Total assets | $33.61bn | assets | `Assets` 0001628280-19-002370 |
| Equity | $3.67bn | equity | `StockholdersEquity` 0001628280-19-002370 |
| Cash | $298.8m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001628280-19-002370 |
| Free cash flow | $1.35bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001628280-19-002370; `PaymentsToAcquirePropertyPlantAndEquipment` 0001628280-19-002370 |
| Total debt | $22.68bn | notes + secured debt + credit line + short-term borrowings (REIT-style tagging) | `SeniorNotes` 0001628280-19-002370; `SecuredLongTermDebt` 0001628280-19-002370 |
| Net margin | 0.2% | net income / revenue | `NetIncomeLoss` 0001628280-19-002370; `Revenues` 0001628280-19-002370 |
| Operating margin | 17.6% | operating income / revenue | `OperatingIncomeLoss` 0001628280-19-002370; `Revenues` 0001628280-19-002370 |
| Revenue growth | 2.8% | revenue / prior-year revenue - 1 | `Revenues` 0001628280-19-002370; `Revenues` 0001628280-19-002370 |
| EBITDA | $4.06bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001628280-19-002370; `DepreciationDepletionAndAmortization` 0001628280-19-002370 |
| Debt / EBITDA | 5.58x | total debt / EBITDA | `SeniorNotes` 0001628280-19-002370; `SecuredLongTermDebt` 0001628280-19-002370 |
| Interest coverage | 1.08x | operating income / interest expense | `OperatingIncomeLoss` 0001628280-19-002370; `InterestExpense` 0001628280-19-002370 |
| Operating cash flow / debt | 11.1% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001628280-19-002370; `SeniorNotes` 0001628280-19-002370 |
| Long-term debt / equity | 6.18x | total debt / equity | `SeniorNotes` 0001628280-19-002370; `SecuredLongTermDebt` 0001628280-19-002370 |
| Capex / depreciation | 0.48x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001628280-19-002370; `DepreciationDepletionAndAmortization` 0001628280-19-002370 |
| Capex / operating cash flow | 46.0% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001628280-19-002370; `NetCashProvidedByUsedInOperatingActivities` 0001628280-19-002370 |
| Capex / revenue | 12.1% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001628280-19-002370; `Revenues` 0001628280-19-002370 |
| Dividend payout | 7964.4% | dividends paid / net income | `PaymentsOfDividends` 0001628280-19-002370; `NetIncomeLoss` 0001628280-19-002370 |
| Shares outstanding (cover page) | 636.8m shares | sum of the cover-page counts per class | `EntityCommonStockSharesOutstanding` 0001628280-19-013363 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])

## Five fiscal years

| Item | 2016 | 2017 | 2018 |
|---|---|---|---|
| Revenue | $6.02bn | $9.31bn | $9.57bn |
| Net income | -$832.0m | $1.49bn | $18.8m |
| Operating cash flow | $1.18bn | $2.02bn | $2.51bn |
| Capex | $625.5m | $951.3m | $1.15bn |
| Long-term debt | $16.58bn | $15.35bn | $15.36bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +26.1% a year from fiscal 2016 to 2018 ($6.02bn to $9.57bn).
- Free cash flow was $1.35bn against net income of $18.8m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2019-12-31-XLC | 2019-12-31 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Communication Services sector research]] · [[Share classes change who controls a company but not how its earnings are divided]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
