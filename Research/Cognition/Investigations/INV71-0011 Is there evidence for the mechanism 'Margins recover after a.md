---
categories:
  - "[[Research]]"
type: investigation
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "INV71-0011"
kind: "mechanism"
confidence: "MODERATE"
tags:
  - type/research
  - domain/methods
---

# INV71-0011 Is there evidence for the mechanism 'Margins recover after a

> [!info] Chosen by the loop, from its own approved queue (highest tier, then score) (agenda item Q71-0011), 2026-12-07T18:20:24+00:00 to 2026-12-07T18:20:24+00:00 UTC. Stop: question answered within budget.

**Question.** Is there evidence for the mechanism 'Margins recover after a restructuring year by more than the charge itself', and could it become a testable strategy?

**Conclusion.** supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test

## Reasoning chain (14 steps)

| Step | Note |
|---|---|
| observe | Is there evidence for the mechanism 'Margins recover after a restructuring year by more than the charge itself', and could it become a testable strategy? |
| why it matters | tier 2 score 24: {"analytical_value": 2, "evidence_quality": 2, "missing_evidence_importance": 1, "falsifiability": 3, "novelty": 3, "economic_plausibility": 3, "data_accessibility": 3, "financial_significance": 3, "research_cost": 2, "misleading_risk": 2} |
| retrieve existing knowledge | FB68 retrieval: ['EV-20261205-market-restructuring-b06407', 'EV-20261204-ACHR-merger-or-acquisition-177080', 'EV-20261204-market-restructuring-d5bc6d', 'EV-20261205-FCN-restructuring-ef63ca', 'EV-20261207-BP-restructuring-bf8e2a']; memory: 0 prior hypotheses, 0 prior investigations, 0 recorded failures |
| identify missing evidence | none beyond the stated biases |
| generate explanations | Restructuring costs are recognised up front while the savings arrive later; once the charge stops and savings land, operating margin rises above what a trailing multiple assumes. / low margins simply revert to the mean / companies that restructure were already cheap, so returns reflect value, not the charge |
| investigate the strongest | registered test T1: SUPPORTED / n: 223 / median_excess_margin_change: 0.022291026571137254 / median_excess_underlying_change: 0.011567908552961845 |
| search for contradictory evidence | share underlying up only 59%: close to a coin flip / alternative explanation: low margins simply revert to the mean / alternative explanation: companies that restructure were already cheap, so returns reflect value, not the charge |
| investment implications | no strategy implication until the open objections or missing data are dealt with |
| confidence and uncertainty | MODERATE |
| testable hypotheses | [[H71-0001 Margins recover after a restructuring year by more than the charge itself]] |
| next research task | Red-team follow-up: is the post-restructuring recovery more than mean reversion? (registered test T7) |
| record | registry + state/fb71/investigations/[[INV71-0011 Is there evidence for the mechanism 'Margins recover after a]].json |
| update memory | recall index updated |
| stop | question answered within budget |

## Verified facts

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| DAL restructuring charges, fiscal 2020 (48.1% of revenue) | 8.22bn | `RestructuringCharges` | 2020-12-31 | 0000027904-21-000003 | 2021-02-12 |
| DAL operating_income for the year ended 2020-12-31 | -12.47bn | `OperatingIncomeLoss` | 2020-12-31 | 0000027904-21-000003 | 2021-02-12 |
| DAL operating_income for the year ended 2021-12-31 | 1.89bn | `OperatingIncomeLoss` | 2021-12-31 | 0000027904-22-000003 | 2022-02-11 |
| FSLR restructuring charges, fiscal 2016 (28.2% of revenue) | 818.8m | `RestructuringCharges` | 2016-12-31 | 0001274494-17-000006 | 2017-02-22 |
| FSLR operating_income for the year ended 2016-12-31 | -502.6m | `OperatingIncomeLoss` | 2016-12-31 | 0001274494-17-000006 | 2017-02-22 |
| FSLR operating_income for the year ended 2017-12-31 | 177.9m | `OperatingIncomeLoss` | 2017-12-31 | 0001274494-18-000011 | 2018-02-23 |
| HAL restructuring charges, fiscal 2020 (26.3% of revenue) | 3.80bn | `RestructuringCharges` | 2020-12-31 | 0000045012-21-000009 | 2021-02-05 |
| HAL operating_income for the year ended 2020-12-31 | -2.44bn | `OperatingIncomeLoss` | 2020-12-31 | 0000045012-21-000009 | 2021-02-05 |
| HAL operating_income for the year ended 2021-12-31 | 1.80bn | `OperatingIncomeLoss` | 2021-12-31 | 0000045012-22-000013 | 2022-02-04 |

## Counterarguments

- share underlying up only 59%: close to a coin flip
- alternative explanation: low margins simply revert to the mean
- alternative explanation: companies that restructure were already cheap, so returns reflect value, not the charge

## Next questions

- Red-team follow-up: is the post-restructuring recovery more than mean reversion? (registered test T7)

## Sources

- state/fb71/panel.json.gz
- tools/fb71/ideas.py MECHS + registered test T1

FB68 notes retrieved: [[EV-20261205-market-restructuring-b06407]], [[EV-20261204-ACHR-merger-or-acquisition-177080]], [[EV-20261204-market-restructuring-d5bc6d]], [[EV-20261205-FCN-restructuring-ef63ca]], [[EV-20261207-BP-restructuring-bf8e2a]]

## Connections

- **mean reversion → margin recovery** (MEASURED): a matched control with an equally low margin recovers as much (T7). T7: treated minus matched control -1.05% over 78 pairs; treated better in 47%

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
- [[H71-0001 Margins recover after a restructuring year by more than the charge itself]]
