---
categories:
  - "[[Evergreen]]"
created: 2026-12-07
source: "Financial Brain 72.0 development and evaluation runs, data/fb72/dev/results.json (GitHub run 47893138404) and data/fb72/eval/results.json (run 47893598243), 7 Dec 2026"
tags:
  - evergreen
---

# A weak-price filter is also a bet against momentum

## Idea

Financial Brain 72.0 tested a cash-conversion idea: buy firms whose operating cash flow per dollar of assets rose over the last fiscal year while their stock lagged the market. The lag was a filter: keep only stocks below the median 12-1 month return of the 1,000 most traded US stocks.

That filter alone gave the portfolio a large negative momentum exposure. In 2017-2020 the momentum proxy's beta was -0.37 (t -6.2). Net of 10 bp a side, the raw excess over the equal-weight universe was small: +0.10% a month (t 0.5). After the factor proxies were taken out, the alpha was +0.18% a month (t 1.8). The revision tested once on 2021-07 to 2024-05 kept a beta of -0.26 (t -2.7). Its excess was +0.15% a month (t 0.3).

## Why it matters

A signal built on "good business, beaten-down price" mixes two bets. One is the business signal. The other is a short position in momentum, which did well in some years and badly in others. Raw returns cannot separate them, so such ideas are judged by factor alpha against proxies built in the same universe. Neither window gave this idea enough evidence to call it an edge.

## Related

- [[The CIO's growth-and-trend approach trailed SPY from 2017 to 2025]]
- [[A rule must survive the try-to-kill-it tests before it trades]]
- [[An avoid list is a factor bet, not a neutral filter]]
