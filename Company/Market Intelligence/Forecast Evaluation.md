---
type: forecast-evaluation
categories:
  - "[[Research]]"
assessments: 312
tags:
  - market-intelligence
  - financial-brain-43
---

# Forecast Evaluation

312 assessments recorded in `state/news/assessments.jsonl` (hash-chained; the original scenario is never rewritten). An outcome is added once each horizon has passed.

| Instrument kind / horizon | Outcomes | Inside the volatility band | Inside bear-bull | Direction as hinted | Median error vs base |
|---|---|---|---|---|---|
| company / next session | 143 | 100/143 | 24/35 | 22/43 | 2.0% |
| fund / next session | 157 | 133/157 | 0/0 | 20/40 | — |

A one-standard-deviation band should contain roughly two outcomes in three if it is honest; far more means it is too wide, far fewer means too narrow. With few outcomes, none of these rates means much yet.

## Lessons proposed

- company / next session: the text's direction matched the price 22 of 43 times, no better than a coin: propose showing headline direction as context only for this group
- fund / next session: the text's direction matched the price 20 of 40 times, no better than a coin: propose showing headline direction as context only for this group

Proposals only: a change to the agent's method is tested on later outcomes before it is adopted, and the assessments it would change are never rewritten.

Related: [[00 - Daily Market Intelligence]]
