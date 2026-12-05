---
categories:
  - "[[Evergreen]]"
created: 2026-12-05
source: "Financial Brain 63.0 case on NuScale Power (data/fb63/decision/decision.json risk_review; data/fb63/snapshot/crosscheck.json); data/fb631/pricecheck_validation.json (5 Dec 2026)"
tags:
  - evergreen
---

# A big one-day move confirmed by a second source is news, not a data error

## Idea

A price check that flags any one-day move above 25% as a data fault cannot tell a broken price file from a real event. In the Financial Brain 63.0 case, the data report flagged two NuScale Power moves: +40.0% on 16 Oct 2024 and -27.5% on 27 Jan 2025. The risk officer then rejected the order for "market data valid" and "no unresolved data issues". Alpaca's as-traded closes matched the frozen Yahoo closes to within 0.00001% on all 900 days, so both moves were real.

The opposite case is the 3 Dec 2026 PDBC day. Yahoo showed -25.5% while the proxy fund DBC fell 0.4% and Alpaca disagreed by 25 points: that was a missed distribution, a genuine data error.

The rule that separates them is to keep the flag when a second source disagrees, and clear it when a second source confirms the close within 0.5%.

Financial Brain 63.1 (5 Dec 2026) turned this into `tools/fb631/pricecheck.py`. Every move of 25% or more passes nine stages, and the raw observation is kept unchanged. The stages are bar integrity, corporate actions, a second source, volume against the 20-session median, a bad-tick reversal, a stale catch-up, a halt or reopening, an SEC filing that day, and the market and sector. The move is then classified CONFIRMED MARKET MOVE, LIKELY DATA ERROR or UNRESOLVED. Only the last two stop a buy. The three real cases come out as expected: both NuScale moves are confirmed, with volume 5.4x and 2.9x the median, and the PDBC day is a likely data error.

## Why it matters

A safeguard that fires on the wrong cause is worse than it looks. Here the veto was harmless, because the CIO had already said NO TRADE, but it would block every volatile stock for a reason that is not true. Its stated reason would also teach the wrong lesson. The 25% rule in [[02 - Risk Limits]] was written for diversified ETFs, where such a move is almost always an error. For single stocks it is not.

## Related

- [[A stop must never block an order that only reduces risk]]
- [[A kill switch belongs in code, not in a prompt]]
- [[02 - Risk Limits]]
