---
type: forecast-evaluation
categories:
  - "[[Research]]"
assessments: 373
tags:
  - market-intelligence
  - financial-brain-43
---

# Forecast Evaluation

373 assessments recorded in `state/news/assessments.jsonl` (hash-chained; the original scenario is never rewritten). An outcome is added once each horizon has passed.

| Instrument kind / horizon | Outcomes | Inside the volatility band | Inside bear-bull | Direction as hinted | Median error vs base |
|---|---|---|---|---|---|
| company / next session | 173 | 120/173 | 32/45 | 29/53 | 2.1% |
| company / one week | 120 | 72/120 | 10/20 | 21/40 | 5.8% |
| fund / next session | 186 | 156/186 | 0/0 | 27/50 | — |
| fund / one week | 131 | 58/131 | 0/0 | 21/39 | — |

A one-standard-deviation band should contain roughly two outcomes in three if it is honest; far more means it is too wide, far fewer means too narrow. With few outcomes, none of these rates means much yet.

## Lessons proposed

- company / next session: the text's direction matched the price 29 of 53 times, no better than a coin: propose showing headline direction as context only for this group
- company / one week: the text's direction matched the price 21 of 40 times, no better than a coin: propose showing headline direction as context only for this group
- fund / next session: the text's direction matched the price 27 of 50 times, no better than a coin: propose showing headline direction as context only for this group
- fund / one week: the volatility band held only 58 of 131 outcomes (44%, expected about 68%): it is too narrow here; propose a longer or stress-weighted volatility window, tested on the next 20 outcomes
- fund / one week: the text's direction matched the price 21 of 39 times, no better than a coin: propose showing headline direction as context only for this group

Proposals only: a change to the agent's method is tested on later outcomes before it is adopted, and the assessments it would change are never rewritten.

Related: [[00 - Daily Market Intelligence]]
