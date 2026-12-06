---
categories:
  - "[[Evergreen]]"
created: 2026-12-06
source: "tools/fb66/research.py and tests/test_fb66.py (FB66 cross-check with BOT 3's fundamental tables, 6 Dec 2026); SEC EDGAR companyfacts"
tags:
  - evergreen
---

# An SEC fact's fiscal-period tag describes the filing, not the figure

## Idea

In SEC companyfacts, each value carries `fy` and `fp` (for example `FY` or `Q1`). They describe the filing the value appeared in, not the period the value covers. A 10-K tagged `FY` also reports quarterly figures and earlier years, and a 10-Q reports figures from other periods. To pick a company's annual revenue, test the value itself: a 10-K presentation whose `start` to `end` spans 330 to 400 days. Then take the newest such presentation that was public before the decision.

On 6 Dec 2026, BOT 2's first point-in-time retrieval used `fp = FY` as its annual test. It disagreed with BOT 3's fundamental tables on 7 of the 32 FB63.1 cases. Emerson came out at $1.66bn of revenue instead of $19.6bn, and Church & Dwight at $179m instead of $5.38bn: both were quarterly values from annual filings. With the duration test, all 32 cases agree on revenue, net income and operating cash flow.

## Why it matters

A quarter read as a year makes a company look 75% smaller and its growth meaningless, and nothing crashes: the number is real, only its period is wrong. Two independent implementations of the same written rule, compared case by case, found it in minutes. The same comparison found a second trap: a case snapshot holds only what was public by its own cutoff, so a 2022 snapshot cannot answer a question about 2024.

## Related

- [[A backtest must use the numbers as first filed]]
- [[A ticker is an identity only on a date]]
- [[00 - Financial Brain Validation Command Center]]
