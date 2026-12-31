---
type: paper-performance
categories:
  - "[[Bot docs]]"
updated: 2026-12-31
generated: tools/paper_report.py
tags:
  - trading-bot
  - scoreboard
---

# 23 - Paper Performance

Each paper account against its benchmark. Paper money only. Rewritten by `tools/paper_report.py`; the numbers are in `state/paper_report.json`.

> [!warning] **The real-money quarter hasn't started, so it has no dates yet.** It starts with the first paper trade of a strategy that has passed its tests and that you've approved. Then it runs for 63 trading days, about three months.
> Latest records: long-term account 31 Dec 2026, day-trading account 31 Dec 2026. Fewer than 60 days of results is too early to call, whatever the numbers say.

## Long-term account against S&P 500 buy-and-hold

**Trading core@v1 on paper as an experiment since 9 Dec 2026.** It has not passed the evidence bar, so these days do not count towards the real-money quarter.

Since it started, with fund payouts counted: -2.9% against -4.0%, **1.1 pts ahead of the benchmark** over 24 days. **Too early to call**: 24 days of results, and a verdict needs about 60.
The broker's own figure is -8.9%, 4.9 pts behind the benchmark. It leaves out $6,048 of fund payouts that the paper broker has not credited; a real account would have them.

Since it started, 12 Nov 2026 to 31 Dec 2026 (24 days):

| | With payouts counted | Broker's figure | S&P 500 fund |
|---|---|---|---|
| Return | -2.9% | -8.9% | -4.0% |
| Excess return | +1.1 pts | -4.9 pts | |
| Worst fall | -7.0% | -9.2% | -8.9% |
| Sharpe ratio (yearly) | -2.14 ± 3.26 | -4.20 ± 3.30 | -1.81 |
| Days it beat the benchmark | 12 of 24 | 11 of 24 | |

Under the current strategy, 8 Dec 2026 to 31 Dec 2026 (7 days):

| | With payouts counted | Broker's figure | S&P 500 fund |
|---|---|---|---|
| Return | -0.5% | -0.8% | +0.3% |
| Excess return | -0.8 pts | -1.2 pts | |
| Worst fall | -1.1% | -1.2% | -2.1% |
| Sharpe ratio (yearly) | -3.09 ± 6.06 | -4.80 ± 6.14 | +0.69 |
| Days it beat the benchmark | 4 of 7 | 4 of 7 | |

- **Payouts owed: $6,048.** The paper broker does not credit fund payouts; a real account would. "With payouts counted" adds them from the day the fund's price dropped by the payout, which is the like-for-like comparison with a benchmark that reinvests dividends. The risk rules use the raw figure.
- Benchmark: the SPY fund with dividends reinvested (data/history.csv, adjusted close).
- Trading days with no record: 2026-12-02, 2026-12-09, 2026-12-10, 2026-12-11, 2026-12-14, 2026-12-15, 2026-12-16, 2026-12-17, 2026-12-18, 2026-12-21.

## Day-trading account against half S&P 500, half Nasdaq

**Trading orb-pair@v1, learning-lab@v1 on paper as an experiment since 23 Dec 2026.** It has not passed the evidence bar, so these days do not count towards the real-money quarter. Shadow trials without orders: skill-pack@v1.

Since it started: -1.7% against -1.1%, **0.6 pts behind the benchmark** over 23 days. **Too early to call**: 23 days of results, and a verdict needs about 60.

Since it started, 16 Nov 2026 to 31 Dec 2026 (23 days):

| | Account | Benchmark |
|---|---|---|
| Return | -1.7% | -1.1% |
| Excess return | -0.6 pts | |
| Worst fall | -3.2% | -7.3% |
| Sharpe ratio (yearly) | -3.28 ± 3.35 | -0.28 |
| Days it beat the benchmark | 11 of 23 | |

Under the current strategy, 23 Dec 2026 to 31 Dec 2026 (4 days):

| | Account | Benchmark |
|---|---|---|
| Return | -0.0% | -1.9% |
| Excess return | +1.9 pts | |
| Worst fall | -0.2% | -2.3% |
| Sharpe ratio (yearly) | -2.57 ± 7.99 | -12.65 |
| Days it beat the benchmark | 3 of 4 | |

- All closed trades: 23, 13 winners (57%), -$1,464, average 0.00R; by strategy: ORB 21 trades, -$1,718; Skill pack 2 trades, $254.
- Under the current rules (since 30 Nov 2026): 9, 6 winners (67%), $295, average +0.07R; by strategy: ORB 7 trades, $41; Skill pack 2 trades, $254.
- Cash over the same days would have made about +0.4%. A strategy that is mostly in cash has to beat that first.
- Benchmark: index levels from state/benchmarks.json, no dividends, bought the evening before the account's first day. It holds what the day trader trades, so beating it on return alone is not the test: the comparison that counts is the Sharpe ratio and the worst fall.
- Trading days with no record: 2026-11-27, 2026-12-01, 2026-12-15, 2026-12-16, 2026-12-17, 2026-12-18, 2026-12-21, 2026-12-24.

## What this report cannot tell you

- Paper money only. Nothing here is a forecast or advice.
- The real-money quarter starts with the first paper trade of a strategy that passed its tests and that the owner approved (his rule of 14 Dec 2026), and runs 63 trading days.
- The policy day is the day of the owner's instruction; an account's own trades into cash can come a trading day later.
- The long-term account is valued at its morning run (about 10:05 New York) and the benchmark at the day's close, so on any single day the two can differ by a few tenths of a point from timing alone.
- The day trader's benchmark is two index levels without dividends, which flatters the account by roughly 0.1 to 0.3 points a quarter.
- Sharpe ratios under 60 days are noise; the figure after the plus-or-minus sign is one standard error.
