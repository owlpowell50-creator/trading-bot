---
type: scoreboard
categories:
  - "[[Bot docs]]"
updated: 2026-12-14
generated: tools/scoreboard.py
tags:
  - trading-bot
  - scoreboard
---

# 19 - Scoreboard

<!-- old-page warning, written by tools/front_page.py -->
> [!warning] Out of date. Last written 14 Dec 2026, so the numbers below are old.
> Today's numbers are in [[00 - Start Here]].

Is each bot doing what its research said it would, and is it ready for real money? Rewritten after every trading day.

## Day trader (rules since 30 Nov 2026)

> [!info] Too early: 7 trades under the current rules; a verdict needs 30+, a firm one about 250

- Trades: 7 (4 winners), average -0.0029R, total -0.02R, $58
- Honest expectation: **+0.027R a trade**. The backtest showed +0.084R, but it was the best of 54 variants; about +0.056R of that is what choosing the best of that many would show by luck. Chance the edge is real: 87%.
- About 250 trades are needed to spot a rule clearly worse than its backtest, and about 7,186 to prove the edge exists at the honest expectation (about 33 years at ~217 trades a year): the day trader can be watched for damage, not proven.

## Long-term bot

- Since 2026-11-12: **-2.5%** with fund payouts counted (to 2026-12-08), worst fall -7.0%; S&P 500 -4.4%, Nasdaq -5.3%, Dow -3.0%
- The broker's own figure is -8.2%, worst fall -8.3%. It leaves out $5,747 of fund payouts (`state/distributions.json`): Alpaca's paper accounts do not pay dividends; a real account would. Risk limits and the old checklist below use this lower figure.

## Real trading costs

- costs 3.17 bp a round trip: above the 2 bp assumed but within the double-cost test (from the day trader's fills; `tools/costs.py`)

## Both bots together

- Combined equity $190,079, -3.7% from the combined peak (limit -10%). Long-term bot in US stocks: 0%.

## Real money

**The real-money quarter hasn't started, so it has no dates yet.** It starts with the first paper trade of a strategy that has passed its tests and that you've approved. Then it runs for 63 trading days, about three months.

The checks that decide it: [[00 - Go-Live Check]]

## Old checklist (retired 14 Dec 2026, kept as a record)

It counted a fixed quarter from a date on the calendar. You replaced that rule on 14 Dec 2026, so nothing here decides anything.

- ⏳ A full quarter of paper trading: 2026-12-01 to 2027-02-26; review on 2027-03-01; 9 trading days so far
- ❌ Both bots ran every trading day (2 missed days at most): day trader missed 1 (2026-12-01); long-term bot missed 4 (2026-12-02, 2026-12-09, 2026-12-10, 2026-12-11)
- ⏳ Kill switch never tripped: never tripped
- ⏳ Day trader not worse than its backtest: too early: 7 trades under the current rules; a verdict needs 30+, a firm one about 250
- ⏳ Day trader made money over the quarter, after costs: 5 trades, +2.0R
- ⏳ Real trading costs within the double-cost test (4 bp a round trip): measured 3.17 bp
- ⏳ Long-term bot's worst fall inside its backtest's worst (-17.6%): worst fall so far -8.3%
- ⏳ Both bots together never 10% below their combined peak: now -3.7% from the combined peak

Passing means 'safe to try small', not 'proven': a quarter is about 55 day trades, far short of the thousands needed to prove the edge. The owner decides; no agent ever switches on real money.

Related: [[A small sample cannot tell skill from luck]] · [[A rule picked from many tests will do worse live]] · [[PLAYBOOK]]
