---
categories:
  - "[[Research]]"
type: demonstration
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "D04"
kind: "second-order thinking and industry relationships"
tags:
  - type/case-study
  - domain/methods
---

# D04 - The cloud spenders' capex is the chip makers' revenue, and a silent data defect

> [!info] second-order thinking and industry relationships. Started from the Brain's own queue; selected by the loop, from its own approved queue (highest tier, then score).

**Trigger.** Is there evidence for the mechanism 'The big cloud companies' capital spending is the chip makers' revenue in the same year', and could it become a testable strategy?

**Why selected.** self-generated (intake scan); tier 2 score 24 on ten criteria: {"analytical_value": 2, "evidence_quality": 2, "missing_evidence_importance": 1, "falsifiability": 3, "novelty": 3, "economic_plausibility": 3, "data_accessibility": 3, "financial_significance": 3, "research_cost": 2, "misleading_risk": 2}

## Steps

- [[INV71-0014 Is there evidence for the mechanism 'The big cloud companies' capital]]: supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test
- [[INV71-0022 Correct registered tests T4, T9 the panel lists Alphabet under GOOG,]]: corrected and re-run; every verdict is unchanged, so no status changes, but the figures quoted earlier are superseded: T4: SUPPORTED -> SUPPORTED; years 13 -> 13, same_year_corr 0.7805478120407277 -> 0.885, lag1_corr 0.2696966778398662 -> 0.134 | T9: SUPPORTED -> SUPPORTED; n 5 -> 4, slowdown_years 5 -> 4, supplier_fell_after 4 -> 3, base_rate_any_two_year_window 0.583 -> 0.583, share 0.8 -> 0.75
- [[INV71-0036 Challenge cycle does 'the cloud spenders' capex growth moves with]]: [[H71-0003 The big cloud companies' capital spending is the chip makers' revenue in the same year]]'s fundamental premise survived 2 of 2 challenges; evidence support now MODERATE. This is still a fundamentals-only result: whether prices reflect it is BOT 3's test. X6 Confounder: does the link survive the business cycle?: SURVIVES (stated beforehand: P(survive) = 0.55); {"n": 13, "corr_capex_semis": 0.8841, "corr_capex_economy": 0.2667, "corr_semis_economy": 0.5094, "partial_corr": 0.90

## Evidence

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| MSFT capital expenditure, fiscal year ended 2026-06-30 | 115.95bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2026-06-30 | 0001193125-26-323660 | 2026-07-29 |
| AMZN capital expenditure, fiscal year ended 2025-12-31 | 131.82bn | `PaymentsToAcquireProductiveAssets` | 2025-12-31 | 0001018724-26-000004 | 2026-02-06 |
| META capital expenditure, fiscal year ended 2025-12-31 | 69.69bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2025-12-31 | 0001628280-26-003942 | 2026-01-29 |
| ORCL capital expenditure, fiscal year ended 2026-05-31 | 55.66bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2026-05-31 | 0001193125-26-277521 | 2026-06-22 |
| NVDA revenue for the year ended 2026-01-25 | 215.94bn | `Revenues` | 2026-01-25 | 0001045810-26-000021 | 2026-02-25 |
| AMD revenue for the year ended 2025-12-27 | 34.64bn | `RevenueFromContractWithCustomerExcludingAssessedTax` | 2025-12-27 | 0000002488-26-000018 | 2026-02-04 |
| MSFT capital expenditure, fiscal year ended 2026-06-30 | 115.95bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2026-06-30 | 0001193125-26-323660 | 2026-07-29 |
| AMZN capital expenditure, fiscal year ended 2025-12-31 | 131.82bn | `PaymentsToAcquireProductiveAssets` | 2025-12-31 | 0001018724-26-000004 | 2026-02-06 |
| GOOGL capital expenditure, fiscal year ended 2025-12-31 | 91.45bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2025-12-31 | 0001652044-26-000018 | 2026-02-05 |
| MSFT capital expenditure, fiscal year ended 2026-06-30 | 115.95bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2026-06-30 | 0001193125-26-323660 | 2026-07-29 |

## Explanations considered

- Data-centre capex buys chips and equipment; supplier revenue follows the buyers' spending with a short delay.
- both follow the general economic cycle
- the panel lists Alphabet under GOOG, so the first T4 and T9 runs silently skipped GOOGL (one of the five registered spenders); including it also showed that spender capex growth must be computed over companies reporting in both years (Alphabet's own filings start in 2013)
- the cloud spenders' capex growth moves with semiconductor revenue growth in the same year (T4)

## Findings

- registered test T4: SUPPORTED
- years: 13
- same_year_corr: 0.7805478120407277
- lag1_corr: 0.2696966778398662
- T4: SUPPORTED -> SUPPORTED; years 13 -> 13, same_year_corr 0.7805478120407277 -> 0.885, lag1_corr 0.2696966778398662 -> 0.134
- T9: SUPPORTED -> SUPPORTED; n 5 -> 4, slowdown_years 5 -> 4, supplier_fell_after 4 -> 3, base_rate_any_two_year_window 0.583 -> 0.583, share 0.8 -> 0.75
- X6 Confounder: does the link survive the business cycle?: SURVIVES (stated beforehand: P(survive) = 0.55); {"n": 13, "corr_capex_semis": 0.8841, "corr_capex_economy": 0.2667, "corr_semis_economy": 0.5094, "partial_corr": 0.9022}
- X7 Leave one spender out: does any single spender carry the link?: SURVIVES (stated beforehand: P(survive) = 0.60); {"lowest": 0.7345}

## Counterarguments

- lag1 corr +0.27: weak
- small sample (13)
- alternative explanation: both follow the general economic cycle
- red team: What relevant information is missing? missing: dated capex guidance (8-K exhibits; not in an allowed structured source)
- red team: Could this be a data artifact? sample 13; zero tags, concept switches and restatements could create the pattern

**Conclusion.** [[H71-0003 The big cloud companies' capital spending is the chip makers' revenue in the same year]]'s fundamental premise survived 2 of 2 challenges; evidence support now MODERATE. This is still a fundamentals-only result: whether prices reflect it is BOT 3's test. X6 Confounder: does the link survive the business cycle?: SURVIVES (stated beforehand: P(survive) = 0.55); {"n": 13, "corr_capex_semis": 0.8841, "corr_capex_economy": 0.2667, "corr_semis_economy": 0.5094, "partial_corr": 0.9022} | X7 Leave one spender out: does any single spender carry the link?: SURVIVES (stated beforehand: P(survive) = 0.60); {"lowest": 0.7345}

**Uncertainty.** MODERATE confidence. Assumptions and gaps: dated capex guidance (8-K exhibits; not in an allowed structured source)

## Next research task

- Is the 2024-2025 data-centre capex boom like the 2021 surge that ended in the 2023 supplier downturn?
- Data request (BOT 1 or the owner): dated capex guidance (8-K exhibits; not in an allowed structured source)

## Hypotheses

- [[H71-0003 The big cloud companies' capital spending is the chip makers' revenue in the same year]]: CHALLENGED (DISCOVERED → RESEARCHING → CHALLENGED)
- [[H71-0006 When the cloud spenders' capex growth slows sharply, chip makers' revenue falls within a year]]: CHALLENGED (DISCOVERED → RESEARCHING → CHALLENGED)

## Notes created

- this note; [[INV71-0014 Is there evidence for the mechanism 'The big cloud companies' capital]], [[INV71-0022 Correct registered tests T4, T9 the panel lists Alphabet under GOOG,]], [[INV71-0036 Challenge cycle does 'the cloud spenders' capex growth moves with]], [[H71-0003 The big cloud companies' capital spending is the chip makers' revenue in the same year]], [[H71-0006 When the cloud spenders' capex growth slows sharply, chip makers' revenue falls within a year]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
