---
categories:
  - "[[Research]]"
type: investigation
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "INV71-0001"
kind: "accounting_check"
confidence: "MODERATE"
tags:
  - type/research
  - domain/methods
---

# INV71-0001 CCI's gross margin rose 24.8 points in the fiscal year ended

> [!info] Chosen by the loop, from its own approved queue (highest tier, then score) (agenda item Q71-0004), 2026-12-07T18:20:21+00:00 to 2026-12-07T18:20:21+00:00 UTC. Stop: question answered within budget.

**Question.** CCI's gross margin rose 24.8 points in the fiscal year ended 2025-12-31 while its cost line changed XBRL concept: is the expansion real or a classification change?

**Conclusion.** Not comparable as filed: CCI later re-presented 2024-12-31 revenue -32% and changed its cost concept. The margin jump mixes two presentations, most likely a divestiture shown as discontinued operations. Treat the expansion as UNVERIFIED until the re-presented prior year's cost line is compared.

## Reasoning chain (14 steps)

| Step | Note |
|---|---|
| observe | CCI's gross margin rose 24.8 points in the fiscal year ended 2025-12-31 while its cost line changed XBRL concept: is the expansion real or a classification change? |
| why it matters | tier 0 score 28: {"analytical_value": 3, "evidence_quality": 3, "missing_evidence_importance": 3, "falsifiability": 3, "novelty": 2, "economic_plausibility": 2, "data_accessibility": 3, "financial_significance": 3, "research_cost": 3, "misleading_risk": 3} |
| retrieve existing knowledge | FB68 retrieval: ['Costco Wholesale Corp (COST)', 'Financial data defect registry', 'A revenue concept the shared map does not know makes the latest year look years old', 'Desk Note 2026-11-25', 'Demo 3 - Stale financials from a changed reporting concept (HCA, Equity Residential)']; memory: 0 prior hypotheses, 0 prior investigations, 1 recorded failures |
| identify missing evidence | the prior year's cost line as re-presented in the latest 10-K (in the filing, not in the first-filed panel) |
| generate explanations | a real improvement in pricing or costs / a change in which costs the company reports as cost of revenue (classification) / the prior year was re-presented after a divestiture (discontinued operations), so first-filed and current figures describe different businesses |
| investigate the strongest | revenue 2024-12-31: first filed $6.57bn, latest presentation $4.46bn (Revenues) / revenue 2025-12-31: $4.26bn (Revenues) / cost of revenue: 2024-12-31 CostOfRevenue $1.81bn; 2025-12-31 CostOfGoodsAndServicesSold $0.11bn |
| search for contradictory evidence | the prior year's re-presented revenue differs from the first filing: the obvious reading (better margins) is contradicted by the presentation change |
| investment implications | none: research only |
| confidence and uncertainty | MODERATE |
| testable hypotheses | none |
| next research task | Data request to BOT 1: CCI 10-K comparative columns for 2024-12-31 (cost of revenue, gross profit) as re-presented |
| record | registry + state/fb71/investigations/[[INV71-0001 CCI's gross margin rose 24.8 points in the fiscal year ended]].json |
| update memory | recall index updated |
| stop | question answered within budget |

## Verified facts

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| CCI revenue for the year ended 2024-12-31 | 6.57bn | `Revenues` | 2024-12-31 | 0001051470-25-000089 | 2025-03-14 |
| CCI revenue for the year ended 2025-12-31 | 4.26bn | `Revenues` | 2025-12-31 | 0001051470-26-000016 | 2026-02-23 |
| CCI cost_of_revenue for the year ended 2025-12-31 | 113.0m | `CostOfGoodsAndServicesSold` | 2025-12-31 | 0001051470-26-000016 | 2026-02-23 |
| CCI cost_of_revenue for the year ended 2024-12-31 | 1.81bn | `CostOfRevenue` | 2024-12-31 | 0001051470-25-000089 | 2025-03-14 |

## Counterarguments

- the prior year's re-presented revenue differs from the first filing: the obvious reading (better margins) is contradicted by the presentation change

## Mistakes and lessons

- Lesson: a margin change across a change of XBRL concept or a re-presentation is not evidence of a better business until both years are on one basis

## Next questions

- Data request to BOT 1: CCI 10-K comparative columns for 2024-12-31 (cost of revenue, gross profit) as re-presented

## Sources

- state/fb71/panel.json.gz

FB68 notes retrieved: [[Costco Wholesale Corp (COST)]], [[Financial data defect registry]], [[A revenue concept the shared map does not know makes the latest year look years old]], [[Desk Note 2026-11-25]], [[Demo 3 - Stale financials from a changed reporting concept (HCA, Equity Residential)]]

## Connections

- no edge in the reasoning graph yet

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
