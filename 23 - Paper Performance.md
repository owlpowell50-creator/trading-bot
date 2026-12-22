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

<!-- old-page warning, written by tools/front_page.py -->
> [!warning] Out of date. Last written 8 Dec 2026, so the numbers below are old.
> Today's numbers are in [[00 - Start Here]].

Each paper account against its benchmark. Paper money only. Rewritten by `tools/paper_report.py`; the numbers are in `state/paper_report.json`.

> [!warning] **The real-money quarter hasn't started, so it has no dates yet.** It starts with the first paper trade of a strategy that has passed its tests and that you've approved. Then it runs for 63 trading days, about three months.
> Latest records: long-term account 8 Dec 2026, day-trading account 14 Dec 2026. Fewer than 60 days of results is too early to call, whatever the numbers say.

## Long-term account against S&P 500 buy-and-hold

**Trading core@v1 on paper as an experiment since 9 Dec 2026.** It has not passed the evidence bar, so these days do not count towards the real-money quarter.

Since it started, with fund payouts counted: -2.4% against -4.3%, **1.9 pts ahead of the benchmark** over 17 days. **Too early to call**: 17 days of results, and a verdict needs about 60.
The broker's own figure is -8.2%, 3.9 pts behind the benchmark. It leaves out $5,747 of fund payouts that the paper broker has not credited; a real account would have them.

Since it started, 12 Nov 2026 to 8 Dec 2026 (17 days):

| | With payouts counted | Broker's figure | S&P 500 fund |
|---|---|---|---|
| Return | -2.4% | -8.2% | -4.3% |
| Excess return | +1.9 pts | -3.9 pts | |
| Worst fall | -7.0% | -8.3% | -8.9% |
| Sharpe ratio (yearly) | -2.12 ± 3.87 | -4.54 ± 3.93 | -2.33 |
| Days it beat the benchmark | 8 of 17 | 7 of 17 | |

- **Payouts owed: $5,747.** The paper broker does not credit fund payouts; a real account would. "With payouts counted" adds them from the day the fund's price dropped by the payout, which is the like-for-like comparison with a benchmark that reinvests dividends. The risk rules use the raw figure.
- Benchmark: the SPY fund with dividends reinvested (data/history.csv, adjusted close).
- Trading days with no record: 2026-12-02.

## Day-trading account against half S&P 500, half Nasdaq

**Trading orb-pair@v1 on paper as an experiment since 22 Dec 2026.** It has not passed the evidence bar, so these days do not count towards the real-money quarter. Shadow trials without orders: skill-pack@v1.

Since it started: -1.7% against -5.1%, **3.4 pts ahead of the benchmark** over 17 days. **Too early to call**: 17 days of results, and a verdict needs about 60.

Since it started, 16 Nov 2026 to 14 Dec 2026 (17 days):

| | Account | Benchmark |
|---|---|---|
| Return | -1.7% | -5.1% |
| Excess return | +3.4 pts | |
| Worst fall | -3.2% | -7.3% |
| Sharpe ratio (yearly) | -3.61 ± 3.90 | -2.11 |
| Days it beat the benchmark | 8 of 17 | |

- All closed trades: 21, 11 winners (52%), -$1,701, average -0.03R; by strategy: ORB 19 trades, -$1,955; Skill pack 2 trades, $254.
- Under the current rules (since 30 Nov 2026): 7, 4 winners (57%), $58, average 0.00R; by strategy: ORB 5 trades, -$196; Skill pack 2 trades, $254.
- Cash over the same days would have made about +0.3%. A strategy that is mostly in cash has to beat that first.
- Benchmark: index levels from state/benchmarks.json, no dividends, bought the evening before the account's first day. It holds what the day trader trades, so beating it on return alone is not the test: the comparison that counts is the Sharpe ratio and the worst fall.
- Trading days with no record: 2026-11-27, 2026-12-01.

## What this report cannot tell you

- Paper money only. Nothing here is a forecast or advice.
- The real-money quarter starts with the first paper trade of a strategy that passed its tests and that the owner approved (his rule of 14 Dec 2026), and runs 63 trading days.
- The policy day is the day of the owner's instruction; an account's own trades into cash can come a trading day later.
- The long-term account is valued at its morning run (about 10:05 New York) and the benchmark at the day's close, so on any single day the two can differ by a few tenths of a point from timing alone.
- The day trader's benchmark is two index levels without dividends, which flatters the account by roughly 0.1 to 0.3 points a quarter.
- Sharpe ratios under 60 days are noise; the figure after the plus-or-minus sign is one standard error.
