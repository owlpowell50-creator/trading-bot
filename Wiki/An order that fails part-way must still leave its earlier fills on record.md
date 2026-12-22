---
categories:
  - "[[Evergreen]]"
created: 2026-12-22
source: "bot/broker.py, run.py, tests/test_order_creation.py"
tags:
  - evergreen
---

# An order that fails part-way must still leave its earlier fills on record

## Idea

A rebalance is a list of orders sent one after another. Until 22 Dec 2026 the long-term bot's order code raised an error when one order failed, and the run stopped there: the orders that had already filled were in no file, and the day's journal and equity line were lost with them. Now the fills made so far are written first, the run is marked INCOMPLETE and turns red, and the signal stays open so the next run finishes the job. Each order also carries an id built from the day, the symbol and the side. The broker refuses the same id twice, and after a dropped connection the bot asks for that id before it calls the order lost.

## Why it matters

The next run plans from the account's real holdings, so it recovers by itself, but only if somebody can see what happened. A crash between two orders otherwise leaves the bot's own record behind the account. The way to spot this fault elsewhere is a loop that sends orders and returns its list only at the end.

## Related

- [[A save step must fail loudly]]
- [[A trade ledger must be checked against the broker's fills]]
- [[A checkpoint must be saved after the step it records]]
