---
categories:
  - "[[Evergreen]]"
created: 2026-12-05
source: "tools/risk42/hedges.py replay(): S&P 500 (SPY) with ^VIX and ^IRX from data/history.csv and data/universe.csv, 1993-02-01 to 2026-09-25, 134 quarters (Financial Brain 42.0, 5 Dec 2026)"
tags:
  - evergreen
---

# Rolling protective puts cost far more than they save in a long crash

## Idea

Buying a 3-month put 5% below the S&P 500 every quarter caps each quarter's loss, but it does not cap a crash that lasts several quarters. Each new put is struck 5% below an already lower price. In a replay from 1993 to 2026, with each put priced from that day's VIX and T-bill rate, the return fell from 10.9% a year to 4.3%. The worst quarter improved from −29.6% to −13.7%, but the worst fall across quarter ends barely moved: −52.8% for the index alone against −51.4% with the puts. A put spread (95%/80%) and a 90% put cost less: 6.4% and 6.3% a year. A zero-cost collar cut the worst fall to −31.9% by giving up almost all of the upside (best quarter +5.6%).

## Why it matters

- Insurance against a 20% fall is not free. The price is about 4.5 to 6.5 percentage points of yearly return, depending on the strike.
- For a slow bear market (2000–02, 2007–09), holding less risk (more T-bills, or a lower-beta mix) reduces the loss more reliably than rolling puts.
- Option prices are model values from VIX plus an assumed skew and a 3% trading cost, so real costs were probably higher. They are not quotes.
- Small accounts cannot size index options. The long-term paper account (about $92,000, beta 0.36) needed 0.46 SPY contracts on 5 Dec 2026, so a whole contract over-hedges it about 2.2 times.

## Related

- [[Macro and crash filters have not beaten the plain momentum rule]]
- [[A rule must survive the try-to-kill-it tests before it trades]]
- [[A small sample cannot tell skill from luck]]
