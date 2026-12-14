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

Is each bot doing what its research said it would, and is it ready for real money? Rewritten after every trading day.

## Day trader (rules since 30 Nov 2026)

> [!info] Too early: 7 trades under the current rules; a verdict needs 30+, a firm one about 250

- Trades: 7 (4 winners), average -0.0029R, total -0.02R, $58
- Honest expectation: **+0.027R a trade**. The backtest showed +0.084R, but it was the best of 54 variants; about +0.056R of that is what choosing the best of that many would show by luck. Chance the edge is real: 87%.
- About 250 trades are needed to spot a rule clearly worse than its backtest, and about 7,186 to prove the edge exists at the honest expectation (about 33 years at ~217 trades a year): the day trader can be watched for damage, not proven.

## Long-term bot

- Since 2026-11-12: -8.2% (to 2026-12-08), worst fall -8.3%; S&P 500 -4.4%, Nasdaq -5.3%, Dow -3.0%
- With the fund payouts the paper broker never credits ($5,747 owed, `state/distributions.json`): -2.5%, worst fall -7.0%. Alpaca's paper accounts do not pay dividends; a real account would. Risk limits and the gate below use the broker's own figure.

## Real trading costs

- costs 3.17 bp a round trip: above the 2 bp assumed but within the double-cost test (from the day trader's fills; `tools/costs.py`)

## Both bots together

- Combined equity $190,079, -3.7% from the combined peak (limit -10%). Long-term bot in US stocks: 0%.

## Go-live gate (quarter 2026-12-01 to 2027-02-26, review 2027-03-01)

> [!warning] Replaced on 14 Dec 2026 by the owner's rule: the quarter clock starts only when an approved strategy begins paper trading. The real-money decision follows [[00 - Go-Live Check]]; the fixed quarter below is kept for the record.

**Not ready: see the conditions not met.**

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
