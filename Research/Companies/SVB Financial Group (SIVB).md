---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 719739
ticker: SIVB
sic: "6022"
research_profile: BANK
as_of: 2026-12-06
fiscal_year: 2022-12-31
tags:
  - sector/financials
  - type/company
sources:
  - data/fb68/sec/CIK0000719739.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000719739.json
---

# SVB Financial Group (SIVB)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000719739.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: SVB FINANCIAL GROUP; CIK 719739; SIC 6022 (State Commercial Banks); fiscal year ends 12-31
- ticker used here: SIVB
- names on file over time: SILICON VALLEY BANCSHARES (1995-04-13 to 2005-05-24). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **BANK** (SIC 6022 -> BANK)
- methods: [[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]]
- not computed on purpose: gross_margin (banks have no cost of goods; revenue is interest and fees); debt_to_ebitda (deposits and borrowings are a bank's raw material, not leverage in the industrial sense); ev_to_ebitda (enterprise value is not defined for a deposit-funded balance sheet)

## Fiscal year ending 2022-12-31 (10-K filed 2023-02-24)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $1.50bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000719739-23-000021 |
| Net income | $1.61bn | net_income | `ProfitLoss` 0000719739-23-000021 |
| Operating cash flow | $2.86bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000719739-23-000021 |
| Capital expenditure | $215.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000719739-23-000021 |
| Total assets | $211.79bn | assets | `Assets` 0000719739-23-000021 |
| Equity | $16.00bn | equity | `StockholdersEquity` 0000719739-23-000021 |
| Cash | $13.80bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000719739-23-000021 |
| Free cash flow | $2.65bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000719739-23-000021; `PaymentsToAcquirePropertyPlantAndEquipment` 0000719739-23-000021 |
| Total debt | $18.93bn | LongTermDebt + short-term borrowings | `LongTermDebt` 0000719739-23-000021; `ShortTermBorrowings` 0000719739-23-000021 |
| Dividend payout | 10.1% | dividends paid / net income | `PaymentsOfDividends` 0000719739-23-000021; `ProfitLoss` 0000719739-23-000021 |
| Net interest income | $4.49bn | interest income - interest expense | `InterestIncomeExpenseNet` 0000719739-23-000021 |
| Provision for credit losses | $420.0m | provision | `ProvisionForLoanLeaseAndOtherLosses` 0000719739-23-000021 |
| Deposits | $173.11bn | deposits | `Deposits` 0000719739-23-000021 |
| Loans | $73.61bn | loans | `NotesReceivableNet` 0000719739-23-000021 |
| Loans / deposits | 42.5% | loans / deposits | `NotesReceivableNet` 0000719739-23-000021; `Deposits` 0000719739-23-000021 |
| Equity / assets | 7.6% | equity / total assets (a simple leverage measure; not CET1) | `StockholdersEquity` 0000719739-23-000021; `Assets` 0000719739-23-000021 |
| Return on assets | 0.8% | net income / year-end total assets | `ProfitLoss` 0000719739-23-000021; `Assets` 0000719739-23-000021 |
| Return on equity | 10.1% | net income / year-end equity | `ProfitLoss` 0000719739-23-000021; `StockholdersEquity` 0000719739-23-000021 |
| Efficiency ratio | 58.3% | noninterest expense / (net interest income + noninterest income) | `NoninterestExpense` 0000719739-23-000021; `InterestIncomeExpenseNet` 0000719739-23-000021 |
| Provision / loans | 0.6% | provision / loans | `ProvisionForLoanLeaseAndOtherLosses` 0000719739-23-000021; `NotesReceivableNet` 0000719739-23-000021 |
| Unrealised HTM gain (loss) / equity | -94.7% | (held-to-maturity fair value - amortised cost) / equity: losses the balance sheet does not show | `HeldToMaturitySecurities` 0000719739-23-000021; `HeldToMaturitySecuritiesFairValue` 0000719739-23-000021 |
| Shares outstanding (cover page) | 59.2m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000719739-23-000021 |

Not reported as a number, with the reason:

- CET1 ratio: NOT IN XBRL: regulatory capital ratios are reported to bank supervisors (FR Y-9C, Call Reports) and in text, not as us-gaap facts

## Five fiscal years

| Item | 2018 | 2019 | 2020 | 2021 | 2022 |
|---|---|---|---|---|---|
| Net interest income | $1.89bn | $2.10bn | $2.16bn | $3.18bn | $4.49bn |
| Provision | $87.9m | $107.0m | $220.0m | $123.0m | $420.0m |
| Net income | $1.01bn | $1.19bn | $1.29bn | $2.07bn | $1.61bn |
| Deposits | $49.33bn | $61.76bn | $101.98bn | $189.20bn | $173.11bn |
| Equity | $5.12bn | $6.47bn | $8.22bn | $16.24bn | $16.00bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Efficiency ratio of 58.3% is below the median of the 7 bank companies in this set (59.9%).
- Loans / deposits of 42.5% is below the median of the 6 bank companies in this set (57.7%).
- Held-to-maturity securities carried an unrealised loss equal to 94.7% of equity, which the balance sheet does not show (they are held at amortised cost).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Financials sector research]] · [[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]] · [[Financial data defect registry]]
