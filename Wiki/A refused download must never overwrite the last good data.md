---
categories:
  - "[[Evergreen]]"
created: 2026-12-21
source: "GitHub runs 50426604726 (Macro data) and 50426943153 (Titan) of 19 Dec 2026 UTC; tools/titan/data.py, tools/macro.py"
tags:
  - evergreen
---

# A refused download must never overwrite the last good data

## Idea

On 18 Dec 2026 (evening, New York) FRED's website answered HTTP 403 to all seven downloads of the two macro jobs. The Macro data job wrote nothing, so its file only went stale. The Titan job saved its empty answer: `state/titan/credit_history.json` went from 492 months of credit labels to none. The market label came out the same that night only because a second credit measure stood in. A job that fetches should keep the last good values with their own date, list the failure, and turn red.

## Why it matters

An empty file and a stale file fail in different ways. Empty data breaks its readers or silently switches them to a fallback. Stale data looks current unless its date is checked, so readers also need an age limit: past it the answer is "unknown", not "unchanged". And a refusal is an answer: ask once, read the site's terms, and go to the publisher of the figures instead of retrying.

## Related

- [[A save step must fail loudly]]
- [[Recession lights are context, not trading rules]]
- [[A check on live data must not block the trading run]]
