---
categories:
  - "[[Research]]"
type: investigation
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "INV71-0022"
kind: "correction"
confidence: "MODERATE"
tags:
  - type/research
  - domain/methods
---

# INV71-0022 Correct registered tests T4, T9 the panel lists Alphabet under GOOG,

> [!info] Chosen by the loop, from its own approved queue (highest tier, then score) (agenda item Q71-0028), 2026-12-07T18:26:11+00:00 to 2026-12-07T18:26:11+00:00 UTC. Stop: question answered within budget.

**Question.** Correct registered tests T4, T9: the panel lists Alphabet under GOOG, so the first T4 and T9 runs silently skipped GOOGL (one of the five registered spenders); including it also showed that spender capex growth must be computed over companies reporting in both years (Alphabet's own filings start in 2013)

**Conclusion.** corrected and re-run; every verdict is unchanged, so no status changes, but the figures quoted earlier are superseded: T4: SUPPORTED -> SUPPORTED; years 13 -> 13, same_year_corr 0.7805478120407277 -> 0.885, lag1_corr 0.2696966778398662 -> 0.134 | T9: SUPPORTED -> SUPPORTED; n 5 -> 4, slowdown_years 5 -> 4, supplier_fell_after 4 -> 3, base_rate_any_two_year_window 0.583 -> 0.583, share 0.8 -> 0.75

> [!warning] Supersedes [[INV71-0014 Is there evidence for the mechanism 'The big cloud companies' capital]], [[INV71-0018 Is the 2024-2025 data-centre capex boom like the 2021 surge that]]: the earlier record stays as it was written.

## Reasoning chain (14 steps)

| Step | Note |
|---|---|
| observe | Correct registered tests T4, T9: the panel lists Alphabet under GOOG, so the first T4 and T9 runs silently skipped GOOGL (one of the five registered spenders); including it also showed that spender capex growth must be computed over companies reporting in both years (Alphabet's own filings start in 2013) |
| why it matters | tier 0 score 22: {"analytical_value": 3, "evidence_quality": 2, "missing_evidence_importance": 1, "falsifiability": 2, "novelty": 2, "economic_plausibility": 2, "data_accessibility": 3, "financial_significance": 3, "research_cost": 2, "misleading_risk": 2} |
| retrieve existing knowledge | FB68 retrieval: ['Southern Co (SO)', 'Five Below, Inc (FIVE)', 'Alphabet Inc. (GOOGL)', 'A backtest must use the numbers as first filed', 'PLAYBOOK']; memory: 0 prior hypotheses, 0 prior investigations, 2 recorded failures |
| identify missing evidence | none beyond the stated biases |
| generate explanations | the panel lists Alphabet under GOOG, so the first T4 and T9 runs silently skipped GOOGL (one of the five registered spenders); including it also showed that spender capex growth must be computed over companies reporting in both years (Alphabet's own filings start in 2013) |
| investigate the strongest | T4: SUPPORTED -> SUPPORTED; years 13 -> 13, same_year_corr 0.7805478120407277 -> 0.885, lag1_corr 0.2696966778398662 -> 0.134 / T9: SUPPORTED -> SUPPORTED; n 5 -> 4, slowdown_years 5 -> 4, supplier_fell_after 4 -> 3, base_rate_any_two_year_window 0.583 -> 0.583, share 0.8 -> 0.75 |
| search for contradictory evidence | none found in the allowed sources |
| investment implications | none: research only |
| confidence and uncertainty | MODERATE |
| testable hypotheses | [[H71-0003 The big cloud companies' capital spending is the chip makers' revenue in the same year]], [[H71-0006 When the cloud spenders' capex growth slows sharply, chip makers' revenue falls within a year]] |
| next research task | none |
| record | registry + state/fb71/investigations/[[INV71-0022 Correct registered tests T4, T9 the panel lists Alphabet under GOOG,]].json |
| update memory | recall index updated |
| stop | question answered within budget |

## Verified facts

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| MSFT capital expenditure, fiscal year ended 2026-06-30 | 115.95bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2026-06-30 | 0001193125-26-323660 | 2026-07-29 |
| AMZN capital expenditure, fiscal year ended 2025-12-31 | 131.82bn | `PaymentsToAcquireProductiveAssets` | 2025-12-31 | 0001018724-26-000004 | 2026-02-06 |
| GOOGL capital expenditure, fiscal year ended 2025-12-31 | 91.45bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2025-12-31 | 0001652044-26-000018 | 2026-02-05 |
| MSFT capital expenditure, fiscal year ended 2026-06-30 | 115.95bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2026-06-30 | 0001193125-26-323660 | 2026-07-29 |
| AMZN capital expenditure, fiscal year ended 2025-12-31 | 131.82bn | `PaymentsToAcquireProductiveAssets` | 2025-12-31 | 0001018724-26-000004 | 2026-02-06 |
| GOOGL capital expenditure, fiscal year ended 2025-12-31 | 91.45bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2025-12-31 | 0001652044-26-000018 | 2026-02-05 |

## Mistakes and lessons

- Mistake: the panel lists Alphabet under GOOG, so the first T4 and T9 runs silently skipped GOOGL (one of the five registered spenders); including it also showed that spender capex growth must be computed over companies reporting in both years (Alphabet's own filings start in 2013)
- Lesson: a registered sample that silently loses a member is a broken test: a missing company now stops the test instead of being skipped

## Sources

- held-out benchmark failure diagnosis: item C3 crashed on GOOGL (state/fb71/bench_runs.jsonl)
- state/fb71/panel.json.gz

FB68 notes retrieved: [[Southern Co (SO)]], [[Five Below, Inc (FIVE)]], [[Alphabet Inc. (GOOGL)]], [[A backtest must use the numbers as first filed]], [[PLAYBOOK]]

## Connections

- **cloud spenders' capital spending → semiconductors** (MEASURED): one industry's capex is another's revenue (T4). registered test T4 (SUPPORTED): same-year correlation 0.88, one-year lag 0.13, 13 years
- **capex slowdown → semiconductors** (ANECDOTE): supplier revenue falls in that year or the next (T9). registered test T9 (SUPPORTED): fell after 3 of 4 slowdowns; base rate 58%

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
- [[H71-0003 The big cloud companies' capital spending is the chip makers' revenue in the same year]]
- [[H71-0006 When the cloud spenders' capex growth slows sharply, chip makers' revenue falls within a year]]
