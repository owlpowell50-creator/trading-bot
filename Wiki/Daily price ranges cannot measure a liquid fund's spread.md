---
categories:
  - "[[Evergreen]]"
created: 2026-12-14
source: "tools/eventlab/calibrate.py run 14 Dec 2026 on data/loop/prices.csv (Jan 2023 - Nov 2025); state/costs.json (paper fills, 11 Dec 2026); Abdi and Ranaldo (2017) RFS 30(12); Corwin and Schultz (2012) JF 67(2); Jahan-Parvar and Zikes (2023) RFS"
tags:
  - evergreen
---

# Daily price ranges cannot measure a liquid fund's spread

## Idea

Spread estimators built from daily highs, lows and closes (Abdi-Ranaldo, Corwin-Schultz) were made for stocks whose spreads are tens of basis points. On liquid ETFs they measure intraday volatility instead. Run on Jan 2023 - Nov 2025 they gave SPY a spread of about 45 bp (Abdi-Ranaldo) and 22 bp (Corwin-Schultz), while SPY's real quoted spread is one cent on a $400-$700 price, under 0.3 bp. Across twelve ETFs the median was 24 bp. Flooring each two-day estimate at zero before averaging, an easy mistake, raised SPY to 72 bp.

The real yardstick is the paper accounts' own fills: 2.39 bp per entry and 3.17 bp a round trip on 7 day trades (state/costs.json, 11 Dec 2026), against the event lab's 2 bp a side for continuous fills.

## Why it matters

A cost model calibrated on these estimators would charge liquid-ETF strategies ten to a hundred times their real cost and kill them for the wrong reason; one that ignores costs passes them for the wrong reason. Use measured fills where they exist, and run the 2x and 3x cost checks where they do not (the auction cost of 0.5 bp has no free data to check it against yet).

## Related

- [[A trade ledger must be checked against the broker's fills]]
- [[Most simple day-trading rules lose after costs]]
- [[A decision made at the close cannot trade at that close]]
- [[00 - Event Lab]]
