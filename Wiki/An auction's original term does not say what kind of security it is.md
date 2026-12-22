---
categories:
  - "[[Evergreen]]"
created: 2026-12-22
source: "state/reality/treasury_auctions.json as read on 22 Dec 2026 00:45 UTC (TreasuryDirect); state/reality/forward_checks.jsonl (FIND-FC-04-1); bot/reality/forward_checks.py _fc04; bot/reality/treasury.py kind and projected"
tags:
  - evergreen
---

# An auction's original term does not say what kind of security it is

## Idea

TreasuryDirect gives every auction an "original security term". A reopening keeps the term of the issue it adds to. So a 2-year floating-rate note reopened at 1 year 10 months reads "2-Year", and a 5-year inflation-protected note (TIPS) reopened at 4 years 10 months reads "5-Year". Neither is the regular 2-year or 5-year note.

The kind is in other fields: `floatingRate`, `tips`, `securityType`. `treasury.kind()` reads them and returns Bill, Note, Bond, TIPS, FRN or CMB.

On 22 Dec 2026 the fresh-data check FC-04 compared the Brain's projected note auctions with Treasury's announcements by term alone. It counted the 2-year floating-rate reopening and the 5-year TIPS reopening of 23 Dec as the projected 2-year and 5-year notes, and marked both projections as met. Neither note had been announced. The projection code already filtered on the kind; the code that judged the projection did not.

## Why it matters

Two of four projections were marked right by a match that meant nothing. The check was saved from a false PASS only because a third projection had clearly missed (the 20-year auction came 6 days late).

The same shortcut also hid projections from the calendar: once a TIPS reopening with the same term was announced, the calendar stopped showing the projected note.

When two pieces of code answer the same question ("is this the regular 5-year note?"), they should call the same function.

## Related

- [[A reconciliation says nothing about a day the broker was not read]]
- [[00 - PROJECT REALITY Command Center]]
