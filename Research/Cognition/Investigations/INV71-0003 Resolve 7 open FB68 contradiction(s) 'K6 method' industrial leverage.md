---
categories:
  - "[[Research]]"
type: investigation
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "INV71-0003"
kind: "contradiction"
confidence: "HIGH"
tags:
  - type/research
  - domain/methods
---

# INV71-0003 Resolve 7 open FB68 contradiction(s) 'K6 method' industrial leverage

> [!info] Chosen by the loop, from its own approved queue (highest tier, then score) (agenda item Q71-0002), 2026-12-07T18:20:22+00:00 to 2026-12-07T18:20:22+00:00 UTC. Stop: question answered within budget.

**Question.** Resolve 7 open FB68 contradiction(s) 'K6 method': industrial leverage threshold applied to a regulated utility; recorded as FB65 CH-4, deferred

**Conclusion.** Confirmed with today's data: an industrial-style leverage threshold flags most utilities by construction. Whether a utility-specific threshold would have changed any FB64 decision is a decision-rule change for BOT 3 (FB65 CH-4), not a research conclusion.

## Reasoning chain (14 steps)

| Step | Note |
|---|---|
| observe | Resolve 7 open FB68 contradiction(s) 'K6 method': industrial leverage threshold applied to a regulated utility; recorded as FB65 CH-4, deferred |
| why it matters | tier 0 score 26: {"analytical_value": 3, "evidence_quality": 2, "missing_evidence_importance": 3, "falsifiability": 2, "novelty": 2, "economic_plausibility": 2, "data_accessibility": 3, "financial_significance": 3, "research_cost": 3, "misleading_risk": 3} |
| retrieve existing knowledge | FB68 retrieval: ['Utility leverage is judged against the rate base and cash flow, not against industrial companies', "Contradictions in the Brain's research", 'Lesson - sector methods - an industrial leverage threshold misjudges a regulated utility', 'Lessons from FB63 to FB65', 'Utilities sector research']; memory: 0 prior hypotheses, 0 prior investigations, 0 recorded failures |
| identify missing evidence | none beyond the stated biases |
| generate explanations | one leverage threshold for all sectors flags utilities by construction / utilities' regulated cash flows support more debt |
| investigate the strongest | latest fiscal year, debt / EBITDA: utilities median 5.5x (27 companies), industrials median 2.3x (68) / share above 4x: utilities 81%, industrials 9% |
| search for contradictory evidence | none found in the allowed sources |
| investment implications | none: research only |
| confidence and uncertainty | HIGH |
| testable hypotheses | none |
| next research task | Hand BOT 3 the utility leverage evidence for FB65 challenger CH-4 (a sector-relative threshold), to be tested only on untouched data |
| record | registry + state/fb71/investigations/[[INV71-0003 Resolve 7 open FB68 contradiction(s) 'K6 method' industrial leverage]].json |
| update memory | recall index updated |
| stop | question answered within budget |

## Verified facts

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| EVRG lt_debt_noncurrent for the year ended 2025-12-31 | 13.04bn | `LongTermDebtNoncurrent` | 2025-12-31 | 0001711269-26-000017 | 2026-02-19 |
| EVRG lt_debt_current for the year ended 2025-12-31 | 367.0m | `LongTermDebtCurrent` | 2025-12-31 | 0001711269-26-000017 | 2026-02-19 |
| EVRG short_borrowings for the year ended 2025-12-31 | 1.39bn | `CommercialPaper` | 2025-12-31 | 0001711269-26-000017 | 2026-02-19 |
| EVRG operating_income for the year ended 2025-12-31 | 1.53bn | `OperatingIncomeLoss` | 2025-12-31 | 0001711269-26-000017 | 2026-02-19 |
| EVRG da for the year ended 2025-12-31 | 1.16bn | `DepreciationAndAmortization` | 2025-12-31 | 0001711269-26-000017 | 2026-02-19 |
| DUK lt_debt_noncurrent for the year ended 2025-12-31 | 80.11bn | `LongTermDebtNoncurrent` | 2025-12-31 | 0001326160-26-000014 | 2026-02-26 |
| DUK lt_debt_current for the year ended 2025-12-31 | 7.10bn | `LongTermDebtCurrent` | 2025-12-31 | 0001326160-26-000014 | 2026-02-26 |
| DUK short_borrowings for the year ended 2025-12-31 | 2.62bn | `ShortTermBorrowings` | 2025-12-31 | 0001326160-26-000014 | 2026-02-26 |
| DUK operating_income for the year ended 2025-12-31 | 8.63bn | `OperatingIncomeLoss` | 2025-12-31 | 0001326160-26-000014 | 2026-02-26 |
| DUK da for the year ended 2025-12-31 | 7.70bn | `DepreciationDepletionAndAmortization` | 2025-12-31 | 0001326160-26-000014 | 2026-02-26 |

## Next questions

- Hand BOT 3 the utility leverage evidence for FB65 challenger CH-4 (a sector-relative threshold), to be tested only on untouched data

## Sources

- state/fb68/contradictions.json
- state/fb71/panel.json.gz

FB68 notes retrieved: [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]], [[Contradictions in the Brain's research]], [[Lesson - sector methods - an industrial leverage threshold misjudges a regulated utility]], [[Lessons from FB63 to FB65]], [[Utilities sector research]]

## Connections

- **regulated returns (allowed return on rate base) → utility leverage** (MEASURED): stable regulated cash flows carry more debt. latest fiscal year, debt / EBITDA: utilities median 5.5x (27 companies), industrials median 2.3x (68); share above 4x: utilities 81%, industrials 9%
- **utility leverage → credit spreads** (DOCUMENTED): high leverage is priced against regulated stability. FB68 contradiction K6: an industrial threshold flags most utilities by construction

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
