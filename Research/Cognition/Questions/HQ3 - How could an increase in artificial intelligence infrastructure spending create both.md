---
categories:
  - "[[Research]]"
type: question
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "HQ3"
status: "ANSWERED"
tags:
  - type/research
  - domain/methods
---

# HQ3 - How could an increase in artificial intelligence infrastructure spending create both

**Question.** How could an increase in artificial intelligence infrastructure spending create both winners and losers?

Answered from computed evidence: 4 mechanisms, 25 figures naming their filing. The answer shows each mechanism at work; it does not say which one dominates.

## Suppliers gain revenue from the spending

one industry's capital spending is its suppliers' revenue: chip makers and equipment suppliers.

- the five largest cloud spenders' capex growth and S&P 500 semiconductor revenue growth correlated 0.88 in the same year over 13 years (registered test T4)

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| META capex for the year ended 2024-12-31 | 37.26bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2024-12-31 | 0001326801-25-000017 | 2025-01-30 |
| META capex for the year ended 2025-12-31 | 69.69bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2025-12-31 | 0001628280-26-003942 | 2026-01-29 |
| GOOG capex for the year ended 2024-12-31 | 52.53bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2024-12-31 | 0001652044-25-000014 | 2025-02-05 |
| GOOG capex for the year ended 2025-12-31 | 91.45bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2025-12-31 | 0001652044-26-000018 | 2026-02-05 |

## Spenders carry capex and depreciation

the spenders' free cash flow falls and depreciation rises for years; returns depend on future revenue.

- META fiscal 2025: capex 60% of operating cash flow; depreciation +20%
- GOOGL fiscal 2025: capex 56% of operating cash flow; depreciation +38%

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| META capex for the year ended 2025-12-31 | 69.69bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2025-12-31 | 0001628280-26-003942 | 2026-01-29 |
| META ocf for the year ended 2025-12-31 | 115.80bn | `NetCashProvidedByUsedInOperatingActivities` | 2025-12-31 | 0001628280-26-003942 | 2026-01-29 |
| META da for the year ended 2024-12-31 | 15.50bn | `DepreciationDepletionAndAmortization` | 2024-12-31 | 0001326801-25-000017 | 2025-01-30 |
| META da for the year ended 2025-12-31 | 18.62bn | `DepreciationDepletionAndAmortization` | 2025-12-31 | 0001628280-26-003942 | 2026-01-29 |

## Power demand and utility investment

data centres need electricity: utilities invest more (rate base growth) but must finance it.

- SO capex +42% in fiscal 2025 (2.1x depreciation)
- DUK capex +14% in fiscal 2025 (1.8x depreciation)
- ETR capex +59% in fiscal 2025 (3.3x depreciation)
- left out: NEE, AEP, D: capex or depreciation missing, or standard-concept capex below half of depreciation (only part of construction spending is in us-gaap XBRL)

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| SO capex for the year ended 2024-12-31 | 8.96bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2024-12-31 | 0000092122-25-000018 | 2025-02-20 |
| SO capex for the year ended 2025-12-31 | 12.74bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2025-12-31 | 0000092122-26-000006 | 2026-02-19 |
| SO da for the year ended 2025-12-31 | 6.03bn | `DepreciationAmortizationAndAccretionNet` | 2025-12-31 | 0000092122-26-000006 | 2026-02-19 |
| DUK capex for the year ended 2024-12-31 | 12.28bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2024-12-31 | 0001326160-25-000072 | 2025-02-27 |

## Overbuild and the capex cycle

booms end in overcapacity and inventory corrections that hit suppliers; displaced incumbents and input-cost payers lose.

- after the 2021 surge, spender capex growth fell to -4% in 2023 and supplier revenue -10%: booms can end in an inventory and capacity correction

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| MSFT capex for the year ended 2019-06-30 | 13.93bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2019-06-30 | 0001564590-19-027952 | 2019-08-01 |
| AMZN capex for the year ended 2019-12-31 | 16.86bn | `PaymentsToAcquireProductiveAssets` | 2019-12-31 | 0001018724-20-000004 | 2020-01-31 |

## Competing explanations

- spenders carry capex and depreciation: the spenders' free cash flow falls and depreciation rises for years; returns depend on future revenue
- power demand and utility investment: data centres need electricity: utilities invest more (rate base growth) but must finance it
- overbuild and the capex cycle: booms end in overcapacity and inventory corrections that hit suppliers; displaced incumbents and input-cost payers lose

## Missing evidence

- prices and expectations around each case (held by BOT 3; FB71 does not use them)

## Follow-up

- register a fundamental test for 'suppliers gain revenue from the spending' across the panel
- ask BOT 1 for the missing data named above

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[Interest-rate changes reach every sector through a different channel]]
