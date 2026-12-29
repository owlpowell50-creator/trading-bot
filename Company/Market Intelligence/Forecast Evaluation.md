---
type: forecast-evaluation
categories:
  - "[[Research]]"
assessments: 732
tags:
  - market-intelligence
  - financial-brain-43
---

# Forecast Evaluation

732 assessments recorded in `state/news/assessments.jsonl` (hash-chained; the original scenario is never rewritten). An outcome is added once each horizon has passed.

| Instrument kind / horizon | Outcomes | Inside the volatility band | Inside bear-bull | Direction as hinted | Median error vs base |
|---|---|---|---|---|---|
| company / next session | 348 | 257/348 | 52/77 | 58/102 | 2.7% |
| company / one week | 273 | 180/273 | 33/72 | 33/81 | 6.1% |
| fund / next session | 378 | 309/378 | 0/0 | 54/100 | — |
| fund / one week | 283 | 159/283 | 0/0 | 39/80 | — |

A one-standard-deviation band should contain roughly two outcomes in three if it is honest; far more means it is too wide, far fewer means too narrow. With few outcomes, none of these rates means much yet.

## Lessons proposed

- fund / next session: the text's direction matched the price 54 of 100 times, no better than a coin: propose showing headline direction as context only for this group
- fund / one week: the text's direction matched the price 39 of 80 times, no better than a coin: propose showing headline direction as context only for this group

Proposals only: a change to the agent's method is tested on later outcomes before it is adopted, and the assessments it would change are never rewritten.

Related: [[00 - Daily Market Intelligence]]
