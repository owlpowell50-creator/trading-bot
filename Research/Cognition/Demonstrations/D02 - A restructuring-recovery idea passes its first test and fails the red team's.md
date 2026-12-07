---
categories:
  - "[[Research]]"
type: demonstration
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "D02"
kind: "falsification of a promising idea"
tags:
  - type/case-study
  - domain/methods
---

# D02 - A restructuring-recovery idea passes its first test and fails the red team's

> [!info] falsification of a promising idea. Started from the Brain's own queue; selected by the loop, from its own approved queue (highest tier, then score).

**Trigger.** Is there evidence for the mechanism 'Margins recover after a restructuring year by more than the charge itself', and could it become a testable strategy?

**Why selected.** self-generated (intake scan); tier 2 score 24 on ten criteria: {"analytical_value": 2, "evidence_quality": 2, "missing_evidence_importance": 1, "falsifiability": 3, "novelty": 3, "economic_plausibility": 3, "data_accessibility": 3, "financial_significance": 3, "research_cost": 2, "misleading_risk": 2}

## Steps

- [[INV71-0011 Is there evidence for the mechanism 'Margins recover after a]]: supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test
- [[INV71-0012 Red-team follow-up is the post-restructuring recovery more than mean]]: the red team was right: Follow-up to T1 (red team: mean reversion): do restructuring companies recover more than companies with an equally depressed margin and no charge? -> FALSIFIED; [[H71-0001 Margins recover after a restructuring year by more than the charge itself]] is falsified and stays in memory so it is not re-proposed
- [[INV71-0035 Challenge cycle does 'restructuring recoveries are no larger than]]: The falsification of [[H71-0001 Margins recover after a restructuring year by more than the charge itself]] still holds under the re-match. X8 Re-match: does the falsification hold when controls also match size?: SURVIVES (stated beforehand: P(survive) = 0.70); {"treated": 81, "pairs": 38, "median_difference": -0.0136, "share_treated_better": 0.3684}

## Evidence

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
| HAL operating_income for the year ended 2019-12-31 | -448.0m | `OperatingIncomeLoss` | 2019-12-31 | 0000045012-20-000031 | 2020-02-11 |

## Explanations considered

- Restructuring costs are recognised up front while the savings arrive later; once the charge stops and savings land, operating margin rises above what a trailing multiple assumes.
- low margins simply revert to the mean
- companies that restructure were already cheap, so returns reflect value, not the charge
- the original effect is real beyond the simpler explanation
- the simpler explanation (mean reversion) accounts for it
- restructuring recoveries are no larger than mean reversion (T7 falsified H71-0001)

## Findings

- registered test T1: SUPPORTED
- n: 223
- median_excess_margin_change: 0.022291026571137254
- median_excess_underlying_change: 0.011567908552961845
- registered test T7: FALSIFIED
- pairs: 78
- treated: 81
- median_difference: -0.01050504578651723

## Counterarguments

- share underlying up only 59%: close to a coin flip
- alternative explanation: low margins simply revert to the mean
- alternative explanation: companies that restructure were already cheap, so returns reflect value, not the charge
- red team: Is there a simpler explanation? simpler explanation: low margins simply revert to the mean

**Conclusion.** The falsification of [[H71-0001 Margins recover after a restructuring year by more than the charge itself]] still holds under the re-match. X8 Re-match: does the falsification hold when controls also match size?: SURVIVES (stated beforehand: P(survive) = 0.70); {"treated": 81, "pairs": 38, "median_difference": -0.0136, "share_treated_better": 0.3684}

**Uncertainty.** MODERATE confidence. Assumptions and gaps: the stated biases

## Next research task

- Red-team follow-up: is the post-restructuring recovery more than mean reversion? (registered test T7)

## Hypotheses

- [[H71-0001 Margins recover after a restructuring year by more than the charge itself]]: FALSIFIED (DISCOVERED → RESEARCHING → CHALLENGED → FALSIFIED)

## Notes created

- this note; [[INV71-0011 Is there evidence for the mechanism 'Margins recover after a]], [[INV71-0012 Red-team follow-up is the post-restructuring recovery more than mean]], [[INV71-0035 Challenge cycle does 'restructuring recoveries are no larger than]], [[H71-0001 Margins recover after a restructuring year by more than the charge itself]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
