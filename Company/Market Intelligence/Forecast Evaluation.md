---
type: forecast-evaluation
categories:
  - "[[Research]]"
assessments: 251
tags:
  - market-intelligence
  - financial-brain-43
---

# Forecast Evaluation

251 assessments recorded in `state/news/assessments.jsonl` (hash-chained; the original scenario is never rewritten). An outcome is added once each horizon has passed.

| Instrument kind / horizon | Outcomes | Inside the volatility band | Inside bear-bull | Direction as hinted | Median error vs base |
|---|---|---|---|---|---|
| company / next session | 83 | 63/83 | 6/8 | 12/25 | 2.0% |
| fund / next session | 94 | 75/94 | 0/0 | 14/23 | — |

A one-standard-deviation band should contain roughly two outcomes in three if it is honest; far more means it is too wide, far fewer means too narrow. With few outcomes, none of these rates means much yet.

## Lessons proposed

- none yet: no group has the 20 outcomes (30 for direction) a lesson needs

Proposals only: a change to the agent's method is tested on later outcomes before it is adopted, and the assessments it would change are never rewritten.

Related: [[00 - Daily Market Intelligence]]
