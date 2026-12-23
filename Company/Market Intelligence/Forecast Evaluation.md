---
type: forecast-evaluation
categories:
  - "[[Research]]"
assessments: 640
tags:
  - market-intelligence
  - financial-brain-43
---

# Forecast Evaluation

640 assessments recorded in `state/news/assessments.jsonl` (hash-chained; the original scenario is never rewritten). An outcome is added once each horizon has passed.

| Instrument kind / horizon | Outcomes | Inside the volatility band | Inside bear-bull | Direction as hinted | Median error vs base |
|---|---|---|---|---|---|
| company / next session | 311 | 226/311 | 51/76 | 51/90 | 2.7% |
| company / one week | 221 | 134/221 | 27/59 | 32/67 | 6.3% |
| fund / next session | 328 | 260/328 | 0/0 | 47/91 | — |
| fund / one week | 228 | 116/228 | 0/0 | 36/66 | — |

A one-standard-deviation band should contain roughly two outcomes in three if it is honest; far more means it is too wide, far fewer means too narrow. With few outcomes, none of these rates means much yet.

## Lessons proposed

- company / one week: the text's direction matched the price 32 of 67 times, no better than a coin: propose showing headline direction as context only for this group
- fund / next session: the text's direction matched the price 47 of 91 times, no better than a coin: propose showing headline direction as context only for this group
- fund / one week: the text's direction matched the price 36 of 66 times, no better than a coin: propose showing headline direction as context only for this group

Proposals only: a change to the agent's method is tested on later outcomes before it is adopted, and the assessments it would change are never rewritten.

Related: [[00 - Daily Market Intelligence]]
