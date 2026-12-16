---
categories:
  - "[[Evergreen]]"
created: 2026-12-02
source: "state/hypotheses.json H-009 to H-019, H-038 (research desk 2026-12-04), H-092 (research desk 2026-12-16)"
updated: 2026-12-16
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

**How to spot a duplicate before testing:** count the month-ends where the add-on would change the rule's weights. If it is under about 15%, the add-on repeats a signal the rule already has. A full test then mostly adds another trial to the luck haircut.

## Why it matters

The simple rule already captures most of what these add-ons try to add, and every extra rule is another chance to fit the past. New ideas for the long-term bot should be checked against this list first.

## Related

- [[Momentum across asset classes is the long-term bot's edge]]
- [[Every trading idea is logged before it is tested]]
- [[Recession lights are context, not trading rules]]
- [[Rolling protective puts cost far more than they save in a long crash]]
