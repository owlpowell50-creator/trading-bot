---
categories:
  - "[[Evergreen]]"
created: 2026-12-03
source: "Research Loop/Index Rebalancing.md (14 Dec 2026); Research desk tests on data/history.csv (SPY adjusted closes 1993-2026): H-024 turn of the month (2026-12-02) and H-037 pre-holiday drift (2026-12-03); Ko & Yang, Critical Finance Review 2024 (https://nowpublishers.com/article/Details/CFR-0111); GitHub strategies check 2026-12-09 (state/gh_strategies/results.json): H-054 option-expiration week, H-055 January Barometer, H-057 lunar cycle; research desk 2026-12-21: H-099 turn of the year; research desk 2026-12-25: H-105 half-month effect (Ariel 1987)"
tags:
  - evergreen
---

# Published calendar effects in SPY are too weak to beat holding it

## Idea

Calendar effects that were published decades ago no longer give SPY a usable edge. On 2 Dec 2026 the desk tested turn of the month as H-024. It survived the kill tests, but the excess over buy-and-hold was weak and shrinking: t=1.89 over 1993-2026 and only t=0.58 in the last 30%. On 3 Dec 2026 the desk tested pre-holiday drift as H-037 and it died. That test covered 303 scheduled pre-holiday days from 1993 to 2026, with costs of 4 bp a round trip. In the first half the close-to-close version earned 3.66 bp per day held against 3.67 bp for buy-and-hold. The open-to-close version lost to buy-and-hold in every period. Over the full history the excess had t=0.83. Ko & Yang (2024) reach the same result out of sample: the pre-holiday premium now survives only among small firms. On 9 Dec 2026 three more published calendar rules from GitHub (QuantConnect's strategy library, written in 2018) were tested on the years after publication, Sep 2018 to Nov 2025, against SPY's 14.3%/yr. All three died. Option-expiration week made 1.0%/yr, down from 4.7%/yr before publication. The January Barometer made 10.2%/yr: its worst fall was 19.8% against SPY's 32.0%, but its Sharpe ratio was no better (0.64 vs 0.66). The lunar cycle on emerging markets lost 1.5%/yr, down from +7.0%/yr before publication. On 14 Dec 2026 two flow-based calendar rules went through the full evidence pipeline and died: month-end pension rebalancing (out of SPY into IEF for the last days of months when stocks beat bonds; Sharpe 0.51 vs SPY 0.54, and at 2x costs 0.35) and the Russell reconstitution run-up (IWM instead of SPY before the June reconstitution; Sharpe 0.55 vs 0.54, deflated Sharpe 0.21). The month-end effect itself is visible (SPY -0.22% on the last day of strong-stock months, t -3.4, 2003-2026), but switching twice a month costs more than it earns. See [[Index Rebalancing]].

On 21 Dec 2026 the desk tested the turn of the year (the "Santa Claus rally") as [[H-099]] and it died. The rule held SPY over the last 5 trading days of December and the first 2 of January. The test covered 33 windows from Dec 1993 to Dec 2025, with costs of 4 bp a round trip.
- **Full period:** 10.9 bp per day held against 4.6 for buy-and-hold, but the excess had t=1.01.
- **Second half (2009-2025):** it lost, 5.4 against 5.9 bp per day.
- **First half:** most of its edge came from one window, Dec 2008 (+8.7% over buy-and-hold).
- **Before 1993 (VFINX, 1980-1992):** it also lost, -3.8 against 5.5 bp per day.

So the best-known December effect is one more published calendar tilt that does not beat holding SPY.

On 25 Dec 2026 the desk tested the half-month effect (Ariel 1987) as [[H-105]] and it died, failing 5 of 6 kill tests. The rule held SPY from the last trading day of a month through the 9th trading day of the next, and T-bills otherwise. The test covered 405 months, Mar 1993 to Nov 2026, at 4 bp a round trip.
- **Full period:** 5.0 bp per day held against 4.7 for buy-and-hold. The excess had t=0.17.
- **First half (1993-2009):** it lost, 2.96 against 3.65 bp per day.
- **Days 4-9:** the days after the turn of the month lost to buy-and-hold in both halves. Whatever there is sits in the turn-of-month days already logged as [[H-024]].
- **2008 and 2022:** the in-window days were worse than the rest of the month.

A longer calendar window is not a stronger one: it mostly adds ordinary days to the few turn-of-month days.

## Why it matters

These rules are invested on only a few days a year: 3.6% of days for pre-holiday and about 14% for turn of the month. Even if one were real, it would add a fraction of a percent a year, while a 1 bp error in costs or a lucky stretch could create or erase it. The bots should not spend research time or rule complexity on one-day calendar tilts in large-cap ETFs. Before testing another one, check the ledger and expect a t-stat below 2.

## Related

- [[Every trading idea is logged before it is tested]]
- [[A rule must survive the try-to-kill-it tests before it trades]]
- [[A small sample cannot tell skill from luck]]
- [[Momentum across asset classes is the long-term bot's edge]]
- [[Strategy code from public repositories must be read before its backtest is trusted]]
