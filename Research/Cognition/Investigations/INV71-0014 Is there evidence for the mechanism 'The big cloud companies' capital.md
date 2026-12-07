---
categories:
  - "[[Research]]"
type: investigation
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "INV71-0014"
kind: "mechanism"
confidence: "MODERATE"
tags:
  - type/research
  - domain/methods
---

# INV71-0014 Is there evidence for the mechanism 'The big cloud companies' capital

> [!info] Chosen by the loop, from its own approved queue (highest tier, then score) (agenda item Q71-0014), 2026-12-07T18:20:25+00:00 to 2026-12-07T18:20:25+00:00 UTC. Stop: question answered within budget.

**Question.** Is there evidence for the mechanism 'The big cloud companies' capital spending is the chip makers' revenue in the same year', and could it become a testable strategy?

**Conclusion.** supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test

## Reasoning chain (14 steps)

| Step | Note |
|---|---|
| observe | Is there evidence for the mechanism 'The big cloud companies' capital spending is the chip makers' revenue in the same year', and could it become a testable strategy? |
| why it matters | tier 2 score 24: {"analytical_value": 2, "evidence_quality": 2, "missing_evidence_importance": 1, "falsifiability": 3, "novelty": 3, "economic_plausibility": 3, "data_accessibility": 3, "financial_significance": 3, "research_cost": 2, "misleading_risk": 2} |
| retrieve existing knowledge | FB68 retrieval: ['Semiconductor results swing with the inventory cycle, so margins are read over a cycle', 'Utility leverage is judged against the rate base and cash flow, not against industrial companies', 'Post-Trade Reviews', 'Information Technology sector research', 'EV-20261205-CSX-merger-or-acquisition-c364f6']; memory: 0 prior hypotheses, 1 prior investigations, 0 recorded failures |
| identify missing evidence | dated capex guidance (8-K exhibits; not in an allowed structured source) |
| generate explanations | Data-centre capex buys chips and equipment; supplier revenue follows the buyers' spending with a short delay. / both follow the general economic cycle |
| investigate the strongest | registered test T4: SUPPORTED / years: 13 / same_year_corr: 0.7805478120407277 / lag1_corr: 0.2696966778398662 |
| search for contradictory evidence | lag1 corr +0.27: weak / small sample (13) / alternative explanation: both follow the general economic cycle |
| investment implications | no strategy implication until the open objections or missing data are dealt with |
| confidence and uncertainty | MODERATE |
| testable hypotheses | [[H71-0003 The big cloud companies' capital spending is the chip makers' revenue in the same year]] |
| next research task | Is the 2024-2025 data-centre capex boom like the 2021 surge that ended in the 2023 supplier downturn? / Data request (BOT 1 or the owner): dated capex guidance (8-K exhibits; not in an allowed structured source) |
| record | registry + state/fb71/investigations/[[INV71-0014 Is there evidence for the mechanism 'The big cloud companies' capital]].json |
| update memory | recall index updated |
| stop | question answered within budget |

## Verified facts

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| MSFT capital expenditure, fiscal year ended 2026-06-30 | 115.95bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2026-06-30 | 0001193125-26-323660 | 2026-07-29 |
| AMZN capital expenditure, fiscal year ended 2025-12-31 | 131.82bn | `PaymentsToAcquireProductiveAssets` | 2025-12-31 | 0001018724-26-000004 | 2026-02-06 |
| META capital expenditure, fiscal year ended 2025-12-31 | 69.69bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2025-12-31 | 0001628280-26-003942 | 2026-01-29 |
| ORCL capital expenditure, fiscal year ended 2026-05-31 | 55.66bn | `PaymentsToAcquirePropertyPlantAndEquipment` | 2026-05-31 | 0001193125-26-277521 | 2026-06-22 |
| NVDA revenue for the year ended 2026-01-25 | 215.94bn | `Revenues` | 2026-01-25 | 0001045810-26-000021 | 2026-02-25 |
| AMD revenue for the year ended 2025-12-27 | 34.64bn | `RevenueFromContractWithCustomerExcludingAssessedTax` | 2025-12-27 | 0000002488-26-000018 | 2026-02-04 |

## Counterarguments

- lag1 corr +0.27: weak
- small sample (13)
- alternative explanation: both follow the general economic cycle

## Next questions

- Is the 2024-2025 data-centre capex boom like the 2021 surge that ended in the 2023 supplier downturn?
- Data request (BOT 1 or the owner): dated capex guidance (8-K exhibits; not in an allowed structured source)

## Sources

- state/fb71/panel.json.gz
- tools/fb71/ideas.py MECHS + registered test T4

FB68 notes retrieved: [[Semiconductor results swing with the inventory cycle, so margins are read over a cycle]], [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]], [[Post-Trade Reviews]], [[Information Technology sector research]], [[EV-20261205-CSX-merger-or-acquisition-c364f6]]

## Connections

- **cloud spenders' capital spending → semiconductors** (MEASURED): one industry's capex is another's revenue (T4). registered test T4 (SUPPORTED): same-year correlation 0.88, one-year lag 0.13, 13 years

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
- [[H71-0003 The big cloud companies' capital spending is the chip makers' revenue in the same year]]
