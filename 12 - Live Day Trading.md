---
type: live-day-trading
department: trading
department_color: "#22C55E"
cssclasses:
  - dept-trading
generated: trading-bot
updated: 2026-12-23
tags:
  - type/live-day-trading
  - department/trading
  - trading-bot
  - day-trading
  - alpaca
---

# 12 - Live Day Trading

<!-- old-page warning, written by tools/front_page.py -->
> [!warning] Out of date. Last written 23 Dec 2026, so the numbers below are old.
> Today's numbers are in [[00 - Start Here]].

> [!success] Real orders in a separate Alpaca paper account
> One strategy sends orders: the Opening Range Breakout rules from [[11 - Day Trading Simulator]] on SPY and QQQ, under the owner's paper exception OX-0001 ([[Approval List]]): it has **not** passed the evidence tests. The skill pack ([[14 - Skill Pack Day Trader]]) only logs what it would have done. Real bracket orders, practice money. Risk: **$500 per trade (a second same-direction SPY/QQQ trade gets half), $5,000 a day** (losses so far + what open trades could lose at their stops). Flat every day by 15:55 New York (checked, with an alert if anything is left open). Every entry also passes the locked risk guard and the Financial Brain 46.0 risk officer first (`bot/cro_gate.py`), which refuse it during a stop, on stale data or past the size limits; the officer's decisions are in `state/fb46/gate_day-trader.jsonl`.

**Entry rule (since 27 Nov 2026):** trade only when SPY **and** QQQ have both broken out of their 09:30-09:45 range the same way, and only in the direction of each one's 20-day trend. Target: 3x the opening range (stop: the far side of it). It was picked as the best of 57 variants on 2016-2026, so that history flatters it: allowing for the search it is worth about +0.027R a trade, its 2016-2020 half was flat, and Financial Brain 40.0's independent risk review failed it on 3 of 11 checks ([[19 - Scoreboard]], [[Strategy Audit (Financial Brain 40.0)]]).

## Account

| | |
|---|---|
| Started | 2026-11-17 with $100,000.00 |
| **Equity** | **$98,281.36** (-1.72%, -1,718.64) |
| Trades | 21 (11 winners), -1,700.87 in the ledger below |
| Average R | -0.03 |
| Checked against the broker | the ledger equals the broker's 121 fills since 2026-11-17 (`tools/daytrade_reconcile.py`); the account is -17.77 away from the closed trades: charges, not trades |
| Corrected | 2026-11-18 SPY short: exit 727.64 -> 717.21, P&L +35.10 -> +316.75 (fixed 2026-12-05: the exit fill had been matched to another trade) |

## One-month trial

| | |
|---|---|
| Trial | 2026-11-17 → 2026-12-17 (day 30 of 30) |
| Result so far | -1.72% |
| Expectation | see [[13 - Day Trading Month Simulation]] — the same rules on the previous month of real data |

## Ledger

| Date | Strategy | Sym | Dir | Qty | Entry (UTC) | Exit (UTC) | P&L $ | R |
|---|---|---|---|---|---|---|---|---|
| 2026-12-04 | Skill pack | COST | LONG | 88 | 1113.80 (15:15) | 1108.45 (16:52) | -470.80 | -1.18 |
| 2026-12-04 | ORB | SPY | SHORT | 94 | 730.64 (14:50) | 728.81 (20:55) | +171.86 | +0.35 |
| 2026-12-04 | ORB | QQQ | SHORT | 35 | 656.42 (14:50) | 655.24 (20:55) | +41.25 | +0.17 |
| 2026-12-03 | ORB | QQQ | LONG | 106 | 668.29 (15:00) | 671.65 (20:56) | +355.74 | +0.72 |
| 2026-12-03 | Skill pack | V | LONG | 228 | 427.13 (14:50) | 430.31 (16:17) | +725.04 | +1.98 |
| 2026-11-30 | ORB | QQQ | SHORT | 60 | 653.92 (15:15) | 658.28 (16:17) | -261.62 | -1.05 |
| 2026-11-30 | ORB | SPY | SHORT | 143 | 729.91 (15:15) | 733.43 (16:19) | -503.26 | -1.01 |
| 2026-11-25 | ORB | QQQ | LONG | 25 | 617.73 (15:00) | 632.00 (18:46) | +356.69 | +1.48 |
| 2026-11-25 | ORB | SPY | LONG | 66 | 703.19 (15:00) | 714.55 (18:20) | +750.21 | +1.50 |
| 2026-11-24 | ORB | QQQ | LONG | 39 | 642.39 (15:00) | 635.73 (15:25) | -259.60 | -1.04 |
| 2026-11-24 | ORB | SPY | LONG | 84 | 718.91 (14:50) | 697.75 (25 Nov 14:42, held overnight) | -1,777.44 | -3.60 |
| 2026-11-23 | ORB | QQQ | LONG | 35 | 656.79 (15:25) | 637.36 (24 Nov 14:37, held overnight) | -680.14 | -1.38 |
| 2026-11-23 | ORB | SPY | LONG | 39 | 726.68 (15:25) | 713.53 (24 Nov 14:37, held overnight) | -512.86 | -1.04 |
| 2026-11-20 | ORB | SPY | LONG | 28 | 715.49 (14:55) | 711.86 (15:19) | -101.50 | -1.03 |
| 2026-11-20 | ORB | QQQ | LONG | 31 | 640.17 (14:55) | 633.93 (15:18) | -193.36 | -1.07 |
| 2026-11-19 | ORB | QQQ | SHORT | 29 | 667.58 (15:15) | 661.69 (15:31) | +170.73 | +0.93 |
| 2026-11-19 | ORB | SPY | SHORT | 27 | 733.67 (15:15) | 727.64 (15:36) | +162.81 | +1.07 |
| 2026-11-18 | ORB | QQQ | SHORT | 30 | 654.44 (16:40) | 662.01 (17:29) | -226.97 | -0.96 |
| 2026-11-18 | ORB | SPY | SHORT | 27 | 728.94 (14:50) | 717.21 (19 Nov 20:55, held overnight) | +316.75 | +2.22 |
| 2026-11-17 | ORB | QQQ | SHORT | 30 | 658.73 (15:10) | 653.93 (15:40) | +144.03 | +1.16 |
| 2026-11-17 | ORB | SPY | SHORT | 27 | 736.78 (15:10) | 733.39 (15:40) | +91.57 | +1.20 |

## By strategy

| Strategy | Trades | Winners | P&L $ | Avg R |
|---|---|---|---|---|
| ORB | 19 | 10 | -1,955.11 | -0.07 |
| Skill pack | 2 | 1 | +254.24 | +0.40 |

## Skill pack decisions

Every breakout the scanner found and what the pipeline decided. Source: [day-trader-skill](https://github.com/Jakeschincariol/day-trader-skill) (MIT), vendored in the repo.

| Date | Sym | Breakout | Stop / target | Time machine | Decision |
|---|---|---|---|---|---|
| 2026-12-23 | LLY | 10:35 AM @ 1332.24 | 1327.89 / 1340.94 | target 28% / stop 72%, avg R -0.17 | skipped: time machine: leans toward the stop |
| 2026-12-23 | XOM | 10:35 AM @ 158.91 | 158.11 / 160.51 | target 14% / stop 68%, avg R -0.31 | skipped: time machine: strongly toward the stop |
| 2026-12-23 | DIS | 10:30 AM @ 134.66 | 133.93 / 136.12 | target 30% / stop 45%, avg R +0.28 | **bought 684** (risk $499) |
| 2026-12-23 | CAT | 10:05 AM @ 576.63 | 573.28 / 583.33 | target 23% / stop 76%, avg R -0.29 | skipped: time machine: leans toward the stop |
| 2026-12-23 | MA | 10:05 AM @ 673.75 | 672.49 / 676.27 | target 33% / stop 67%, avg R -0.01 | skipped: time machine: close to break-even |
| 2026-12-23 | V | 10:05 AM @ 441.73 | 440.97 / 443.25 | target 36% / stop 64%, avg R +0.07 | skipped: time machine: close to break-even |
| 2026-12-23 | PLTR | 10:00 AM @ 207.47 | 205.26 / 211.89 | target 24% / stop 67%, avg R -0.14 | skipped: time machine: leans toward the stop |
| 2026-12-23 | COST | 10:00 AM @ 1051.58 | 1050.22 / 1054.3 | target 38% / stop 62%, avg R +0.15 | skipped: time machine: close to break-even |
| 2026-12-23 | NFLX | 10:00 AM @ 64.07 | 63.76 / 64.69 | target 23% / stop 75%, avg R -0.28 | skipped: time machine: leans toward the stop |
| 2026-12-23 | UNH | 9:55 AM @ 349.11 | 345.95 / 355.43 | — | skipped: news: earnings (Raymond James Analysts Comment on UnitedHealth Group Guidance) |
| 2026-12-23 | QCOM | 9:50 AM @ 164.25 | 162.3 / 168.15 | target 22% / stop 72%, avg R -0.25 | skipped: time machine: leans toward the stop |
| 2026-12-23 | MU | 9:50 AM @ 776.28 | 764.51 / 799.82 | target 25% / stop 68%, avg R -0.14 | skipped: time machine: leans toward the stop |
| 2026-12-23 | INTC | 9:50 AM @ 56.66 | 55.78 / 58.42 | target 25% / stop 67%, avg R -0.13 | skipped: time machine: leans toward the stop |
| 2026-12-23 | ORCL | 9:50 AM @ 118.29 | 117.0 / 120.87 | — | skipped: news: earnings (DZ Bank Adjusts Price Target on Oracle to $234 From $225) |
| 2026-12-23 | AVGO | 9:50 AM @ 395.87 | 390.03 / 407.55 | target 17% / stop 63%, avg R -0.20 | skipped: time machine: leans toward the stop |
| 2026-12-22 | JPM | 10:40 AM @ 306.85 | 305.93 / 308.69 | target 33% / stop 66%, avg R +0.01 | skipped: time machine: close to break-even |
| 2026-12-22 | PLTR | 10:30 AM @ 206.18 | 204.46 / 209.62 | target 32% / stop 64%, avg R +0.01 | skipped: time machine: close to break-even |
| 2026-12-22 | META | 10:30 AM @ 731.17 | 727.86 / 737.79 | target 36% / stop 64%, avg R +0.07 | skipped: time machine: close to break-even |
| 2026-12-22 | CAT | 10:25 AM @ 572.34 | 568.51 / 580.0 | target 28% / stop 66%, avg R -0.07 | skipped: time machine: close to break-even |
| 2026-12-22 | BA | 10:20 AM @ 161.3 | 160.7 / 162.5 | target 30% / stop 70%, avg R -0.10 | skipped: time machine: close to break-even |
| 2026-12-22 | UBER | 10:20 AM @ 61.12 | 60.7 / 61.96 | target 23% / stop 66%, avg R -0.16 | skipped: time machine: leans toward the stop |
| 2026-12-22 | MU | 10:20 AM @ 771.67 | 759.42 / 796.17 | target 23% / stop 62%, avg R -0.10 | skipped: time machine: leans toward the stop |
| 2026-12-22 | ORCL | 10:20 AM @ 117.95 | 117.22 / 119.41 | target 25% / stop 75%, avg R -0.26 | skipped: time machine: leans toward the stop |
| 2026-12-22 | TSLA | 10:20 AM @ 390.99 | 386.15 / 400.67 | target 14% / stop 49%, avg R -0.06 | skipped: time machine: leans toward the stop |
| 2026-12-22 | GOOGL | 10:20 AM @ 288.87 | 287.58 / 291.45 | target 27% / stop 72%, avg R -0.18 | skipped: time machine: leans toward the stop |
| 2026-12-22 | AMZN | 10:20 AM @ 271.68 | 270.72 / 273.6 | target 28% / stop 72%, avg R -0.16 | skipped: time machine: leans toward the stop |
| 2026-12-22 | MA | 9:55 AM @ 668.3 | — | — | skipped: breakout at 9:55 AM already passed |
| 2026-12-22 | V | 10:15 AM @ 439.12 | 437.16 / 443.04 | target 25% / stop 52%, avg R +0.07 | skipped: time machine: close to break-even |
| 2026-12-22 | XOM | 10:10 AM @ 158.94 | — | — | skipped: breakout at 10:10 AM already passed |
| 2026-12-22 | NVDA | 10:00 AM @ 136.36 | — | — | skipped: breakout at 10:00 AM already passed |
| 2026-12-22 | MSFT | 10:15 AM @ 460.91 | 458.76 / 465.21 | target 24% / stop 74%, avg R -0.24 | skipped: time machine: leans toward the stop |
| 2026-12-14 | V | 10:20 AM @ 431.43 | 430.16 / 433.97 | target 35% / stop 62%, avg R +0.09 | skipped: time machine: close to break-even |
| 2026-12-14 | CAT | 10:10 AM @ 542.64 | 535.21 / 557.5 | target 7% / stop 46%, avg R -0.13 | skipped: time machine: strongly toward the stop |
| 2026-12-14 | UNH | 9:55 AM @ 343.06 | 341.33 / 346.52 | target 30% / stop 69%, avg R -0.07 | skipped: time machine: close to break-even |
| 2026-12-14 | QCOM | 9:50 AM @ 155.32 | 154.02 / 157.92 | target 26% / stop 74%, avg R -0.22 | skipped: time machine: leans toward the stop |
| 2026-12-14 | MU | 9:50 AM @ 798.15 | 779.94 / 834.57 | target 14% / stop 54%, avg R -0.12 | skipped: time machine: leans toward the stop |
| 2026-12-14 | INTC | 9:50 AM @ 55.22 | 54.39 / 56.88 | target 27% / stop 65%, avg R -0.07 | skipped: time machine: close to break-even |
| 2026-12-14 | CRM | 9:50 AM @ 168.44 | 166.62 / 172.08 | target 17% / stop 64%, avg R -0.22 | skipped: time machine: leans toward the stop |
| 2026-12-14 | MA | 9:50 AM @ 663.07 | 661.31 / 666.59 | target 32% / stop 67%, avg R -0.03 | skipped: time machine: close to break-even |
| 2026-12-14 | AMD | 9:50 AM @ 432.66 | 423.26 / 451.46 | target 17% / stop 57%, avg R -0.11 | skipped: time machine: leans toward the stop |

## Daily reviews

[[Day Trade Review 2026-12-23|2026-12-23]] · [[Day Trade Review 2026-12-22|2026-12-22]] · [[Day Trade Review 2026-12-14|2026-12-14]] · [[Day Trade Review 2026-12-11|2026-12-11]] · [[Day Trade Review 2026-12-10|2026-12-10]] · [[Day Trade Review 2026-12-09|2026-12-09]] · [[Day Trade Review 2026-12-08|2026-12-08]] · [[Day Trade Review 2026-12-07|2026-12-07]] · [[Day Trade Review 2026-12-04|2026-12-04]] · [[Day Trade Review 2026-12-03|2026-12-03]] · [[Day Trade Review 2026-12-02|2026-12-02]] · [[Day Trade Review 2026-11-30|2026-11-30]] · [[Day Trade Review 2026-11-25|2026-11-25]] · [[Day Trade Review 2026-11-24|2026-11-24]] · [[Day Trade Review 2026-11-23|2026-11-23]] · [[Day Trade Review 2026-11-20|2026-11-20]] · [[Day Trade Review 2026-11-19|2026-11-19]] · [[Day Trade Review 2026-11-18|2026-11-18]] · [[Day Trade Review 2026-11-17|2026-11-17]]

Compare with the rule-based replay: [[11 - Day Trading Simulator#Scorecard]] · back to [[00 - Bot Dashboard]]
