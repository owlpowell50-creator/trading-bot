---
categories:
  - "[[Evergreen]]"
created: 2026-12-05
source: "tools/daytrade_reconcile.py, state/daytrade_reconcile.json (GitHub run 47523758276, 5 Dec 2026), state/daytrade_live.json, journal amendment DT-2026-11-18-orb-SPY-1450~OUT~A1; bot/reality/books.py and the broker's activity history (GitHub run 47539566110, 5 Dec 2026)"
tags:
  - evergreen
---

# A trade ledger must be checked against the broker's fills

## Idea

A bot's own list of trades is a summary it builds from fills, and summaries break where positions overlap. On 18 Nov 2026 the day trader's SPY short was not closed at 15:55 and stayed open overnight. On 19 Nov a new SPY short opened, and one buy fill (727.64 at 15:36) was booked as the exit of both. The fill that actually closed the 18 Nov short, the 15:55 close-out at 717.21, was never booked. The ledger showed -$1,982.52 for 21 trades when the broker's fills said -$1,700.87: $281.65 understated, and an average of -0.12R that was really -0.03R.

Rebuilding the round trips from the broker's 121 fills, with each bracket leg tied to its own entry order, found the error in one run. After the correction the ledger equals the fills, and the account was still lower than the fills explain: $17.77 for the day trader and $1.55 for the long-term account on 5 Dec 2026. Fill records do not carry those charges. The broker's activity history does: 19 and 3 separate fee activities (the SEC's regulatory fee on sales and the CAT reporting fee). With them, a ledger rebuilt from the broker's own history matches its cash and equity to the cent (PROJECT REALITY, `python -m bot.reality verify-accounting`).

## Why it matters

Every review, lesson and verdict reads the ledger. When the ledger and the account disagree, believe the fills, find the trade, and correct it with an amendment rather than an edit. Run the check after any day with a position held overnight or an unusual close. Here the error changed the size of the loss, not the verdict: 21 trades are still far too few to judge the rule.

## Related

- [[00 - PROJECT REALITY Command Center]]
- [[A small sample cannot tell skill from luck]]
- [[A paper account that skips dividends understates a fund strategy]]
- [[12 - Live Day Trading]]
- [[L-001]]
- [[A reconciliation says nothing about a day the broker was not read]]
