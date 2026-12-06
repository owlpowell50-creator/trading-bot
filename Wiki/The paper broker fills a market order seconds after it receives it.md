---
categories:
  - "[[Evergreen]]"
created: 2026-12-06
source: "state/reality/level4_validation.json (GitHub run of 6 Dec 2026: every filled order of the day trader's Alpaca paper account, 17 Nov - 4 Dec 2026, against SIP quotes and trade prints)"
tags:
  - evergreen
---

# The paper broker fills a market order seconds after it receives it

## Idea

Across the day trader's 32 filled market orders (17 Nov - 4 Dec 2026), Alpaca's paper engine filled a median 3.9 seconds after it received the order (0.2 to 41 seconds). In that time the quote moves, so the paper price sits on either side of the quote at submission: at the touch 5 times, inside the spread 4, at or beyond the far side 13, worse than the touch 10. Its stop legs filled a median 3.7 seconds after the first trade print through the stop.

Even so, the quote-aware simulator (level 4: the NBBO when the broker received the order) lands within a median 0.95 basis points of the paper fill, against 4.99 for a fill at the next 1-minute bar's open with stated costs (level 3) and 4.94 for the last close before the order. On the 14 brackets that exited through a leg, both levels named the same first leg as the broker; no bar in this sample reached both legs, so the case level 4 exists for (sequencing inside one bar) did not occur in real fills and is shown on synthetic data only.

## Why it matters

The paper account is what forward tests are judged against, so its fill rule is part of every result. A few seconds of delay is noise for these orders (27 to 180 shares of SPY or QQQ), but it means a paper fill is not the price at the decision: a backtest that fills at the last close before the order is off by a median of about five basis points per order here (in either direction). The comparison is with Alpaca's paper engine, not with real-money executions.

## Related

- [[A stop fills at the open when the price gaps through it]]
- [[A trade ledger must be checked against the broker's fills]]
- [[Most simple day-trading rules lose after costs]]
- [[00 - PROJECT REALITY Command Center]]
