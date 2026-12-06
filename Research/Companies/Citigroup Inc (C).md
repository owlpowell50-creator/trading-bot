---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 831001
ticker: C
sic: "6021"
research_profile: BANK
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/financials
  - type/company
sources:
  - data/fb68/sec/CIK0000831001.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000831001.json
---

# Citigroup Inc (C)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000831001.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: CITIGROUP INC; CIK 831001; SIC 6021 (National Commercial Banks); fiscal year ends 12-31
- ticker used here: C; tickers on file now: C, C-PN, C-PR
- names on file over time: TRAVELERS GROUP INC (1995-11-13 to 1998-09-10); TRAVELERS INC (1994-02-10 to 1995-01-30). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **BANK** (SIC 6021 -> BANK)
- methods: [[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]]
- not computed on purpose: gross_margin (banks have no cost of goods; revenue is interest and fees); debt_to_ebitda (deposits and borrowings are a bank's raw material, not leverage in the industrial sense); ev_to_ebitda (enterprise value is not defined for a deposit-funded balance sheet)

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-20)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $85.22bn | revenue | `Revenues` 0000831001-26-000011 |
| Net income | $14.31bn | net_income | `NetIncomeLoss` 0000831001-26-000011 |
| Operating cash flow | -$67.63bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000831001-26-000011 |
| Capital expenditure | $6.52bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000831001-26-000011 |
| Total assets | $2,657.20bn | assets | `Assets` 0000831001-26-000011 |
| Equity | $212.29bn | equity | `StockholdersEquity` 0000831001-26-000011 |
| Cash | $349.58bn | cash | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` 0000831001-26-000011 |
| Free cash flow | -$74.15bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000831001-26-000011; `PaymentsToAcquirePropertyPlantAndEquipment` 0000831001-26-000011 |
| Total debt | $367.70bn | LongTermDebt + short-term borrowings | `LongTermDebt` 0000831001-26-000011; `ShortTermBorrowings` 0000831001-26-000011 |
| Dividend payout | 37.6% | dividends paid / net income | `PaymentsOfDividends` 0000831001-26-000011; `NetIncomeLoss` 0000831001-26-000011 |
| Net interest income | $59.79bn | interest income - interest expense | `InterestIncomeExpenseNet` 0000831001-26-000011 |
| Provision for credit losses | $9.50bn | provision | `FinancingReceivableExcludingAccruedInterestCreditLossExpenseReversal` 0000831001-26-000011 |
| Deposits | $1,403.57bn | deposits | `Deposits` 0000831001-26-000011 |
| Loans | $732.98bn | loans | `FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss` 0000831001-26-000011 |
| Loans / deposits | 52.2% | loans / deposits | `FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss` 0000831001-26-000011; `Deposits` 0000831001-26-000011 |
| Equity / assets | 8.0% | equity / total assets (a simple leverage measure; not CET1) | `StockholdersEquity` 0000831001-26-000011; `Assets` 0000831001-26-000011 |
| Return on assets | 0.5% | net income / year-end total assets | `NetIncomeLoss` 0000831001-26-000011; `Assets` 0000831001-26-000011 |
| Return on equity | 6.7% | net income / year-end equity | `NetIncomeLoss` 0000831001-26-000011; `StockholdersEquity` 0000831001-26-000011 |
| Efficiency ratio | 64.7% | noninterest expense / (net interest income + noninterest income) | `NoninterestExpense` 0000831001-26-000011; `InterestIncomeExpenseNet` 0000831001-26-000011 |
| Provision / loans | 1.3% | provision / loans | `FinancingReceivableExcludingAccruedInterestCreditLossExpenseReversal` 0000831001-26-000011; `FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss` 0000831001-26-000011 |
| Unrealised HTM gain (loss) / equity | -4.9% | (held-to-maturity fair value - amortised cost) / equity: losses the balance sheet does not show | `DebtSecuritiesHeldToMaturityExcludingAccruedInterestAfterAllowanceForCreditLoss` 0000831001-26-000011; `HeldToMaturitySecuritiesFairValue` 0000831001-26-000011 |
| Shares outstanding (cover page) | 1,749.3m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000831001-26-000011 |

Not reported as a number, with the reason:

- CET1 ratio: NOT IN XBRL: regulatory capital ratios are reported to bank supervisors (FR Y-9C, Call Reports) and in text, not as us-gaap facts

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Net interest income | $42.49bn | $48.67bn | $54.90bn | $54.09bn | $59.79bn |
| Provision | -$3.10bn | $4.75bn | $7.79bn | $9.73bn | $9.50bn |
| Net income | $21.95bn | $14.85bn | $9.23bn | $12.68bn | $14.31bn |
| Deposits | $1,317.23bn | $1,365.95bn | $1,308.68bn | $1,284.46bn | $1,403.57bn |
| Equity | $201.97bn | $201.19bn | $205.45bn | $208.60bn | $212.29bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Efficiency ratio of 64.7% is above the median of the 7 bank companies in this set (59.9%).
- Loans / deposits of 52.2% is below the median of the 6 bank companies in this set (57.7%).
- Held-to-maturity securities carried an unrealised loss equal to 4.9% of equity, which the balance sheet does not show (they are held at amortised cost).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Financials sector research]] · [[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]] · [[Financial data defect registry]]
