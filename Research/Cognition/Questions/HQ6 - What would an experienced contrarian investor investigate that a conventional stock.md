---
categories:
  - "[[Research]]"
type: question
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "HQ6"
status: "ANSWERED"
tags:
  - type/research
  - domain/methods
---

# HQ6 - What would an experienced contrarian investor investigate that a conventional stock

**Question.** What would an experienced contrarian investor investigate that a conventional stock screener might miss?

Answered from computed evidence: 6 mechanisms, 19 figures naming their filing. The answer shows each mechanism at work; it does not say which one dominates.

## Earnings quality and cash conversion

net income can rise on accruals while operating cash flow falls; investors who look at cash discount the earnings.

- DUK fiscal 2021: net income up, operating cash flow down
- DOW fiscal 2024: net income up, operating cash flow down

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| DUK net_income for the year ended 2020-12-31 | 1.38bn | `NetIncomeLoss` | 2020-12-31 | 0001326160-21-000063 | 2021-02-25 |
| DUK net_income for the year ended 2021-12-31 | 3.91bn | `NetIncomeLoss` | 2021-12-31 | 0001326160-22-000072 | 2022-02-24 |
| DUK ocf for the year ended 2020-12-31 | 8.86bn | `NetCashProvidedByUsedInOperatingActivities` | 2020-12-31 | 0001326160-21-000063 | 2021-02-25 |
| DUK ocf for the year ended 2021-12-31 | 8.29bn | `NetCashProvidedByUsedInOperatingActivities` | 2021-12-31 | 0001326160-22-000072 | 2022-02-24 |

## Temporary versus structural

a screener sees a bad year; the question is whether the cause (a restructuring charge) is temporary.

- after restructuring years, underlying operating margin beat the sector median change by +1.2% (median, 223 cases, registered test T1); a matched mean-reversion control (T7) decides whether that is more than a bad year reverting

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| DAL restructuring charges, fiscal 2020 (48.1% of revenue) | 8.22bn | `RestructuringCharges` | 2020-12-31 | 0000027904-21-000003 | 2021-02-12 |
| DAL operating_income for the year ended 2020-12-31 | -12.47bn | `OperatingIncomeLoss` | 2020-12-31 | 0000027904-21-000003 | 2021-02-12 |
| DAL operating_income for the year ended 2021-12-31 | 1.89bn | `OperatingIncomeLoss` | 2021-12-31 | 0000027904-22-000003 | 2022-02-11 |

## Accounting quality and restatements

re-presentations and classification changes make screened growth and margins wrong.

- 6 S&P 500 companies re-presented last year's revenue by more than 20% in their latest 10-K (divestitures, mergers, definition changes): a screen on first-filed growth mixes two businesses

No filing-level figures in this record (its evidence is a registered test result, a market-data series or a source named above).

## Cash conversion (accruals)

earnings ahead of cash tend to fade; a screener on earnings misses it.

- companies in the top accrual quintile had a median next-year change in net income / assets of -0.18% vs +2.75% for the bottom quintile (4919 company-years, registered test T3)

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| GEN net_income for the year ended 2020-04-03 | 3.89bn | `NetIncomeLoss` | 2020-04-03 | 0000849399-20-000004 | 2020-05-28 |
| GEN ocf for the year ended 2020-04-03 | -861.0m | `NetCashProvidedByUsedInOperatingActivities` | 2020-04-03 | 0000849399-20-000004 | 2020-05-28 |
| GEN net_income for the year ended 2021-04-02 | 554.0m | `NetIncomeLoss` | 2021-04-02 | 0000849399-21-000010 | 2021-05-21 |

## Capital allocation

how management spends cash (acquisitions, buybacks, dividends) decides future returns; FB71 found one common belief about it falsified.

- companies spending over half their operating cash flow on acquisitions did NOT see worse sector-relative returns on assets two years later (median +0.10% vs +0.00%; registered test T5 falsified the idea)

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| TTWO acquisitions, fiscal 2023 (300991% of operating cash flow) | 3.31bn | `PaymentsToAcquireBusinessesNetOfCashAcquired` | 2023-03-31 | 0001628280-25-026694 | 2025-05-20 |
| TTWO ocf for the year ended 2023-03-31 | 1.1m | `NetCashProvidedByUsedInOperatingActivities` | 2023-03-31 | 0001628280-23-019851 | 2023-05-26 |

## Hidden balance-sheet risk

held-to-maturity losses, pensions and off-balance-sheet items do not show in earnings screens.

- SVB Financial end-2022: held-to-maturity unrealised loss -95% of equity, invisible in earnings

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| CIK 719739 htm_amortized for 2022-12-31 | 91.33bn | `HeldToMaturitySecurities` | 2022-12-31 | 0000719739-23-000021 | 2023-02-24 |
| CIK 719739 htm_fair for 2022-12-31 | 76.17bn | `HeldToMaturitySecuritiesFairValue` | 2022-12-31 | 0000719739-23-000021 | 2023-02-24 |
| CIK 719739 equity for 2022-12-31 | 16.00bn | `StockholdersEquity` | 2022-12-31 | 0000719739-23-000021 | 2023-02-24 |

## Competing explanations

- temporary versus structural: a screener sees a bad year; the question is whether the cause (a restructuring charge) is temporary
- accounting quality and restatements: re-presentations and classification changes make screened growth and margins wrong
- cash conversion (accruals): earnings ahead of cash tend to fade; a screener on earnings misses it

## Missing evidence

- prices and expectations around each case (held by BOT 3; FB71 does not use them)

## Follow-up

- register a fundamental test for 'earnings quality and cash conversion' across the panel
- ask BOT 1 for the missing data named above

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[Interest-rate changes reach every sector through a different channel]]
