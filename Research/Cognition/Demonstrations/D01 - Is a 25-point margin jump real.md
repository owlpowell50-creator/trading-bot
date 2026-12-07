---
categories:
  - "[[Research]]"
type: demonstration
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "D01"
kind: "accounting skepticism"
tags:
  - type/case-study
  - domain/methods
---

# D01 - Is a 25-point margin jump real

> [!info] accounting skepticism. Started from the Brain's own queue; selected by the loop, from its own approved queue (highest tier, then score).

**Trigger.** CCI's gross margin rose 24.8 points in the fiscal year ended 2025-12-31 while its cost line changed XBRL concept: is the expansion real or a classification change?

**Why selected.** self-generated (intake scan); tier 0 score 28 on ten criteria: {"analytical_value": 3, "evidence_quality": 3, "missing_evidence_importance": 3, "falsifiability": 3, "novelty": 2, "economic_plausibility": 2, "data_accessibility": 3, "financial_significance": 3, "research_cost": 3, "misleading_risk": 3}

## Steps

- [[INV71-0001 CCI's gross margin rose 24.8 points in the fiscal year ended]]: Not comparable as filed: CCI later re-presented 2024-12-31 revenue -32% and changed its cost concept. The margin jump mixes two presentations, most likely a divestiture shown as discontinued operations. Treat the expansion as UNVERIFIED until the re-presented prior year's cost line is compared.

## Evidence

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| CCI revenue for the year ended 2024-12-31 | 6.57bn | `Revenues` | 2024-12-31 | 0001051470-25-000089 | 2025-03-14 |
| CCI revenue for the year ended 2025-12-31 | 4.26bn | `Revenues` | 2025-12-31 | 0001051470-26-000016 | 2026-02-23 |
| CCI cost_of_revenue for the year ended 2025-12-31 | 113.0m | `CostOfGoodsAndServicesSold` | 2025-12-31 | 0001051470-26-000016 | 2026-02-23 |
| CCI cost_of_revenue for the year ended 2024-12-31 | 1.81bn | `CostOfRevenue` | 2024-12-31 | 0001051470-25-000089 | 2025-03-14 |

## Explanations considered

- a real improvement in pricing or costs
- a change in which costs the company reports as cost of revenue (classification)
- the prior year was re-presented after a divestiture (discontinued operations), so first-filed and current figures describe different businesses

## Findings

- revenue 2024-12-31: first filed $6.57bn, latest presentation $4.46bn (Revenues)
- revenue 2025-12-31: $4.26bn (Revenues)
- cost of revenue: 2024-12-31 CostOfRevenue $1.81bn; 2025-12-31 CostOfGoodsAndServicesSold $0.11bn

## Counterarguments

- the prior year's re-presented revenue differs from the first filing: the obvious reading (better margins) is contradicted by the presentation change

**Conclusion.** Not comparable as filed: CCI later re-presented 2024-12-31 revenue -32% and changed its cost concept. The margin jump mixes two presentations, most likely a divestiture shown as discontinued operations. Treat the expansion as UNVERIFIED until the re-presented prior year's cost line is compared.

**Uncertainty.** MODERATE confidence. Assumptions and gaps: the prior year's cost line as re-presented in the latest 10-K (in the filing, not in the first-filed panel)

## Next research task

- Data request to BOT 1: CCI 10-K comparative columns for 2024-12-31 (cost of revenue, gross profit) as re-presented

## Notes created

- this note; [[INV71-0001 CCI's gross margin rose 24.8 points in the fiscal year ended]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
