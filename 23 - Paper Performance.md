---
type: paper-performance
categories:
  - "[[Bot docs]]"
updated: 2026-12-08
generated: tools/paper_report.py
tags:
  - trading-bot
  - scoreboard
---

# 23 - Paper Performance

Each paper account against its benchmark. Paper money only. Rewritten by `tools/paper_report.py`; the numbers are in `state/paper_report.json`.

> [!warning] Both accounts are in cash by policy. The evidence quarter is not running.
> The evidence quarter runs only while a strategy that passed the evidence bar is trading on paper, from the first trading day after it was switched on (the Founder's decision of 8 Dec 2026).
> Latest record: 8 Dec 2026. Fewer than 60 days of results is too early to call, whatever the numbers say.

## Long-term account against S&P 500 buy-and-hold

**This account is in cash by policy since 4 Dec 2026.** From that day the figures compare cash with the benchmark; they say nothing about a strategy. Shadow trials without orders: core@v1.

Since it started: -8.2% against -4.9%, **3.3 pts behind the benchmark** over 17 days. **Too early to call**: 17 days of results, and a verdict needs about 60.
Counting the $5,747 of fund payouts the paper broker has not credited: -2.4%, **2.4 pts ahead of the benchmark**. Both readings are in the table; the second is the like-for-like one.

Since it started, 12 Nov 2026 to 8 Dec 2026 (17 days):

| | Account | With payouts owed | S&P 500 fund |
|---|---|---|---|
| Return | -8.2% | -2.4% | -4.9% |
| Excess return | -3.3 pts | +2.4 pts | |
| Worst fall | -8.3% | -7.0% | -8.9% |
| Sharpe ratio (yearly) | -4.54 ± 3.93 | -2.12 ± 3.87 | -2.64 |
| Days it beat the benchmark | 8 of 17 | 9 of 17 | |

Since the cash policy began, 4 Dec 2026 to 8 Dec 2026 (2 days):

| | Account | With payouts owed | S&P 500 fund |
|---|---|---|---|
| Return | -0.2% | -0.2% | -1.1% |
| Excess return | +0.9 pts | +0.9 pts | |
| Worst fall | -0.2% | -0.2% | -1.1% |
| Sharpe ratio (yearly) | -12.70 ± 12.90 | -12.82 ± 12.93 | -14.61 |
| Days it beat the benchmark | 2 of 2 | 2 of 2 | |

- **Payouts owed: $5,747.** The paper broker does not credit fund payouts; a real account would. "With payouts owed" adds them from the day the fund's price dropped by the payout, which is the like-for-like comparison with a benchmark that reinvests dividends. The risk rules use the raw figure.
- Benchmark: the SPY fund with dividends reinvested (data/history.csv, adjusted close).
- Trading days with no record: 2026-12-02.

## Day-trading account against half S&P 500, half Nasdaq

**This account is in cash by policy since 4 Dec 2026.** From that day the figures compare cash with the benchmark; they say nothing about a strategy. Shadow trials without orders: orb-pair@v1, skill-pack@v1.

Since it started: -1.7% against -2.7%, **1.0 pts ahead of the benchmark** over 12 days. **Too early to call**: 12 days of results, and a verdict needs about 60.

Since it started, 16 Nov 2026 to 7 Dec 2026 (12 days):

| | Account | Benchmark |
|---|---|---|
| Return | -1.7% | -2.7% |
| Excess return | +1.0 pts | |
| Worst fall | -3.2% | -7.3% |
| Sharpe ratio (yearly) | -4.10 ± 4.66 | -1.32 |
| Days it beat the benchmark | 6 of 12 | |

Since the cash policy began, 4 Dec 2026 to 7 Dec 2026 (1 day):

| | Account | Benchmark |
|---|---|---|
| Return | -0.0% | -1.3% |
| Excess return | +1.3 pts | |
| Worst fall | -0.0% | -1.3% |
| Sharpe ratio (yearly) | n/a | n/a |
| Days it beat the benchmark | 1 of 1 | |

- All closed trades: 21, 11 winners (52%), -$1,701, average -0.03R; by strategy: ORB 19 trades, -$1,955; Skill pack 2 trades, $254.
- Under the current rules (since 30 Nov 2026): 7, 4 winners (57%), $58, average 0.00R; by strategy: ORB 5 trades, -$196; Skill pack 2 trades, $254.
- Cash over the same days would have made about +0.2%. A strategy that is mostly in cash has to beat that first.
- Benchmark: index levels from state/benchmarks.json, no dividends, bought the evening before the account's first day. It holds what the day trader trades, so beating it on return alone is not the test: the comparison that counts is the Sharpe ratio and the worst fall.
- Trading days with no record: 2026-11-27, 2026-12-01.

## What this report cannot tell you

- Paper money only. Nothing here is a forecast or advice.
- The evidence quarter runs only while a strategy that passed the evidence bar is trading on paper, from the first trading day after it was switched on (the Founder's decision of 8 Dec 2026). `19 - Scoreboard.md` still counts the calendar quarter 1 Dec 2026 to 26 Feb 2027, which this decision replaces.
- The policy day is the day of the owner's instruction; an account's own trades into cash can come a trading day later.
- The long-term account is valued at its morning run (about 10:05 New York) and the benchmark at the day's close, so on any single day the two can differ by a few tenths of a point from timing alone.
- The day trader's benchmark is two index levels without dividends, which flatters the account by roughly 0.1 to 0.3 points a quarter.
- Sharpe ratios under 60 days are noise; the figure after the plus-or-minus sign is one standard error.
