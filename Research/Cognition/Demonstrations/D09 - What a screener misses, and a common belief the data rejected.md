---
categories:
  - "[[Research]]"
type: demonstration
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "D09"
kind: "contrarian reasoning"
tags:
  - type/case-study
  - domain/methods
---

# D09 - What a screener misses, and a common belief the data rejected

> [!info] contrarian reasoning. Started from an owner-style question (Phase 13); selected by the owner's question list; answered by tools/fb71/qa.py from computed evidence.

**Trigger.** What would an experienced contrarian investor investigate that a conventional stock screener might miss?

**Why selected.** one of the six hard questions the FB71 brief names

## Steps

- 6 mechanisms with 19 figures that name their filing

## Evidence

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| DUK net_income for the year ended 2020-12-31 | 1.38bn | `NetIncomeLoss` | 2020-12-31 | 0001326160-21-000063 | 2021-02-25 |
| DUK net_income for the year ended 2021-12-31 | 3.91bn | `NetIncomeLoss` | 2021-12-31 | 0001326160-22-000072 | 2022-02-24 |
| DUK ocf for the year ended 2020-12-31 | 8.86bn | `NetCashProvidedByUsedInOperatingActivities` | 2020-12-31 | 0001326160-21-000063 | 2021-02-25 |
| DUK ocf for the year ended 2021-12-31 | 8.29bn | `NetCashProvidedByUsedInOperatingActivities` | 2021-12-31 | 0001326160-22-000072 | 2022-02-24 |
| DAL restructuring charges, fiscal 2020 (48.1% of revenue) | 8.22bn | `RestructuringCharges` | 2020-12-31 | 0000027904-21-000003 | 2021-02-12 |
| DAL operating_income for the year ended 2020-12-31 | -12.47bn | `OperatingIncomeLoss` | 2020-12-31 | 0000027904-21-000003 | 2021-02-12 |
| DAL operating_income for the year ended 2021-12-31 | 1.89bn | `OperatingIncomeLoss` | 2021-12-31 | 0000027904-22-000003 | 2022-02-11 |
| GEN net_income for the year ended 2020-04-03 | 3.89bn | `NetIncomeLoss` | 2020-04-03 | 0000849399-20-000004 | 2020-05-28 |
| GEN ocf for the year ended 2020-04-03 | -861.0m | `NetCashProvidedByUsedInOperatingActivities` | 2020-04-03 | 0000849399-20-000004 | 2020-05-28 |
| GEN net_income for the year ended 2021-04-02 | 554.0m | `NetIncomeLoss` | 2021-04-02 | 0000849399-21-000010 | 2021-05-21 |

## Explanations considered

- earnings quality and cash conversion: net income can rise on accruals while operating cash flow falls; investors who look at cash discount the earnings
- temporary versus structural: a screener sees a bad year; the question is whether the cause (a restructuring charge) is temporary
- accounting quality and restatements: re-presentations and classification changes make screened growth and margins wrong
- cash conversion (accruals): earnings ahead of cash tend to fade; a screener on earnings misses it
- capital allocation: how management spends cash (acquisitions, buybacks, dividends) decides future returns; FB71 found one common belief about it falsified
- hidden balance-sheet risk: held-to-maturity losses, pensions and off-balance-sheet items do not show in earnings screens

## Findings

- DUK fiscal 2021: net income up, operating cash flow down
- DOW fiscal 2024: net income up, operating cash flow down
- after restructuring years, underlying operating margin beat the sector median change by +1.2% (median, 223 cases, registered test T1); a matched mean-reversion control (T7) decides whether that is more than a bad year reverting
- 6 S&P 500 companies re-presented last year's revenue by more than 20% in their latest 10-K (divestitures, mergers, definition changes): a screen on first-filed growth mixes two businesses
- companies in the top accrual quintile had a median next-year change in net income / assets of -0.18% vs +2.75% for the bottom quintile (4919 company-years, registered test T3)
- companies spending over half their operating cash flow on acquisitions did NOT see worse sector-relative returns on assets two years later (median +0.10% vs +0.00%; registered test T5 falsified the idea)
- SVB Financial end-2022: held-to-maturity unrealised loss -95% of equity, invisible in earnings
- registered test T5 FALSIFIED the belief that heavy acquirers earn lower returns later: acquirers' median sector-relative change in return on assets +0.10% vs +0.00% ([[H71-0004 Companies that spend most of their cash flow on acquisitions earn lower returns afterwards]])

## Counterarguments

- temporary versus structural: a screener sees a bad year; the question is whether the cause (a restructuring charge) is temporary
- accounting quality and restatements: re-presentations and classification changes make screened growth and margins wrong
- cash conversion (accruals): earnings ahead of cash tend to fade; a screener on earnings misses it

**Conclusion.** a contrarian looks where a screener cannot: cash behind earnings, re-presented figures, balance-sheet losses outside earnings, and whether a bad year is temporary; FB71 also tested one popular contrarian belief (acquirers destroy returns) and the data rejected it

**Uncertainty.** the answer shows mechanisms at work, not their size across the market; missing: prices and expectations around each case (held by BOT 3; FB71 does not use them)

## Next research task

- register a fundamental test for 'earnings quality and cash conversion' across the panel
- ask BOT 1 for the missing data named above

## Notes created

- this note; [[H71-0004 Companies that spend most of their cash flow on acquisitions earn lower returns afterwards]], [[INV71-0015 Is there evidence for the mechanism 'Companies that spend most of]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
