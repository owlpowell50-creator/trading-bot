---
categories:
  - "[[Research]]"
type: demonstration
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "D03"
kind: "strategy hypothesis generation"
tags:
  - type/case-study
  - domain/methods
---

# D03 - From cash conversion to a test specification for BOT 3

> [!info] strategy hypothesis generation. Started from the Brain's own queue; selected by the loop, from its own approved queue (highest tier, then score).

**Trigger.** Is there evidence for the mechanism 'Earnings far above operating cash flow tend to fade the next year', and could it become a testable strategy?

**Why selected.** self-generated (intake scan); tier 2 score 22 on ten criteria: {"analytical_value": 2, "evidence_quality": 2, "missing_evidence_importance": 1, "falsifiability": 3, "novelty": 1, "economic_plausibility": 3, "data_accessibility": 3, "financial_significance": 3, "research_cost": 2, "misleading_risk": 2}

## Steps

- [[INV71-0016 Is there evidence for the mechanism 'Earnings far above operating]]: supported on fundamentals, but high-severity objections remain open; investigate them before any strategy test
- [[INV71-0017 Red-team follow-up does the accrual effect survive inside]]: the effect survives the red team's simpler explanation (T8 SUPPORTED); [[H71-0005 Earnings far above operating cash flow tend to fade the next year]] is ready for a formal strategy test by BOT 3

## Evidence

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| GEN net_income for the year ended 2020-04-03 | 3.89bn | `NetIncomeLoss` | 2020-04-03 | 0000849399-20-000004 | 2020-05-28 |
| GEN ocf for the year ended 2020-04-03 | -861.0m | `NetCashProvidedByUsedInOperatingActivities` | 2020-04-03 | 0000849399-20-000004 | 2020-05-28 |
| GEN net_income for the year ended 2021-04-02 | 554.0m | `NetIncomeLoss` | 2021-04-02 | 0000849399-21-000010 | 2021-05-21 |
| EBAY net_income for the year ended 2021-12-31 | 13.61bn | `NetIncomeLoss` | 2021-12-31 | 0001065088-22-000006 | 2022-02-24 |
| EBAY ocf for the year ended 2021-12-31 | 2.66bn | `NetCashProvidedByUsedInOperatingActivities` | 2021-12-31 | 0001065088-22-000006 | 2022-02-24 |
| EBAY net_income for the year ended 2022-12-31 | -1.27bn | `NetIncomeLoss` | 2022-12-31 | 0001065088-23-000006 | 2023-02-23 |

## Explanations considered

- Accruals (receivables, inventory, deferred costs) reverse: profit recorded before cash arrives is partly given back when estimates are trued up.
- mean reversion of unusually high or low profits
- the original effect is real beyond the simpler explanation
- the simpler explanation (mean reversion) accounts for it

## Findings

- registered test T3: SUPPORTED
- n: 4919
- companies: 390
- low_accrual_median_next_change: 0.027493475289474816
- registered test T8: SUPPORTED
- n: 4919
- bands_negative: 3

## Counterarguments

- alternative explanation: mean reversion of unusually high or low profits
- red team: Is there a simpler explanation? simpler explanation: mean reversion of unusually high or low profits

**Conclusion.** the effect survives the red team's simpler explanation (T8 SUPPORTED); [[H71-0005 Earnings far above operating cash flow tend to fade the next year]] is ready for a formal strategy test by BOT 3

**Uncertainty.** MODERATE confidence. Assumptions and gaps: the stated biases

## Next research task

- Red-team follow-up: does the accrual effect survive inside profitability bands? (registered test T8)

## Hypotheses

- [[H71-0005 Earnings far above operating cash flow tend to fade the next year]]: READY FOR FORMAL TESTING (DISCOVERED → RESEARCHING → CHALLENGED → PLAUSIBLE BUT UNTESTED → READY FOR FORMAL TESTING)

## Notes created

- this note; [[INV71-0016 Is there evidence for the mechanism 'Earnings far above operating]], [[INV71-0017 Red-team follow-up does the accrual effect survive inside]], [[H71-0005 Earnings far above operating cash flow tend to fade the next year]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
