---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 72971
ticker: WFC
sic: "6021"
research_profile: BANK
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/financials
  - type/company
sources:
  - data/fb68/sec/CIK0000072971.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000072971.json
---

# Wells Fargo & Company (WFC)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000072971.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: WELLS FARGO & COMPANY/MN; CIK 72971; SIC 6021 (National Commercial Banks); fiscal year ends 12-31
- ticker used here: WFC; tickers on file now: WFC, WFC-PY, WFC-PL, WFC-PC, WFCNP, WFC-PA, WFC-PD, WFC-PZ
- names on file over time: WELLS FARGO & CO/MN (1998-11-30 to 2012-04-10); NORWEST CORP (1994-09-12 to 1998-10-21). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **BANK** (SIC 6021 -> BANK)
- methods: [[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]]
- not computed on purpose: gross_margin (banks have no cost of goods; revenue is interest and fees); debt_to_ebitda (deposits and borrowings are a bank's raw material, not leverage in the industrial sense); ev_to_ebitda (enterprise value is not defined for a deposit-funded balance sheet)

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-24)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $83.70bn | revenue | `RevenuesNetOfInterestExpense` 0000072971-26-000133 |
| Net income | $21.34bn | net_income | `NetIncomeLoss` 0000072971-26-000133 |
| Operating cash flow | -$19.00bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000072971-26-000133 |
| Total assets | $2,148.63bn | assets | `Assets` 0000072971-26-000133 |
| Equity | $181.12bn | equity | `StockholdersEquity` 0000072971-26-000133 |
| Cash | $172.59bn | cash | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` 0000072971-26-000133 |
| Free cash flow | -$19.00bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000072971-26-000133 |
| Total debt | $193.03bn | LongTermDebt + short-term borrowings | `LongTermDebt` 0000072971-26-000133; `ShortTermBorrowings` 0000072971-26-000133 |
| Dividend payout | 25.5% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0000072971-26-000133; `NetIncomeLoss` 0000072971-26-000133 |
| Net interest income | $47.48bn | interest income - interest expense | `InterestIncomeExpenseNet` 0000072971-26-000133 |
| Provision for credit losses | $3.66bn | provision | `ProvisionForLoanLeaseAndOtherLosses` 0000072971-26-000133 |
| Deposits | $1,426.21bn | deposits | `Deposits` 0000072971-26-000133 |
| Equity / assets | 8.4% | equity / total assets (a simple leverage measure; not CET1) | `StockholdersEquity` 0000072971-26-000133; `Assets` 0000072971-26-000133 |
| Return on assets | 1.0% | net income / year-end total assets | `NetIncomeLoss` 0000072971-26-000133; `Assets` 0000072971-26-000133 |
| Return on equity | 11.8% | net income / year-end equity | `NetIncomeLoss` 0000072971-26-000133; `StockholdersEquity` 0000072971-26-000133 |
| Efficiency ratio | 65.5% | noninterest expense / (net interest income + noninterest income) | `NoninterestExpense` 0000072971-26-000133; `InterestIncomeExpenseNet` 0000072971-26-000133 |
| Unrealised HTM gain (loss) / equity | -17.8% | (held-to-maturity fair value - amortised cost) / equity: losses the balance sheet does not show | `DebtSecuritiesHeldToMaturityExcludingAccruedInterestAfterAllowanceForCreditLoss` 0000072971-26-000133; `HeldToMaturitySecuritiesFairValue` 0000072971-26-000133 |
| Shares outstanding (cover page) | 3,085.6m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000072971-26-000133 |

Not reported as a number, with the reason:

- Capital expenditure: UNAVAILABLE: none of ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate', 'PaymentsForCapitalImprovements'] filed for 2025-12-31
- Loans: UNAVAILABLE: none of ['LoansAndLeasesReceivableNetReportedAmount', 'FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss', 'LoansAndLeasesReceivableNetOfDeferredIncome', 'NotesReceivableNet'] filed for 2025-12-31
- Loans / deposits: UNAVAILABLE: missing loans (concepts ['LoansAndLeasesReceivableNetReportedAmount', 'FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss', 'LoansAndLeasesReceivableNetOfDeferredIncome'])
- Provision / loans: UNAVAILABLE: provision / loans
- CET1 ratio: NOT IN XBRL: regulatory capital ratios are reported to bank supervisors (FR Y-9C, Call Reports) and in text, not as us-gaap facts

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Net interest income | $35.78bn | $44.95bn | $52.38bn | $47.68bn | $47.48bn |
| Provision | -$4.16bn | $1.53bn | $5.40bn | $4.33bn | $3.66bn |
| Net income | $22.11bn | $13.68bn | $19.14bn | $19.72bn | $21.34bn |
| Deposits | $1,482.48bn | $1,383.98bn | $1,358.17bn | $1,371.80bn | $1,426.21bn |
| Equity | $187.61bn | $180.23bn | $185.74bn | $179.12bn | $181.12bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Efficiency ratio of 65.5% is above the median of the 7 bank companies in this set (59.9%).
- Held-to-maturity securities carried an unrealised loss equal to 17.8% of equity, which the balance sheet does not show (they are held at amortised cost).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Financials sector research]] · [[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]] · [[Financial data defect registry]]
