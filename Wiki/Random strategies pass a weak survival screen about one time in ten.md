---
categories:
  - "[[Evergreen]]"
created: 2026-12-08
source: "Financial Brain 72.0 cycle 2, data/fb72/eco/sensitivity_flat10.json (post-hoc flat-cost sensitivity, survival period 2019-2020), 8 Dec 2026"
tags:
  - evergreen
---

# Random strategies pass a weak survival screen about one time in ten

## Idea

Financial Brain 72.0's second cycle ran 20 random strategy agents through the same procedure as 11 economic ones. Each agent chose one of three variants on 2017-2018 and was then judged on 2019-2020 against eight fixed elimination criteria: drawdown, persistent underperformance, risk exposure, execution, statistical weakness, overfitting, data and mechanism. With a flat 10 bp cost, 2 of 20 random agents passed every criterion, against 2 of 11 economic agents. One random agent's monthly rank correlation with returns had a t-statistic of 2.7.

The second tier rejected all of them. That tier applies the Holm correction across agents and the deflated Sharpe ratio over the 51 trials run on this window. Its best economic candidate had a Holm-adjusted p of 0.30.

## Why it matters

Survival in a population of strategies is a filter, not evidence. With enough agents, some random ones survive any screen loose enough to let real effects through. That is why random controls run beside the real agents and why survivors need the multiple-testing tier and then unseen data. A strategy that "survived" without these checks says little about an edge.

## Related

- [[A daily-bar spread estimate over one month measures volatility, not liquidity]]
- [[Every trading idea is logged before it is tested]]
- [[A rule must survive the try-to-kill-it tests before it trades]]
