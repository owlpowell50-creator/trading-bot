---
type: paper-performance
categories:
  - "[[Bot docs]]"
updated: 2026-12-29
generated: tools/paper_report.py
tags:
  - trading-bot
  - scoreboard
---

# 23 - Paper Performance

Each paper account against its benchmark. Paper money only. Rewritten by `tools/paper_report.py`; the numbers are in `state/paper_report.json`.

> [!warning] **The real-money quarter hasn't started, so it has no dates yet.** It starts with the first paper trade of a strategy that has passed its tests and that you've approved. Then it runs for 63 trading days, about three months.
> Latest records: long-term account 29 Dec 2026, day-trading account 29 Dec 2026. Fewer than 60 days of results is too early to call, whatever the numbers say.

## Long-term account against S&P 500 buy-and-hold

**Trading core@v1 on paper as an experiment since 9 Dec 2026.** It has not passed the evidence bar, so these days do not count towards the real-money quarter.

Since it started, with fund payouts counted: -2.3% against -2.3%, **0.1 pts behind the benchmark** over 22 days. **Too early to call**: 22 days of results, and a verdict needs about 60.
The broker's own figure is -8.4%, 6.1 pts behind the benchmark. It leaves out $6,048 of fund payouts that the paper broker has not credited; a real account would have them.

Since it started, 12 Nov 2026 to 29 Dec 2026 (22 days):

| | With payouts counted | Broker's figure | S&P 500 fund |
|---|---|---|---|
| Return | -2.3% | -8.4% | -2.3% |
| Excess return | -0.1 pts | -6.1 pts | |
| Worst fall | -7.0% | -8.6% | -8.9% |
| Sharpe ratio (yearly) | -1.83 ± 3.40 | -4.10 ± 3.44 | -1.08 |
| Days it beat the benchmark | 10 of 22 | 8 of 22 | |

Under the current strategy, 8 Dec 2026 to 29 Dec 2026 (5 days):

| | With payouts counted | Broker's figure | S&P 500 fund |
|---|---|---|---|
| Return | +0.1% | -0.2% | +2.1% |
| Excess return | -2.0 pts | -2.3 pts | |
| Worst fall | -0.3% | -0.4% | -0.4% |
| Sharpe ratio (yearly) | +0.35 ± 7.10 | -2.64 ± 7.15 | +11.57 |
| Days it beat the benchmark | 2 of 5 | 1 of 5 | |

- **Payouts owed: $6,048.** The paper broker does not credit fund payouts; a real account would. "With payouts counted" adds them from the day the fund's price dropped by the payout, which is the like-for-like comparison with a benchmark that reinvests dividends. The risk rules use the raw figure.
- Benchmark: the SPY fund with dividends reinvested (data/history.csv, adjusted close).
- Trading days with no record: 2026-12-02, 2026-12-09, 2026-12-10, 2026-12-11, 2026-12-14, 2026-12-15, 2026-12-16, 2026-12-17, 2026-12-18, 2026-12-21.

## Day-trading account against half S&P 500, half Nasdaq

**Trading orb-pair@v1, learning-lab@v1 on paper as an experiment since 23 Dec 2026.** It has not passed the evidence bar, so these days do not count towards the real-money quarter. Shadow trials without orders: skill-pack@v1.

Since it started: -1.6% against +0.7%, **2.3 pts behind the benchmark** over 21 days. **Too early to call**: 21 days of results, and a verdict needs about 60.

Since it started, 16 Nov 2026 to 29 Dec 2026 (21 days):

| | Account | Benchmark |
|---|---|---|
| Return | -1.6% | +0.7% |
| Excess return | -2.3 pts | |
| Worst fall | -3.2% | -7.3% |
| Sharpe ratio (yearly) | -3.13 ± 3.50 | +0.29 |
| Days it beat the benchmark | 9 of 21 | |

Under the current strategy, 23 Dec 2026 to 29 Dec 2026 (2 days):

| | Account | Benchmark |
|---|---|---|
| Return | +0.1% | -0.1% |
| Excess return | +0.2 pts | |
| Worst fall | -0.1% | -0.5% |
| Sharpe ratio (yearly) | +4.16 ± 11.42 | -1.63 |
| Days it beat the benchmark | 1 of 2 | |

- All closed trades: 23, 13 winners (57%), -$1,464, average 0.00R; by strategy: ORB 21 trades, -$1,718; Skill pack 2 trades, $254.
- Under the current rules (since 30 Nov 2026): 9, 6 winners (67%), $295, average +0.07R; by strategy: ORB 7 trades, $41; Skill pack 2 trades, $254.
- Cash over the same days would have made about +0.3%. A strategy that is mostly in cash has to beat that first.
- Benchmark: index levels from state/benchmarks.json, no dividends, bought the evening before the account's first day. It holds what the day trader trades, so beating it on return alone is not the test: the comparison that counts is the Sharpe ratio and the worst fall.
- Trading days with no record: 2026-11-27, 2026-12-01, 2026-12-15, 2026-12-16, 2026-12-17, 2026-12-18, 2026-12-21, 2026-12-24.

## What this report cannot tell you

- Paper money only. Nothing here is a forecast or advice.
- The real-money quarter starts with the first paper trade of a strategy that passed its tests and that the owner approved (his rule of 14 Dec 2026), and runs 63 trading days.
- The policy day is the day of the owner's instruction; an account's own trades into cash can come a trading day later.
- The long-term account is valued at its morning run (about 10:05 New York) and the benchmark at the day's close, so on any single day the two can differ by a few tenths of a point from timing alone.
- The day trader's benchmark is two index levels without dividends, which flatters the account by roughly 0.1 to 0.3 points a quarter.
- Sharpe ratios under 60 days are noise; the figure after the plus-or-minus sign is one standard error.
