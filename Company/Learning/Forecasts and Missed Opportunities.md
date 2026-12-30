---
type: forecasts
categories:
  - "[[Research]]"
updated: 2026-12-30
tags:
  - financial-brain-39
  - learning
---

# Forecasts and Missed Opportunities

## The skill pack's time machine

Registered forecasts: 202; scored: 195 (a verdict needs 30). worse than the base rates.

| Forecast P(target first) | Forecasts | Mean forecast | Observed target first |
|---|---|---|---|
| 0.00-0.25 | 122 | 0.12 | 0.09 |
| 0.25-0.30 | 41 | 0.27 | 0.15 |
| 0.30-0.35 | 23 | 0.33 | 0.00 |
| 0.35-0.40 | 8 | 0.37 | 0.25 |
| 0.40-1.00 | 1 | 0.40 | 0.00 |

Brier score 0.5139 (base-rate reference 0.499), log loss 0.9419.

## Skipped candidates

Replayed: 214; with an outcome: 211; skipped average -0.317R (95% range [-0.464, -0.17]) vs taken 0.4R over 2 trades. too few outcomes to judge the filter.

Each skipped candidate is replayed from the open of the bar after its decision with the same stop and target, flat at 15:55, on IEX 5-minute bars. A skip is judged against the rule that made it, not against what happened next.

| Skip reason | Candidates | Average R if taken |
|---|---|---|
| news | 21 | +0.15 |
| time machine | 190 | -0.37 |

## Long-term bot

No return forecasts were registered before 4 Dec 2026: forecast evaluation is unavailable. Holdings theses are judged at the next month-end signal from the account's own fills.
