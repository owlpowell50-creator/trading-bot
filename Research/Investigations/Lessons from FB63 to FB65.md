---
categories:
  - "[[Research]]"
tags:
  - domain/methods
  - type/registry
generated: tools/fb68/lessons.py (fb68-lessons-1)
---

# Lessons from FB63 to FB65

Twelve mistakes the Brain actually made in FB63, FB63.1, FB64 and FB65, each with the failing case, the fix, the
validation that exists and the open question. Evidence levels: MEASURED 6, TESTED IN CODE 4, VALIDATED ON UNTOUCHED 2.
A lesson is VALIDATED ON UNTOUCHED only where a pre-registered fix held on data not used to build it; nothing is marked
validated because it was written down.

| Lesson | Evidence level | Open question |
|---|---|---|
| [[Lesson - reporting identity - a SPAC successor's first filings describe the shell, not the company]] | TESTED IN CODE | The FB40 factor data (BOT 1) uses first-filed values and is exposed the same way; the affected filers were handed over on 5 Dec 2026 and the |
| [[Lesson - stale concepts - a revenue concept missing from the map makes current statements look years old]] | TESTED IN CODE | The concept-map change in the engine and the factor data needs BOT 3 and BOT 1; until then the engine would repeat the HCA staleness challen |
| [[Lesson - pre-revenue analysis - a company without revenue needs runway, burn and dilution, not margins]] | TESTED IN CODE | The engine fix (cio-631.1) is merged into main; FB64's record stays an error (the original historical decision is never rewritten). Re-decid |
| [[Lesson - share counts - per-class counts and several registrants make a cover page ambiguous]] | MEASURED | Per-class counts need the filing-level (dimensional) XBRL, which companyfacts does not carry: BOT 1's point-in-time store is the owner. |
| [[Lesson - sector methods - an industrial leverage threshold misjudges a regulated utility]] | MEASURED | Changing the engine's threshold changes gate G7 outcomes, which is a decision-rule change: it needs BOT 3, a pre-registered test on untouche |
| [[Lesson - event dates - historical results dates are estimates, bounded by SEC deadlines]] | MEASURED | Cap the estimate at the filing deadline in `tools/fb631/events.py` (BOT 3) and measure on untouched cases. |
| [[Lesson - extreme moves - a large one-day move is data until a second source confirms it]] | MEASURED | Price-jump validation for pre-2021 dates needs a second licensed source; BOT 1 owns price data. |
| [[Lesson - stop gaps - a stop limits the planned loss, not the realised one]] | MEASURED | Whether a results-date filter is worth its cost is untested beyond development data. |
| [[Lesson - rule approximations - rounding, quarter counting and fixed stances distort the CIO's gates]] | MEASURED | Whether G6 should count news or exposure as supportive is a strategy change (FB65 challenger CH-1 tested the related idea and was inconclusi |
| [[Lesson - information leakage - every source must be dated before the decision, to the minute]] | VALIDATED ON UNTOUCHED | Third-party news before 2026 is unavailable from free licensed sources, so news-based evidence cannot be checked the same way. |
| [[Lesson - audit discrepancies - two auditors disagreed because the seal order was not provable]] | VALIDATED ON UNTOUCHED | BOT 3's external review of FB64 (message M-0085) has not been answered. |
| [[Lesson - accounting assumptions - zero tags, payout ratios and concept names each broke a calculation]] | TESTED IN CODE | The zero-tag rule is not in the engine (BOT 3) or the factor data (BOT 1). |

BOT 3's cio-631.1 branch (zero-revenue guard, stop rounding): merged into main.

## Related

[[Why FB64 approved no investments]] · [[Research verdicts for the FB64 decisions]] · [[Financial data defect registry]] · [[Contradictions in the Brain's research]] · [[00 - Financial Brain 64.0 100-Decision Challenge]]
