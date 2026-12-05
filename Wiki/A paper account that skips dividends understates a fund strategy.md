---
categories:
  - "[[Evergreen]]"
created: 2026-12-03
source: "state/reality/nav_long-term.json (5 Dec 2026); Alpaca paper-trading docs (https://docs.alpaca.markets/us/v1.1/docs/paper-trading: the paper account does not simulate dividends), state/alpaca_snapshot.json (PDBC 1,280.76 shares), the revert of the 3 Dec catch-up run (commit 49d148c), bot/distributions.py, Alpaca corporate-actions API"
tags:
  - evergreen
---

# A paper account that skips dividends understates a fund strategy

## Idea

Alpaca's paper accounts do not simulate dividends or fund distributions ([Alpaca's paper-trading docs](https://docs.alpaca.markets/us/v1.1/docs/paper-trading) say so plainly). On the ex-date the fund's price drops by the payout, but no cash arrives. On 3 Dec 2026 PDBC went ex with a payout of about $4.30 a share; on the long-term bot's 1,280.76 shares that is about $5,500, 5.7% of the account, which the paper broker will never pay. Smaller payouts from the T-bill fund (monthly) and the real-estate fund (quarterly) are missing in the same way. A real account would receive all of them, so the paper equity is a floor, not the strategy's true result. From 4 Dec 2026 the daily run keeps a ledger of these payouts (`state/distributions.json`, from Alpaca's corporate-actions data and the account's own fills) and the notes show both figures. The exact payout was 4.48708 a share, $5,746.87 in all. Rebuilt day by day from the account's own transaction ledger (PROJECT REALITY, `state/reality/nav_long-term.json`), the account's time-weighted return from the 12 Nov close to 4 Dec 2026 is -7.76% as the broker shows it and -2.01% when the distribution counts from its ex-date; SPY returned -3.84% over the same sessions.

## Why it matters

Judging the long-term bot on its paper equity alone would penalise any fund that pays out, and a commodity fund with a large year-end distribution looks like a crash on its ex-date. The adjusted figure is for judging the strategy only: the kill switch, the combined limit and the drawdown halt keep using the broker's own equity, because loosening a risk input to match a payout that never arrived would be loosening the kill switch. The same ex-date drop also fooled a run made before the open, which valued the account at the next morning's prices ([[Before the open, a price change must use the last full session]]).

## Related

- [[Momentum across asset classes is the long-term bot's edge]]
- [[A kill switch belongs in code, not in a prompt]]
- [[Before the open, a price change must use the last full session]]
- [[10 - Live Paper Account]]
- [[19 - Scoreboard]]
- [[A trade ledger must be checked against the broker's fills]]
