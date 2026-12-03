---
type: scoreboard
categories:
  - "[[Bot docs]]"
updated: 2026-12-03
generated: tools/scoreboard.py
tags:
  - trading-bot
  - scoreboard
---

# 19 - Scoreboard

Is each bot doing what its research said it would, and is it ready for real money? Rewritten after every trading day.

## Day trader (rules since 30 Nov 2026)

> [!info] Too early: 4 trades under the current rules; a verdict needs 30+, a firm one about 250

- Trades: 4 (2 winners), average 0.16R, total +0.64R, $316
- Honest expectation: **+0.027R a trade**. The backtest showed +0.084R, but it was the best of 57 variants; about +0.057R of that is what choosing the best of that many would show by luck. Chance the edge is real: 87%.
- About 250 trades are needed to spot a rule clearly worse than its backtest, and about 7,358 to prove the edge exists at the honest expectation (about 34 years at ~217 trades a year): the day trader can be watched for damage, not proven.

## Long-term bot

- Since 2026-11-12: -8.3% (to 2026-12-03), worst fall -8.3%; S&P 500 -2.5%, Nasdaq -2.4%, Dow -2.2%

## Real trading costs

- costs 2.05 bp a round trip: above the 2 bp assumed but within the double-cost test (from the day trader's fills; `tools/costs.py`)

## Both bots together

- Combined equity $190,275, -3.6% from the combined peak (limit -10%). Long-term bot in US stocks: 0%.

## Go-live gate (quarter 2026-12-01 to 2027-02-26, review 2027-03-01)

**On track so far; the decision waits for the full quarter.**

- ⏳ A full quarter of paper trading: 2026-12-01 to 2027-02-26; review on 2027-03-01; 2 trading days so far
- ⏳ Both bots ran every trading day (2 missed days at most): day trader missed 1 (2026-12-01); long-term bot missed 1 (2026-12-02)
- ⏳ Kill switch never tripped: never tripped
- ⏳ Day trader not worse than its backtest: too early: 4 trades under the current rules; a verdict needs 30+, a firm one about 250
- ⏳ Day trader made money over the quarter, after costs: 2 trades, +2.7R
- ⏳ Real trading costs within the double-cost test (4 bp a round trip): measured 2.05 bp
- ⏳ Long-term bot's worst fall inside its backtest's worst (-17.6%): worst fall so far -8.3%
- ⏳ Both bots together never 10% below their combined peak: now -3.6% from the combined peak

Passing means 'safe to try small', not 'proven': a quarter is about 55 day trades, far short of the thousands needed to prove the edge. The owner decides; no agent ever switches on real money.

Related: [[A small sample cannot tell skill from luck]] · [[A rule picked from many tests will do worse live]] · [[PLAYBOOK]]
