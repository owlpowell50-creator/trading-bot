---
categories:
  - "[[Research]]"
type: calibration
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
stated_n: 16
stated_brier: 0.157
tags:
  - type/research
  - domain/quantitative
---

# Calibration report - FB71's stated and fitted probabilities

Are FB71's probabilities worth their numbers? Three measurements, kept apart.

## 1. Probabilities stated before the result (16)

Brier score 0.157 (a constant 0.5 scores 0.25; lower is better). Mean stated probability 0.632, observed hit rate 0.812: **under-confident** on this set. a small set: with 16 outcomes one surprise moves the score; it shows the direction (over- or under-confidence), not a settled calibration.

| Bin | n | Mean stated | Observed |
|---|---|---|---|
| 0.00-0.40 | 2 | 0.325 | 0.5 |
| 0.40-0.60 | 3 | 0.467 | 0.667 |
| 0.60-0.80 | 8 | 0.669 | 0.875 |
| 0.80-1.00 | 3 | 0.907 | 1.0 |

| Prediction | Stated p | Outcome | What |
|---|---|---|---|
| X8 | 0.7 | 1 | conclusion survives the challenge |
| X6 | 0.55 | 1 | conclusion survives the challenge |
| X7 | 0.6 | 1 | conclusion survives the challenge |
| X1 | 0.75 | 1 | conclusion survives the challenge |
| X2 | 0.9 | 1 | conclusion survives the challenge |
| X3 | 0.65 | 1 | conclusion survives the challenge |
| X4 | 0.7 | 1 | conclusion survives the challenge |
| X5 | 0.92 | 1 | conclusion survives the challenge |
| C1-L1 | 0.9 | 1 | link measured as SUPPORTED |
| C1-L2 | 0.35 | 0 | link measured as SUPPORTED |
| C1-L3 | 0.6 | 1 | link measured as SUPPORTED |
| C1-L4 | 0.4 | 1 | link measured as SUPPORTED |
| C1-L5 | 0.45 | 0 | link measured as SUPPORTED |
| C2-L3 | 0.6 | 0 | link measured as SUPPORTED |
| C2-L4 | 0.3 | 1 | link measured as SUPPORTED |
| X9 | 0.75 | 1 | conclusion survives the challenge |

## 2. Out of time (fitted on 2011-2016, scored on 2018-2023)

**accruals -> next-year earnings fall**: Brier 0.2292 vs 0.2379 for the training base rate, skill +3.6% (2219 company-years). Quintile probabilities {'0': 0.313, '1': 0.324, '2': 0.377, '3': 0.39, '4': 0.489}.

| Bin | n | Mean p | Observed |
|---|---|---|---|
| 0.00-0.45 | 1607 | 0.351 | 0.337 |
| 0.45-0.50 | 612 | 0.489 | 0.528 |

**return on assets -> next-year return on assets lower**: Brier 0.2314 vs 0.2494 for the training base rate, skill +7.2% (2219 company-years). Quintile probabilities {'0': 0.289, '1': 0.439, '2': 0.481, '3': 0.58, '4': 0.61}.

| Bin | n | Mean p | Observed |
|---|---|---|---|
| 0.00-0.45 | 900 | 0.36 | 0.331 |
| 0.45-0.50 | 372 | 0.481 | 0.503 |
| 0.55-0.60 | 386 | 0.58 | 0.557 |
| 0.60-1.00 | 561 | 0.61 | 0.631 |

The probabilities stayed calibrated on years they never saw, and they beat the base rate, but only by a few per cent: the mechanisms are real and weak for any single company. The mechanisms were chosen on the full sample, so this measures the probabilities, not the discovery.

## 3. Forward journal (resolves with filings not yet made)

| Prediction | p | Claim (as recorded) | Due | Status | Revises | FD-70 verdict now |
|---|---|---|---|---|---|---|
| P71-SOLV-2025 | 0.542 | SOLV's net income / assets falls in the fiscal year after 2025-12-31 (FD-70 D70-0028 (KEEP): high accruals; accruals +0.083, quintile 5) | after the next 10-K (about 2027) | PENDING |  | D70-0028 REJECT |
| P71-EW-2025 | 0.377 | EW's net income / assets falls in the fiscal year after 2025-12-31 (FD-70 D70-0025 (KEEP): cash ahead of earnings; accruals -0.038, quintile 3) | after the next 10-K (about 2027) | PENDING |  | D70-0025 REJECT |
| P71-T3-FY2025 | 0.941 | among S&P 500 non-financial companies, the top accrual quintile of fiscal 2025 has a lower median next-year change in net income / assets than the bot | after fiscal-2026 10-Ks (about April 2027) | PENDING |  |  |
| P71-SOLV-2025-r1 | 0.9 | SOLV's net income / assets falls in the fiscal year after 2025-12-31 (FD-70 D70-0028 (KEEP): high accruals; accruals +0.083, quintile 5) | after the next 10-K (about 2027) | PENDING | P71-SOLV-2025 | D70-0028 REJECT |

Claims keep the words they were recorded with. Where FB71 later changed its verdict on the FD-70 idea behind a prediction, the last column shows the verdict now; the prediction is still scored when its filing arrives, because a forecast is judged on what it said.

FB71 v1: FB71 v1 recorded LOW / MODERATE / HIGH labels, never probabilities before results: not scorable.

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[Challenge cycle - FB71's strongest conclusions under attack]]
- [[A hit rate means little without its base rate]]
