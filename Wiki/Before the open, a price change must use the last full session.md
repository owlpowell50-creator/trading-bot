---
categories:
  - "[[Evergreen]]"
created: 2026-12-02
source: "vault plugin main.js quotes()"
tags:
  - evergreen
---

# Before the open, a price change must use the last full session

## Idea

Yahoo's daily chart data can include a bar for a session that has not opened yet, or repeat today's bar. Comparing the last price with the last bar then shows 0.00% for every market before the open; this was seen on 2 Dec 2026 at 06:39 New York. The dashboard now takes dates in each exchange's own time zone, keeps one bar per session, ignores bars after the session of the latest trade, and compares the latest price with the close of the session before it.

## Why it matters

A dashboard that silently shows zeros invites wrong conclusions. Data quirks have to be handled in code and covered by a test, not noticed by eye.

## Related

- [[A save step must fail loudly]]
- [[Scheduled cloud jobs can start an hour late]]
