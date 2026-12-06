---
categories:
  - "[[Evergreen]]"
created: 2026-12-06
source: "Financial Brain 69.1 (tools/fb691/classify.py, state/fb691/demos.json demo 5, 6 Dec 2026); BOT 3's frozen case data/fb631/cases/FB631-2023-09-29-S4 (Enovix, SEC EDGAR snapshot)"
tags:
  - evergreen
---

# A report describes the company on its period end, not on its filing date

## Idea

A 10-K or 10-Q presents the registrant as it was on the last day of its period. When a SPAC closes its merger between a quarter end and the filing of that quarter's report, the report filed after the closing still describes the SPAC.

Enovix (ENVX) closed its merger with Rodgers Silicon Valley Acquisition Corp on 13 Jul 2021 (8-K item 5.06 accepted 19 Jul 2021). The 10-Q for the quarter ended 30 Jun 2021 was accepted on 13 Aug 2021, after the closing, and reports the SPAC's 25,900,057 shares and a half-year net loss of $169.5 million from warrant revaluations. A rule that dates the presenter by acceptance time (BOT 3's `tools/fb631/continuity.value_class`) reads those figures as the operating company's. Financial Brain 69.1 dates the presenter by the report's period end (EDGAR `reportDate`): before the closing, the shell; on or after it, the registrant. The acceptance time still decides when a figure became known.

## Why it matters

The two rules agree on most values, which hides the difference: on BOT 3's eight FB63.1 SPAC-derived cases they disagreed on 3 of 655 annual values, and on several of Enovix's quarterly ones. Where they disagree, the acceptance-time rule puts a shell's numbers back into the operating company's history, the contamination the repair was meant to remove. In the other direction, Joby Aviation's cover page dated 10 Aug 2021 (the closing day) already counts the merged company's 603,887,944 shares and is usable, though it was filed three days before the 8-K.

## Related

- [[First-filed early years of a SPAC successor belong to the shell]]
- [[A backtest must use the numbers as first filed]]
- [[A ticker is an identity only on a date]]
- [[00 - Financial Brain 69.1 Data Integrity Repair]]
