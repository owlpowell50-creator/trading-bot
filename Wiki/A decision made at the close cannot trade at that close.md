---
categories:
  - "[[Evergreen]]"
created: 2026-12-14
source: "tools/eventlab (event-driven backtester, 14 Dec 2026); state/eventlab/demo.json (loop strategies re-run with realistic fills, 2007-07-02 to 2025-11-28); NYSE and Nasdaq market-on-close cut-off 15:50 ET"
tags:
  - evergreen
---

# A decision made at the close cannot trade at that close

## Idea

A rule that reads a day's closing price has already missed that day's closing auction: market-on-close orders must be in by 15:50 New York time, ten minutes before the price the rule needs is printed. The honest fills are the next opening auction (09:30) or the next closing auction. A close-to-close backtest that decides and trades at the same close is an idealisation, and the event-driven backtester in `tools/eventlab` refuses it: an order can only fill at a price printed after the order was sent, and the engine raises if that is ever broken.

Re-running three research-loop strategies through the engine on 14 Dec 2026 (2007-07-02 to 2025-11-28, same targets, the loop's own 10 bp cost) moved yearly return by -0.3 to +0.1 points: volmanaged 8.87% -> 8.73%, tsmom 5.23% -> 5.36%, industry_lead 7.38% -> 7.12%. Small for monthly rules on liquid ETFs; it grows with turnover and with how much a rule's signal day moves overnight.

The same run found that the loop's no-trade band can leave targets adding up to more than 100% (tsmom: up to 124% on 46 of 127 rebalance days), which the loop's back-test holds for one day without paying for leverage. The engine scales the traded names down so the account's no-leverage limit holds. The loop's own back-test does the same since 22 Dec 2026.

On 22 Dec 2026 the 29 research-loop strategies were re-run with trading one day after the signal (their own published settings, July 2007 to December 2020). Most did not care: 26 of the 29 lost 0.06 of Sharpe or less, or got better. The fast ones did. IBS, which buys a weak close, fell from 0.59 to 0.17, and the VIX term-structure rule from 0.53 to 0.41. The loop's pipeline now runs this test on every idea, and a rule that no longer beats SPY a day later cannot pass.

## Why it matters

A same-close fill is a quiet form of look-ahead: the result looks better than anything the bots could have done. Using the next auction keeps backtests to what an order sent after the signal could really get.

## Related

- [[A stop fills at the open when the price gaps through it]]
- [[The paper broker fills a market order seconds after it receives it]]
- [[A rule must survive the try-to-kill-it tests before it trades]]
- [[00 - Event Lab]]
