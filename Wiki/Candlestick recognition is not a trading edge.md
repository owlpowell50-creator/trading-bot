---
categories:
  - "[[Evergreen]]"
created: 2026-12-14
source: "tools/candles (PREREG.md, registered protocol 5043d8f19a6c151f on state/evidence/registry.jsonl), state/candles/results.json, run of 14 Dec 2026"
tags:
  - evergreen
---

# Candlestick recognition is not a trading edge

## Idea

A machine can learn to recognise candlestick patterns almost perfectly, and the patterns still predict nothing worth trading. On 14 Dec 2026 a small neural network (one hidden layer of 64 units, numpy) learned 17 textbook patterns from rule labels and found 96.5% of the pattern candles in unseen 2021-Nov 2025 data across 58 ETFs; logistic regression on the same numbers reached only 54.1% overall accuracy, because the rules are AND-combinations of thresholds and depend on where one candle sits against the one before. Wick and body shares alone were not enough for either model.

The real test asked whether the next 1, 5 or 20 days after each pattern beat random candles of the same ETF, calendar year and market regime, entry at the next open, after 20 bp a round trip. Of 102 counted trials (17 patterns x 3 horizons x rule or network labels), none was significant in 2010-2020 after Holm, and none passed validation (2021-22) and the one-look holdout (2023 to Nov 2025). About 5 of 102 had a raw p below 0.05, which is what luck alone gives. The largest pattern moves were a few basis points a day, smaller than one round trip, and the 20-day leanings came from the trend rule inside the pattern (one-week reversal), not the candle shape.

## Why it matters

Accuracy at copying a rule says nothing about whether the rule carries information. Any chart-pattern idea needs the forward-return test against a matched random baseline, after costs and with every pattern, horizon and model counted, before it is called an edge. Heikin-Ashi ([[H-053]]) failed the same way on SPY.

## Related

- [[Candlestick Patterns]]
- [[A rule picked from many tests will do worse live]]
- [[A test period can only be used once]]
- [[Strategy Library]]
