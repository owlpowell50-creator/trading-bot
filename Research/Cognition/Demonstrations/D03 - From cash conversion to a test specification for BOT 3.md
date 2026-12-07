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
- [[INV71-0026 BOT 1 sent 10 FD-70 ideas from detector A02 (free cash flow improving]]: BOT 1 detector A02 (free cash flow improving faster than earnings): 10 ideas: NEEDS DATA 7, REJECT 2, KEEP 1. Independent re-check: 37 figures agree, 0 disagree. No idea is a recommendation; verdicts go back to BOT 1.
- [[INV71-0027 BOT 1 sent 3 FD-70 ideas from detector A03 (deteriorating earnings]]: BOT 1 detector A03 (deteriorating earnings quality): 3 ideas: NEEDS DATA 2, KEEP 1. Independent re-check: 10 figures agree, 0 disagree. No idea is a recommendation; verdicts go back to BOT 1.
- [[INV71-0034 Re-review BOT 1's FD-70 detector A02 (free cash flow improving faster]]: BOT 1 detector A02 (free cash flow improving faster than earnings): 9 ideas: NEEDS DATA 8, KEEP 1. Independent re-check: 25 figures agree, 0 disagree. No idea is a recommendation; verdicts go back to BOT 1. Re-review after BOT 1's rebuttal of D70-0052 (FB70 registry, 18:56 UTC): D70-0052 PINS: REJECT -> NEEDS DATA.
- [[INV71-0037 Challenge cycle does 'high accruals precede weaker next-year earnings]]: [[H71-0005 Earnings far above operating cash flow tend to fade the next year]]'s fundamental premise survived 5 of 5 challenges; evidence support now HIGH. This is still a fundamentals-only result: whether prices reflect it is BOT 3's test. X1 Time stability: does the accrual spread hold in both halves of the sample?: SURVIVES (stated beforehand: P(survive) = 0.75); {} | X2 Placebo: is the spread larger than shuffled accruals produce?: SURVIVES (stated beforehand: P
- [[INV71-0040 Challenge cycle does 'high accruals precede weaker next-year earnings]]: [[H71-0005 Earnings far above operating cash flow tend to fade the next year]]'s fundamental premise survived 1 of 1 challenges; evidence support now HIGH. This is still a fundamentals-only result: whether prices reflect it is BOT 3's test. X9 One-off items: does the accrual effect survive without company-years carrying a large one-off item?: SURVIVES (stated beforehand: P(survive) = 0.75); {"full_difference": -0.0293, "n_full": 4919, "difference_without_one_offs": 

## Evidence

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| GEN net_income for the year ended 2020-04-03 | 3.89bn | `NetIncomeLoss` | 2020-04-03 | 0000849399-20-000004 | 2020-05-28 |
| GEN ocf for the year ended 2020-04-03 | -861.0m | `NetCashProvidedByUsedInOperatingActivities` | 2020-04-03 | 0000849399-20-000004 | 2020-05-28 |
| GEN net_income for the year ended 2021-04-02 | 554.0m | `NetIncomeLoss` | 2021-04-02 | 0000849399-21-000010 | 2021-05-21 |
| EBAY net_income for the year ended 2021-12-31 | 13.61bn | `NetIncomeLoss` | 2021-12-31 | 0001065088-22-000006 | 2022-02-24 |
| EBAY ocf for the year ended 2021-12-31 | 2.66bn | `NetCashProvidedByUsedInOperatingActivities` | 2021-12-31 | 0001065088-22-000006 | 2022-02-24 |
| EBAY net_income for the year ended 2022-12-31 | -1.27bn | `NetIncomeLoss` | 2022-12-31 | 0001065088-23-000006 | 2023-02-23 |
| URI ocf for the fiscal year ended 2025-12-31 (BOT 1, FD-70 D70-0022) | 5.19bn | `NetCashProvidedByUsedInOperatingActivities` | 2025-12-31 | 0001067701-26-000007 | 2026-01-28 |
| URI ocf for the fiscal year ended 2024-12-31 (BOT 1, FD-70 D70-0022) | 4.55bn | `NetCashProvidedByUsedInOperatingActivities` | 2024-12-31 | 0001067701-25-000008 | 2025-01-29 |
| URI ocf for the fiscal year ended 2023-12-31 (BOT 1, FD-70 D70-0022) | 4.70bn | `NetCashProvidedByUsedInOperatingActivities` | 2023-12-31 | 0001067701-24-000007 | 2024-01-24 |
| EW ocf for the fiscal year ended 2025-12-31 (BOT 1, FD-70 D70-0025) | 1.60bn | `NetCashProvidedByUsedInOperatingActivities` | 2025-12-31 | 0001099800-26-000009 | 2026-02-25 |

## Explanations considered

- Accruals (receivables, inventory, deferred costs) reverse: profit recorded before cash arrives is partly given back when estimates are trued up.
- mean reversion of unusually high or low profits
- the original effect is real beyond the simpler explanation
- the simpler explanation (mean reversion) accounts for it
- MEASURED by FB71: registered tests T3 and T8 (low accruals, i.e. cash ahead of earnings, preceded better next-year earnings changes)
- MEASURED by FB71: registered tests T3 and T8 (high accruals preceded weaker next-year earnings changes)

## Findings

- registered test T3: SUPPORTED
- n: 4919
- companies: 390
- low_accrual_median_next_change: 0.027493475289474816
- registered test T8: SUPPORTED
- n: 4919
- bands_negative: 3
- D70-0021 AGX: NEEDS DATA: capex fell -41%: free cash flow rose from a capex cut, which is not the accrual mechanism

## Counterarguments

- alternative explanation: mean reversion of unusually high or low profits
- a one-off working-capital release that reverses
- capex cut that harms future growth
- timing of tax or customer payments
- a timing difference around the fiscal year end
- acquisitions changing the balance sheet
- red team: Is there a simpler explanation? simpler explanation: mean reversion of unusually high or low profits

**Conclusion.** [[H71-0005 Earnings far above operating cash flow tend to fade the next year]]'s fundamental premise survived 1 of 1 challenges; evidence support now HIGH. This is still a fundamentals-only result: whether prices reflect it is BOT 3's test. X9 One-off items: does the accrual effect survive without company-years carrying a large one-off item?: SURVIVES (stated beforehand: P(survive) = 0.75); {"full_difference": -0.0293, "n_full": 4919, "difference_without_one_offs": -0.0247, "n_clean": 4149, "flagged_company_years": 620, "unmeasurable_company_years": 150, "share_of_top_quintile_flagged": 0.1577, "share_of_bottom_quintile_flagged": 0.1485}

**Uncertainty.** MODERATE confidence. Assumptions and gaps: operating cash flow above a loss usually reflects stock-based pay added back and working capital, not cash conversion; outside the universe T3 and T8 measured (S&P 500 non-financial companies): the measured effect does not transfer automatically; capex fell -41%: free cash flow rose from a capex cut, which is not the accrual mechanism; capex fell -51%: free cash flow rose from a capex cut, which is not the accrual mechanism

## Next research task

- Red-team follow-up: does the accrual effect survive inside profitability bands? (registered test T8)

## Hypotheses

- [[H71-0005 Earnings far above operating cash flow tend to fade the next year]]: READY FOR FORMAL TESTING (DISCOVERED → RESEARCHING → CHALLENGED → PLAUSIBLE BUT UNTESTED → READY FOR FORMAL TESTING)

## Notes created

- this note; [[INV71-0016 Is there evidence for the mechanism 'Earnings far above operating]], [[INV71-0017 Red-team follow-up does the accrual effect survive inside]], [[INV71-0026 BOT 1 sent 10 FD-70 ideas from detector A02 (free cash flow improving]], [[INV71-0027 BOT 1 sent 3 FD-70 ideas from detector A03 (deteriorating earnings]], [[INV71-0034 Re-review BOT 1's FD-70 detector A02 (free cash flow improving faster]], [[INV71-0037 Challenge cycle does 'high accruals precede weaker next-year earnings]], [[INV71-0040 Challenge cycle does 'high accruals precede weaker next-year earnings]], [[H71-0005 Earnings far above operating cash flow tend to fade the next year]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
