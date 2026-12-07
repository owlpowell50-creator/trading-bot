---
categories:
  - "[[Evergreen]]"
created: 2026-12-07
source: "FB71 registered tests T1 and T7 on S&P 500 10-K filings (state/fb71/registry.jsonl, 7 Dec 2026)"
tags:
  - evergreen
---

# A recovery after a bad year is mostly mean reversion unless a matched control says otherwise

## Idea

Margins of S&P 500 companies rose after restructuring years (registered test T1: median sector-relative underlying margin change +1.2% over 223 cases), which looks like evidence that charges are temporary. But companies with an equally depressed margin and no charge recovered as much (T7: restructuring minus matched control -1.05% over 78 pairs). The recovery belongs to the low margin, not to the charge.

## Why it matters

Any rule that buys after a bad year will show a recovery. Only a control group with the same starting point separates a real effect from mean reversion; without it, the backtest rewards the idea for something it did not cause.

## Related

- [[A strategy's own backtest is the first evidence against it]]
- [[A small sample cannot tell skill from luck]]
- [[A recovery after a restructuring year is no larger than ordinary mean reversion]]
