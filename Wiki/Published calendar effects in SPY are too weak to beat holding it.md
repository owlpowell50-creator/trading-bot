---
categories:
  - "[[Evergreen]]"
created: 2026-12-03
source: "Research desk tests on data/history.csv (SPY adjusted closes 1993-2026): H-024 turn of the month (2026-12-02) and H-037 pre-holiday drift (2026-12-03); Ko & Yang, Critical Finance Review 2024 (https://nowpublishers.com/article/Details/CFR-0111)"
tags:
  - evergreen
---

# Published calendar effects in SPY are too weak to beat holding it

## Idea

Calendar effects that were published decades ago no longer give SPY a usable edge. On 2 Dec 2026 the desk tested turn of the month as H-024. It survived the kill tests, but the excess over buy-and-hold was weak and shrinking: t=1.89 over 1993-2026 and only t=0.58 in the last 30%. On 3 Dec 2026 the desk tested pre-holiday drift as H-037 and it died. That test covered 303 scheduled pre-holiday days from 1993 to 2026, with costs of 4 bp a round trip. In the first half the close-to-close version earned 3.66 bp per day held against 3.67 bp for buy-and-hold. The open-to-close version lost to buy-and-hold in every period. Over the full history the excess had t=0.83. Ko & Yang (2024) reach the same result out of sample: the pre-holiday premium now survives only among small firms.

## Why it matters

These rules are invested on only a few days a year: 3.6% of days for pre-holiday and about 14% for turn of the month. Even if one were real, it would add a fraction of a percent a year, while a 1 bp error in costs or a lucky stretch could create or erase it. The bots should not spend research time or rule complexity on one-day calendar tilts in large-cap ETFs. Before testing another one, check the ledger and expect a t-stat below 2.

## Related

- [[Every trading idea is logged before it is tested]]
- [[A rule must survive the try-to-kill-it tests before it trades]]
- [[A small sample cannot tell skill from luck]]
- [[Momentum across asset classes is the long-term bot's edge]]
