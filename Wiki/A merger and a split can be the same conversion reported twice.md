---
categories:
  - "[[Evergreen]]"
created: 2026-12-06
source: "state/reality/corporate_actions_reorg.json and state/reality/secmaster_reorg_validation.json (Alpaca GET /v1/corporate-actions, read 6 Dec 2026); bot/reality/secmaster.py actions_from_alpaca"
tags:
  - evergreen
---

# A merger and a split can be the same conversion reported twice

## Idea

When Sirius XM Holdings was replaced by a new company on 10 Sep 2024, Alpaca's corporate-actions feed reported the old SIRI shares' conversion twice: once as a stock merger (each old share into 0.1 new share, CUSIP 82968B103 into 829933100) and once, on the same day, as a 10-for-1 reverse split from the same old CUSIP into the same new one. A ledger that applies every record would turn 100 shares into 1 instead of 10. The same feed reported the three Liberty SiriusXM tracking stocks (LSXMA, LSXMB, LSXMK) converting into the new SIRI at 0.8375 on that date, so the new security also took over a ticker that one of the converting securities still had.

The security master now drops a split whose old and new CUSIPs differ when a merger of that old CUSIP happens on the same date, and keeps the reason; and it converts every security of one event together, so a reused ticker is converted once. A scan of every merger, unit split and CUSIP-changing split Alpaca reported for 2023-2026 found five such duplicates.

## Why it matters

Corporate actions are rare in one account, so a double count can sit unnoticed until it wipes out most of a position's shares. Each record's own id is not enough to prevent it: these are two records with two ids describing one event.

## Related

- [[A ticker is an identity only on a date]]
- [[A trade ledger must be checked against the broker's fills]]
- [[A paper account that skips dividends understates a fund strategy]]
- [[00 - PROJECT REALITY Command Center]]
