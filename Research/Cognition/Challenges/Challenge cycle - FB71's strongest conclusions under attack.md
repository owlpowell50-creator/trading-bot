---
categories:
  - "[[Research]]"
type: challenge cycle
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
challenges: 9
tags:
  - type/research
  - domain/quantitative
---

# Challenge cycle - FB71's strongest conclusions under attack

During each authorized research run the loop attacks the Brain's strongest conclusions with registered tests. Each test's specification, including the probability that the conclusion survives, was committed to git before the code that runs it existed.

| Test | Conclusion | Challenge | P(survive) stated before | Outcome | Result |
|---|---|---|---|---|---|
| X1 | H71-0005 | Time stability: does the accrual spread hold in both halves of the sample? | 0.75 | SURVIVES | {} |
| X2 | H71-0005 | Placebo: is the spread larger than shuffled accruals produce? | 0.9 | SURVIVES | {"actual_difference": -0.0293, "n": 4919, "placebo_5th_percentile": -0.003, "placebo_median": -0.0011, "placebo_min": -0.0038, "share_of_placebos_below_actual": 0.0} |
| X3 | H71-0005 | Confounder: is the accrual effect the asset-growth (investment) effect in disguise? | 0.65 | SURVIVES | {"n": 4845, "corr_accruals_asset_growth": 0.013, "negative_terciles": 3} |
| X4 | H71-0005 | Sector neutrality: does the spread hold when accruals are ranked within each sector? | 0.7 | SURVIVES | {"pooled_difference": -0.0217, "n": 4919, "sectors_negative": 9, "sectors_tested": 9} |
| X5 | H71-0005 | Alternative definition: accruals and the outcome scaled by average assets | 0.92 | SURVIVES | {"difference": -0.0262, "n": 4843} |
| X6 | H71-0003 | Confounder: does the link survive the business cycle? | 0.55 | SURVIVES | {"n": 13, "corr_capex_semis": 0.8841, "corr_capex_economy": 0.2667, "corr_semis_economy": 0.5094, "partial_corr": 0.9022} |
| X7 | H71-0003 | Leave one spender out: does any single spender carry the link? | 0.6 | SURVIVES | {"lowest": 0.7345} |
| X8 | H71-0001 | Re-match: does the falsification hold when controls also match size? | 0.7 | SURVIVES | {"treated": 81, "pairs": 38, "median_difference": -0.0136, "share_treated_better": 0.3684} |
| X9 | H71-0005 | One-off items: does the accrual effect survive without company-years carrying a large one-off item? | 0.75 | SURVIVES | {"full_difference": -0.0293, "n_full": 4919, "difference_without_one_offs": -0.0247, "n_clean": 4149, "flagged_company_years": 620, "unmeasurable_company_years": 150, "share_of_top_quintile_flagged": 0.1577, "share_of_bottom_quintile_flagged": 0.1485} |

## Reading

9 of 9 challenges survived. The accrual effect (H71-0005) held in both halves of the sample, against a placebo, inside every asset-growth tercile and every sector, with average-asset scaling and without one-off items; its fundamental evidence support rose to HIGH. The cloud-capex link (H71-0003) held against the business cycle and without any single spender, but stays CHALLENGED: it is same-year only and dated capex plans are missing. The falsification of the restructuring idea (H71-0001) held when controls were also matched on size.

> [!warning] Every challenge survived, and the stated probabilities averaged well under 1. FB71 was under-confident on this set, or its challenges were too easy: the next cycle should include tests more likely to fail (for example out-of-universe samples) [[Calibration report - FB71's stated and fitted probabilities]].

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[A small sample cannot tell skill from luck]]
- [[A recovery after a bad year is mostly mean reversion unless a matched control says otherwise]]
