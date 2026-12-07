---
categories:
  - "[[Research]]"
type: investigation
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "INV71-0026"
kind: "bot1_ideas"
confidence: "MODERATE"
tags:
  - type/research
  - domain/methods
---

# INV71-0026 BOT 1 sent 10 FD-70 ideas from detector A02 (free cash flow improving

> [!info] Chosen by the loop, from its own approved queue (highest tier, then score) (agenda item Q71-0033), 2026-12-07T18:47:41+00:00 to 2026-12-07T18:47:42+00:00 UTC. Stop: question answered within budget.

**Question.** BOT 1 sent 10 FD-70 ideas from detector A02 (free cash flow improving faster than earnings): keep, reject or needs data?

**Conclusion.** BOT 1 detector A02 (free cash flow improving faster than earnings): 10 ideas: NEEDS DATA 7, REJECT 2, KEEP 1. Independent re-check: 37 figures agree, 0 disagree. No idea is a recommendation; verdicts go back to BOT 1.

## Reasoning chain (14 steps)

| Step | Note |
|---|---|
| observe | BOT 1 sent 10 FD-70 ideas from detector A02 (free cash flow improving faster than earnings): keep, reject or needs data? |
| why it matters | tier 1 score 21: {"analytical_value": 2, "evidence_quality": 2, "missing_evidence_importance": 1, "falsifiability": 2, "novelty": 2, "economic_plausibility": 2, "data_accessibility": 3, "financial_significance": 3, "research_cost": 2, "misleading_risk": 2} |
| retrieve existing knowledge | FB68 retrieval: ['Free cash flow can fall while revenue rises', 'Why FB64 approved no investments', "A strategy's own backtest is the first evidence against it", 'SEC filing deadlines bound every earnings-date estimate', '00 - Financial Brain 70.0 Market Discovery Command Center']; memory: 0 prior hypotheses, 1 prior investigations, 0 recorded failures |
| identify missing evidence | capex fell -41%: free cash flow rose from a capex cut, which is not the accrual mechanism; capex fell -51%: free cash flow rose from a capex cut, which is not the accrual mechanism; operating cash flow above a loss usually reflects stock-based pay added back and working capital, not cash conversion; outside the universe T3 and T8 measured (S&P 500 non-financial companies): the measured effect does not transfer automatically |
| generate explanations | MEASURED by FB71: registered tests T3 and T8 (low accruals, i.e. cash ahead of earnings, preceded better next-year earnings changes) |
| investigate the strongest | D70-0021 AGX: NEEDS DATA: capex fell -41%: free cash flow rose from a capex cut, which is not the accrual mechanism / D70-0022 URI: REJECT: capex from the fallback concept PaymentsToAcquireProductiveAssets, which can hold only part of construction spending / D70-0023 TREX: NEEDS DATA: outside the universe T3 and T8 measured (S&P 500 non-financial companies): the measured effect does not transfer automatically / D70-0024 ON: NEEDS DATA: capex fell -51%: free cash flow rose from a capex cut, which is not the accrual mechanism |
| search for contradictory evidence | a one-off working-capital release that reverses / capex cut that harms future growth / timing of tax or customer payments |
| investment implications | none: research only |
| confidence and uncertainty | MODERATE |
| testable hypotheses | [[H71-0005 Earnings far above operating cash flow tend to fade the next year]] |
| next research task | none |
| record | registry + state/fb71/investigations/[[INV71-0026 BOT 1 sent 10 FD-70 ideas from detector A02 (free cash flow improving]].json |
| update memory | recall index updated |
| stop | question answered within budget |

## Verified facts

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| URI ocf for the fiscal year ended 2025-12-31 (BOT 1, FD-70 D70-0022) | 5.19bn | `NetCashProvidedByUsedInOperatingActivities` | 2025-12-31 | 0001067701-26-000007 | 2026-01-28 |
| URI ocf for the fiscal year ended 2024-12-31 (BOT 1, FD-70 D70-0022) | 4.55bn | `NetCashProvidedByUsedInOperatingActivities` | 2024-12-31 | 0001067701-25-000008 | 2025-01-29 |
| URI ocf for the fiscal year ended 2023-12-31 (BOT 1, FD-70 D70-0022) | 4.70bn | `NetCashProvidedByUsedInOperatingActivities` | 2023-12-31 | 0001067701-24-000007 | 2024-01-24 |
| EW ocf for the fiscal year ended 2025-12-31 (BOT 1, FD-70 D70-0025) | 1.60bn | `NetCashProvidedByUsedInOperatingActivities` | 2025-12-31 | 0001099800-26-000009 | 2026-02-25 |
| EW ocf for the fiscal year ended 2024-12-31 (BOT 1, FD-70 D70-0025) | 542.3m | `NetCashProvidedByUsedInOperatingActivities` | 2024-12-31 | 0001099800-25-000005 | 2025-02-28 |
| EW ocf for the fiscal year ended 2023-12-31 (BOT 1, FD-70 D70-0025) | 895.8m | `NetCashProvidedByUsedInOperatingActivities` | 2023-12-31 | 0001099800-24-000004 | 2024-02-12 |
| PINS ocf for the fiscal year ended 2025-12-31 (BOT 1, FD-70 D70-0052) | 1.28bn | `NetCashProvidedByUsedInOperatingActivities` | 2025-12-31 | 0001506293-26-000021 | 2026-02-12 |
| PINS ocf for the fiscal year ended 2024-12-31 (BOT 1, FD-70 D70-0052) | 964.6m | `NetCashProvidedByUsedInOperatingActivities` | 2024-12-31 | 0001506293-25-000022 | 2025-02-06 |
| PINS ocf for the fiscal year ended 2023-12-31 (BOT 1, FD-70 D70-0052) | 613.0m | `NetCashProvidedByUsedInOperatingActivities` | 2023-12-31 | 0001506293-24-000018 | 2024-02-08 |

## Counterarguments

- a one-off working-capital release that reverses
- capex cut that harms future growth
- timing of tax or customer payments

## Sources

- BOT 1 FD-70 (state/fb70/registry.jsonl)
- state/fb70/handoff.json

FB68 notes retrieved: [[Free cash flow can fall while revenue rises]], [[Why FB64 approved no investments]], [[A strategy's own backtest is the first evidence against it]], [[SEC filing deadlines bound every earnings-date estimate]], [[00 - Financial Brain 70.0 Market Discovery Command Center]]

## Connections

- **accruals (earnings above cash) → next-year earnings change** (MEASURED): accruals reverse (T3, T8). T3: top accrual quintile -0.18% vs bottom +2.75% (median next-year change in net income / assets, 4919 company-years); T8: negative in 3 of 3 return-on-assets bands

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
- [[H71-0005 Earnings far above operating cash flow tend to fade the next year]]
