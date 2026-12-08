---
categories:
  - "[[Research]]"
type: question
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "HQ1"
status: "ANSWERED"
tags:
  - type/research
  - domain/methods
---

# HQ1 - Why could a company's stock fall even when earnings rise

**Question.** Why could a company's stock fall even when earnings rise?

Answered from computed evidence: 5 mechanisms, 18 figures naming their filing. The answer shows each mechanism at work; it does not say which one dominates.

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

## Dilution: total earnings vs per share

net income can grow while earnings per share do not, if the share count grows faster.

- COP fiscal 2022: diluted shares up while net income rose (per-share growth lower than total)

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| COP shares_diluted for the year ended 2021-12-31 | 1.3m | `WeightedAverageNumberOfDilutedSharesOutstanding` | 2021-12-31 | 0001562762-22-000031 | 2022-02-17 |
| COP shares_diluted for the year ended 2022-12-31 | 1.28bn | `WeightedAverageNumberOfDilutedSharesOutstanding` | 2022-12-31 | 0001163165-23-000006 | 2023-02-16 |
| COP net_income for the year ended 2021-12-31 | 8.08bn | `NetIncomeLoss` | 2021-12-31 | 0001562762-22-000031 | 2022-02-17 |
| COP net_income for the year ended 2022-12-31 | 18.68bn | `NetIncomeLoss` | 2022-12-31 | 0001163165-23-000006 | 2023-02-16 |

## Discount rate and multiple compression

a higher interest rate lowers the valuation multiple, so the price can fall while earnings rise.

- Energy fund return vs the 10-year yield: beta +0.049 (t +3.3, 2013-01..2026-11): a higher discount rate lowers the value of long-dated cash flows
- Health Care fund return vs the 10-year yield: beta -0.028 (t -2.9, 2013-01..2026-11): a higher discount rate lowers the value of long-dated cash flows
- Financials fund return vs the 10-year yield: beta +0.069 (t +4.4, 2013-01..2026-11): a higher discount rate lowers the value of long-dated cash flows

No filing-level figures in this record (its evidence is a registered test result, a market-data series or a source named above).

## One-off or non-operating items

one-time gains lift reported earnings without lifting the business; impairments do the reverse.

- VZ fiscal 2023: goodwill impairment of $5.8bn in net income

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| VZ goodwill_impairment for the year ended 2023-12-31 | 5.84bn | `GoodwillImpairmentLoss` | 2023-12-31 | 0000732712-24-000010 | 2024-02-09 |
| VZ net_income for the year ended 2023-12-31 | 11.61bn | `NetIncomeLoss` | 2023-12-31 | 0000732712-24-000010 | 2024-02-09 |

## Expectations already priced in

the price reflected higher expected growth; results that are good but below expectations lower the price (consensus estimates are needed to measure it).

- 25 of 85 S&P 500 companies with net income and cash flow both up 15%+ in their latest year had a lower share price over the 252 days to 2026-12-07; fallers' median earnings-yield rank in sector 0.562, risers' 0.39649999999999996 (multiples compressed)

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| FICO net_income for the year ended 2025-09-30 | 651.9m | `NetIncomeLoss` | 2025-09-30 | 0000814547-25-000030 | 2025-11-07 |
| FICO net_income for the year ended 2026-09-30 | 835.0m | `NetIncomeLoss` | 2026-09-30 | 0000814547-26-000042 | 2026-11-06 |
| FICO ocf for the year ended 2025-09-30 | 778.8m | `NetCashProvidedByUsedInOperatingActivities` | 2025-09-30 | 0000814547-25-000030 | 2025-11-07 |
| FICO ocf for the year ended 2026-09-30 | 1.07bn | `NetCashProvidedByUsedInOperatingActivities` | 2026-09-30 | 0000814547-26-000042 | 2026-11-06 |

## Competing explanations

- dilution: total earnings vs per share: net income can grow while earnings per share do not, if the share count grows faster
- discount rate and multiple compression: a higher interest rate lowers the valuation multiple, so the price can fall while earnings rise
- one-off or non-operating items: one-time gains lift reported earnings without lifting the business; impairments do the reverse

## Missing evidence

- pre-event consensus estimates (not in an allowed source)

## Follow-up

- register a fundamental test for 'earnings quality and cash conversion' across the panel
- ask BOT 1 for the missing data named above

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[Interest-rate changes reach every sector through a different channel]]
