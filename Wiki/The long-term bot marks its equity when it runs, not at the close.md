---
categories:
  - "[[Evergreen]]"
created: 2026-12-05
source: "tools/titan/perf.py (PROJECT TITAN performance audit, 5 Dec 2026); state/equity.csv; state/alpaca_snapshot.json"
tags:
  - evergreen
---

# The long-term bot marks its equity when it runs, not at the close

## Idea

The equity the long-term bot writes to `state/equity.csv` is the Alpaca account value at the moment the daily run reads it (about 11:00 New York), not a closing value. When the Titan performance audit rebuilt the account from the broker's orders and the repo's closing prices on 1, 3 and 4 Dec 2026, it landed 66 to 117 dollars (0.07% to 0.13%) away from the recorded equity; valued at the snapshot's own prices at the same minute, the rebuild matched to within 2 dollars, and the 1.55 dollars of cash left over is consistent with SEC and FINRA fees on the 1 Dec sells.

## Why it matters

Any check, benchmark comparison or drawdown that mixes the bot's equity with closing prices compares two different moments. Compare like with like: snapshot prices for the snapshot, closes for closes. Otherwise a timing gap looks like an accounting error, or a real error hides inside the timing gap.

## Related

- [[A trade ledger must be checked against the broker's fills]]
- [[Before the open, a price change must use the last full session]]
- [[00 - Financial Brain Production Readiness]]
