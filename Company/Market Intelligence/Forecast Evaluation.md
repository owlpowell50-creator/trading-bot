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
| company / next session | 274 | 190/274 | 47/72 | 46/81 | 2.9% |
| company / one week | 200 | 119/200 | 23/51 | 30/63 | 6.3% |
| fund / next session | 283 | 215/283 | 0/0 | 41/80 | — |
| fund / one week | 212 | 105/212 | 0/0 | 33/62 | — |

A one-standard-deviation band should contain roughly two outcomes in three if it is honest; far more means it is too wide, far fewer means too narrow. With few outcomes, none of these rates means much yet.

## Lessons proposed

- company / one week: the text's direction matched the price 30 of 63 times, no better than a coin: propose showing headline direction as context only for this group
- fund / next session: the text's direction matched the price 41 of 80 times, no better than a coin: propose showing headline direction as context only for this group
- fund / one week: the volatility band held only 105 of 212 outcomes (50%, expected about 68%): it is too narrow here; propose a longer or stress-weighted volatility window, tested on the next 20 outcomes
- fund / one week: the text's direction matched the price 33 of 62 times, no better than a coin: propose showing headline direction as context only for this group

Proposals only: a change to the agent's method is tested on later outcomes before it is adopted, and the assessments it would change are never rewritten.

Related: [[00 - Daily Market Intelligence]]
