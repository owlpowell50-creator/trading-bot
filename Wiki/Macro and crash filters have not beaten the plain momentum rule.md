---
categories:
  - "[[Evergreen]]"
created: 2026-12-02
source: "state/hypotheses.json H-009 to H-019, H-038 (research desk 2026-12-04), H-092 (research desk 2026-12-16), H-093 (research desk 2026-12-17), H-094 (research desk 2026-12-18), H-102 (research desk 2026-12-22)"
updated: 2026-12-22
tags:
  - evergreen
---

# Macro and crash filters have not beaten the plain momentum rule

## Idea

Eleven add-ons to the long-term rule were tested and killed ([[H-009]] to [[H-019]]). They include crash brakes below the 100/150/200-day average (whipsaw, costing 1.5 to 4 points a year), faster re-entry after a crash, skipping correlated picks, ranking by risk-adjusted momentum, parking cash in Treasuries, skip-month momentum, a drawdown cut, two rebalance tranches, three crash guards, and a filter that keeps real estate and long bonds out while T-bill yields rise. The last one passed the three breaker tests but failed the both-halves rule, costing about 0.5 points a year.

A twelfth, a Treasury momentum overlay (hold 20y+ Treasuries only when their 6-month return beats T-bills, [[H-038]], tested 4 Dec 2026), changed the rule's long-bond weight in only 36 of 480 month-ends (8%) from 1987 to 2026. The rule's own score (average of 3/6/12-month returns, must beat T-bills) already makes almost the same call. Added on top, it lowered the Sharpe ratio from 0.69 to 0.66, and in the first half from 0.81 to 0.74.

A thirteenth, a one-month confirmation filter ([[H-092]], tested 16 Dec 2026), was meant to stop CORE from buying an asset that had a negative last month. It barely ever applies. From May 1997 to 14 Dec 2026, CORE opened 150 new positions, and only 13 of them came after a negative month. The filter changed the weights at only 12 of 355 month-ends (3.4%), because an asset whose 3/6/12-month average beats T-bills rarely has a losing last month. Where it did apply, it cost a little:

| Sharpe ratio | CORE | With the filter |
|---|---|---|
| Second half (from March 2012) | 0.833 | 0.809 |
| Last 30% (from January 2018) | 0.855 | 0.824 |
| Double costs | 0.905 | 0.893 |

This is consistent with research showing that asset-class returns persist from 1 to 12 months rather than reversing.

A fourteenth, turning-point sizing ([[H-093]], tested 17 Dec 2026), is not a duplicate: it changed the weights at 163 of 355 month-ends (46%). It follows Garg, Goulding, Harvey and Mazzoleni (FAJ 2021), who find trend signals lose money where the 12-month and 2-month trends disagree. Each CORE pick whose 12-month and 2-month returns had opposite signs was held at half weight, with the rest in T-bills. It lost anyway, because cutting at a "turn" also cut picks whose trend went on. This table measures Sharpe over T-bills; the H-092 table above uses total returns, so its numbers are higher.

| Sharpe over T-bills (May 1997 to 14 Dec 2026) | CORE | Half weight at turns (2-month) | (1-month) |
|---|---|---|---|
| Full period | 0.747 | 0.678 | 0.664 |
| Second half (from March 2012) | 0.672 | 0.585 | 0.613 |
| Last 30% (from January 2018) | 0.622 | 0.514 | 0.528 |
| 2008 return | +20.3% | +15.1% | +11.7% |

The worst fall barely changed (-17.6% against -17.2%), so the cost bought almost no protection. An add-on that binds often is not automatically better than one that binds rarely: both have lost to the plain rule.

A fifteenth, a stock-bond correlation filter ([[H-094]], tested 18 Dec 2026), moved a Treasury pick to T-bills whenever the 63-day correlation of daily SPY and IEF returns was positive at the month-end, the idea being that bonds stop hedging in inflation regimes like 2022. It is another duplicate: it changed only 16 of 356 month-ends (4.5%) and last acted in October 2016. CORE already left bonds out in 2022, because a bond fund that falls with stocks fails the must-beat-T-bills test, so 2008, 2020 and 2022 came out identical. Sharpe over T-bills was 0.749 against CORE's 0.747 over the full period, but 0.791 against 0.818 in the first half, and the 126-day version was 0.721. On 14 Dec 2026 the 63-day correlation was -0.25: even in a hiking cycle, stocks and Treasuries were not moving together on a 3-month view.

A sixteenth, breadth crash protection ([[H-102]], tested 22 Dec 2026), is the opposite failure: it binds far too often. It follows Keller and Keuning's Protective Asset Allocation (2016). It counts how many of the 7 assets close above their 13-month average and moves a share of the whole book to T-bills that grows as that count falls. With only 7 assets (PAA used 12), a few weak ones are enough to empty the book. The overlay changed 279 of 356 month-ends (78%) and held 55% in T-bills on average. It cut the worst fall from -17.6% to -13.1%, but CAGR fell from 9.9% to 6.2%. In 2008 and 2020 it pulled CORE out of the Treasuries that carried it: 2008 returned +4.6% against +20.3%.

| Sharpe over T-bills (May 1997 to 22 Dec 2026, 10 bp) | CORE | PAA2 (a=2) | PAA1 (a=1) |
|---|---|---|---|
| First half (to March 2012) | 0.821 | 0.741 | 0.780 |
| Second half | 0.677 | 0.533 | 0.637 |
| Last 30% (from February 2018) | 0.682 | 0.685 | 0.782 |

Breadth is a signal about the whole market, but CORE's risk sits in its three picks. Cutting good picks because unrelated assets are weak costs more than it saves.

**How to spot a duplicate before testing:** count the month-ends where the add-on would change the rule's weights. If it is under about 15%, the add-on repeats a signal the rule already has. A full test then mostly adds another trial to the luck haircut. If it is far above half, check that the add-on is not simply a cash weight in disguise: a blunt cut that binds most months has also lost.

## Why it matters

The simple rule already captures most of what these add-ons try to add, and every extra rule is another chance to fit the past. New ideas for the long-term bot should be checked against this list first.

## Related

- [[Momentum across asset classes is the long-term bot's edge]]
- [[Every trading idea is logged before it is tested]]
- [[Recession lights are context, not trading rules]]
- [[Rolling protective puts cost far more than they save in a long crash]]
