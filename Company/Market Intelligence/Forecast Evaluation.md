---
type: forecast-evaluation
categories:
  - "[[Research]]"
assessments: 412
tags:
  - market-intelligence
  - financial-brain-43
---

# Forecast Evaluation

412 assessments recorded in `state/news/assessments.jsonl` (hash-chained; the original scenario is never rewritten). An outcome is added once each horizon has passed.

| Instrument kind / horizon | Outcomes | Inside the volatility band | Inside bear-bull | Direction as hinted | Median error vs base |
|---|---|---|---|---|---|
| company / next session | 180 | 124/180 | 34/47 | 31/55 | 2.4% |
| company / one week | 136 | 79/136 | 15/30 | 23/43 | 6.3% |
| fund / next session | 193 | 158/193 | 0/0 | 29/52 | — |
| fund / one week | 145 | 65/145 | 0/0 | 21/40 | — |

A one-standard-deviation band should contain roughly two outcomes in three if it is honest; far more means it is too wide, far fewer means too narrow. With few outcomes, none of these rates means much yet.

## Lessons proposed

- company / one week: the text's direction matched the price 23 of 43 times, no better than a coin: propose showing headline direction as context only for this group
- fund / one week: the volatility band held only 65 of 145 outcomes (45%, expected about 68%): it is too narrow here; propose a longer or stress-weighted volatility window, tested on the next 20 outcomes
- fund / one week: the text's direction matched the price 21 of 40 times, no better than a coin: propose showing headline direction as context only for this group

Proposals only: a change to the agent's method is tested on later outcomes before it is adopted, and the assessments it would change are never rewritten.

Related: [[00 - Daily Market Intelligence]]
