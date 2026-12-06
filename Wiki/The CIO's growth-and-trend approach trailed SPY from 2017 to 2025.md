---
categories:
  - "[[Evergreen]]"
created: 2026-12-05
source: "Financial Brain 63.1 strategy backtest, data/fb631/strategy/backtest.json (GitHub run 47554528476, 5 Dec 2026); re-run data/fb631/strategy_v2/compare.json (6 Dec 2026)"
tags:
  - evergreen
---

# The CIO's growth-and-trend approach trailed SPY from 2017 to 2025

## Idea

Financial Brain 63.1 ran the CIO's whole decision, with the same code that decided the 63.0 NuScale case, at every month-end from December 2016 to August 2025 on the 1,000 most traded US stocks, delisted ones included. A stock passed when its fundamentals and chart were both supportive, no negative 8-K item had been filed, the risk officer approved and no high-severity challenge was open. Each pass was bought at the next open with a 15% stop and a 12-month exit.

The point-in-time version approved 5,439 trades. They returned on average 1.1 points less than SPY over the same dates (t = -2.9), and 1.8 points less when averaged by formation month (t = -2.2). The shortfall was about the same in 2017-2021 and in 2022-2025. A $100,000 account taking the passes in a fixed order gained 107% while SPY gained 276% over the same dates. 57% of the trades hit the 15% stop, at -15.2% on average; the rest averaged +31.5%.

A re-run on 6 Dec 2026 closed two gaps. It added price history from before 2016, so the first formations had a chart reading, and it fixed an engine crash. Trades rose to 5,618 and the shortfall narrowed to 0.9 points (t = -1.9). It stayed negative in both halves, and no validated edge appeared at any of the 32 cases' decision dates.

## Why it matters

The CIO's rule that it trades only with a validated edge is what kept all 32 cases of 63.1 at NO TRADE, and this test is the evidence behind it. Agreement between a good business and a rising chart was not an edge on its own over these nine years. The stop may matter more than the selection, but that is a hypothesis: nothing was tuned on these results.

## Related

- [[Trend-aligned chart buy signals did not beat the average stock]]
- [[A rule must survive the try-to-kill-it tests before it trades]]
- [[A stop fills at the open when the price gaps through it]]
