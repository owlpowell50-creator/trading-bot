---
categories:
  - "[[Research]]"
type: demonstration
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "D10"
kind: "business model analysis"
tags:
  - type/case-study
  - domain/methods
---

# D10 - How Realty Income makes money, and why per-share figures matter

> [!info] business model analysis. Started from an owner-style question (Phase 13); selected by the owner's question list; answered by tools/fb71/qa.py from computed evidence.

**Trigger.** How does Realty Income make money, and how should its earnings be judged?

**Why selected.** one of the six hard questions the FB71 brief names

## Steps

- 0 mechanisms with 0 figures that name their filing

## Evidence

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| O stock_comp for the year ended 2025-12-31 | 30.8m | `ShareBasedCompensation` | 2025-12-31 | 0000726728-26-000011 | 2026-02-25 |
| O revenue for the year ended 2025-12-31 | 5.75bn | `Revenues` | 2025-12-31 | 0000726728-26-000011 | 2026-02-25 |
| O shares_diluted for the year ended 2022-12-31 | 612.2m | `WeightedAverageNumberOfDilutedSharesOutstanding` | 2022-12-31 | 0000726728-23-000044 | 2023-02-22 |
| O shares_diluted for the year ended 2025-12-31 | 908.3m | `WeightedAverageNumberOfDilutedSharesOutstanding` | 2025-12-31 | 0000726728-26-000011 | 2026-02-25 |
| O ocf for the year ended 2024-12-31 | 3.57bn | `NetCashProvidedByUsedInOperatingActivities` | 2024-12-31 | 0000726728-25-000055 | 2025-02-25 |
| O ocf for the year ended 2025-12-31 | 3.99bn | `NetCashProvidedByUsedInOperatingActivities` | 2025-12-31 | 0000726728-26-000011 | 2026-02-25 |

## Explanations considered

- a net-lease REIT collects long-term rents and grows by buying properties funded with new shares and debt
- its earnings are read as funds from operations (net income plus real-estate depreciation), because depreciation of buildings is not a cash cost

## Findings

- REIT profile: earnings are judged by funds from operations (FFO = net income plus real-estate depreciation, minus gains on property sales), not net income; ffo 4.05e+09; ffo_per_share 4.46; dividends_to_ffo 0.72
- business quality: return on assets, latest: 1.5%
- capital allocation: five fiscal years to 2025: operating cash flow $14.4bn; capex 0%, acquisitions 3%, buybacks 0%, dividends 74% of it
- incentives: stock-based pay was 0.5% of revenue in fiscal 2025
- incentives: diluted shares changed +48.4% over three years

## Counterarguments

- growth funded by issuing shares adds rent but also adds shares: total growth is not per-share growth
- rising rates raise the cost of the debt and equity that fund acquisitions

**Conclusion.** judge Realty Income on funds from operations per share and on the spread between property yields and its cost of capital, not on net income or total growth

**Uncertainty.** the answer shows mechanisms at work, not their size across the market; missing: executive pay targets and award terms (proxy statement DEF 14A, not in XBRL); customer and supplier contract terms; the price paid per acquisition and its expected return (8-K and proxy text); pricing, market share and customer retention (not in XBRL)

## Next research task

- compute FFO per share over ten years from the archived 10-Ks
- compare acquisition yields (8-K, not in XBRL) with the cost of new debt

## Notes created

- this note; 

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
