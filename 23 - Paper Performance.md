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

> [!info] Day 6 of 60 in the paper quarter (1 Dec 2026 to 26 Feb 2027; review on 1 Mar 2027)
> Latest record: 8 Dec 2026. Fewer than 60 days of results is too early to call, whatever the numbers say.

## Long-term account against S&P 500 buy-and-hold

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

This quarter, 30 Nov 2026 to 8 Dec 2026 (5 days):

| | Account | With payouts owed | S&P 500 fund |
|---|---|---|---|
| Return | -4.6% | +1.4% | -1.7% |
| Excess return | -2.9 pts | +3.1 pts | |
| Worst fall | -5.6% | -0.2% | -2.5% |
| Sharpe ratio (yearly) | -5.52 ± 7.31 | +9.17 ± 7.67 | -6.28 |
| Days it beat the benchmark | 4 of 5 | 5 of 5 | |

- **Payouts owed: $5,747.** The paper broker does not credit fund payouts; a real account would. "With payouts owed" adds them from the day the fund's price dropped by the payout, which is the like-for-like comparison with a benchmark that reinvests dividends. The risk rules use the raw figure.
- Benchmark: the SPY fund with dividends reinvested (data/history.csv, adjusted close).
- Trading days with no record: 2026-12-02.

## Day-trading account against half S&P 500, half Nasdaq

Since it started: -1.7% against -2.7%, **1.0 pts ahead of the benchmark** over 12 days. **Too early to call**: 12 days of results, and a verdict needs about 60.

Since it started, 16 Nov 2026 to 7 Dec 2026 (12 days):

| | Account | Benchmark |
|---|---|---|
| Return | -1.7% | -2.7% |
| Excess return | +1.0 pts | |
| Worst fall | -3.2% | -7.3% |
| Sharpe ratio (yearly) | -4.10 ± 4.66 | -1.32 |
| Days it beat the benchmark | 6 of 12 | |

This quarter, 30 Nov 2026 to 7 Dec 2026 (4 days):

| | Account | Benchmark |
|---|---|---|
| Return | +0.8% | -2.2% |
| Excess return | +3.0 pts | |
| Worst fall | -0.3% | -3.2% |
| Sharpe ratio (yearly) | +5.00 ± 8.13 | -6.98 |
| Days it beat the benchmark | 3 of 4 | |

- All closed trades: 21, 11 winners (52%), -$1,701, average -0.03R; by strategy: ORB 19 trades, -$1,955; Skill pack 2 trades, $254.
- Under the current rules (since 30 Nov 2026): 7, 4 winners (57%), $58, average 0.00R; by strategy: ORB 5 trades, -$196; Skill pack 2 trades, $254.
- Cash over the same days would have made about +0.2%. A strategy that is mostly in cash has to beat that first.
- Benchmark: index levels from state/benchmarks.json, no dividends, bought the evening before the account's first day. It holds what the day trader trades, so beating it on return alone is not the test: the comparison that counts is the Sharpe ratio and the worst fall.
- Trading days with no record: 2026-11-27, 2026-12-01.

## What this report cannot tell you

- Paper money only. Nothing here is a forecast or advice.
- The long-term account is valued at its morning run (about 10:05 New York) and the benchmark at the day's close, so on any single day the two can differ by a few tenths of a point from timing alone.
- The day trader's benchmark is two index levels without dividends, which flatters the account by roughly 0.1 to 0.3 points a quarter.
- Sharpe ratios under 60 days are noise; the figure after the plus-or-minus sign is one standard error.
