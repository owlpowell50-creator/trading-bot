---
type: forecast-evaluation
categories:
  - "[[Research]]"
assessments: 544
tags:
  - market-intelligence
  - financial-brain-43
---

# Forecast Evaluation

544 assessments recorded in `state/news/assessments.jsonl` (hash-chained; the original scenario is never rewritten). An outcome is added once each horizon has passed.

| Instrument kind / horizon | Outcomes | Inside the volatility band | Inside bear-bull | Direction as hinted | Median error vs base |
|---|---|---|---|---|---|
| company / next session | 261 | 178/261 | 46/71 | 44/76 | 2.9% |
| company / one week | 180 | 107/180 | 21/47 | 28/55 | 6.3% |
| fund / next session | 272 | 204/272 | 0/0 | 40/76 | — |
| fund / one week | 193 | 99/193 | 0/0 | 28/52 | — |

A one-standard-deviation band should contain roughly two outcomes in three if it is honest; far more means it is too wide, far fewer means too narrow. With few outcomes, none of these rates means much yet.

## Lessons proposed

- company / one week: the text's direction matched the price 28 of 55 times, no better than a coin: propose showing headline direction as context only for this group
- fund / next session: the text's direction matched the price 40 of 76 times, no better than a coin: propose showing headline direction as context only for this group
- fund / one week: the text's direction matched the price 28 of 52 times, no better than a coin: propose showing headline direction as context only for this group

Proposals only: a change to the agent's method is tested on later outcomes before it is adopted, and the assessments it would change are never rewritten.

Related: [[00 - Daily Market Intelligence]]
