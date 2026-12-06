---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/financial-history
  - method
sources:
  - state/macro.json
  - https://www.nber.org/research/data/us-business-cycle-expansions-and-contractions
---

# The yield curve inverted before each recession since 2000, and the date of a recession is known only months later
## Idea

When short-term Treasury yields rise above long-term yields (an inverted curve), markets are pricing future rate cuts,
usually because they expect weaker growth. The spread between the 10-year and the 3-month Treasury yield (FRED series
T10Y3M) inverted before each of the three US recessions since 2000. Two cautions come with that history: the lead time
varies by more than a year, and the official recession dates are fixed by the NBER's Business Cycle Dating Committee
months after the fact, so a historical decision may never use a recession date before its announcement.

## Evidence from the Brain's data: inversion episodes, weekly T10Y3M 2000-01-07 to 2026-12-04

| Inversion began | Last inverted week | Deepest (pp) | Next NBER peak (announced) | Lead to peak |
|---|---|---|---|---|
| 2000-04-07 | 2000-04-07 | -0.04 | 2001-03 (announced 2001-11-26) | 11 months |
| 2000-07-07 | 2001-02-09 | -0.82 | 2001-03 (announced 2001-11-26) | 8 months |
| 2006-02-24 | 2006-02-24 | -0.02 | 2007-12 (announced 2008-12-01) | 22 months |
| 2006-07-21 | 2007-08-03 | -0.60 | 2007-12 (announced 2008-12-01) | 17 months |
| 2019-03-22 | 2019-10-04 | -0.49 | 2020-02 (announced 2020-06-08) | 11 months |
| 2020-01-31 | 2020-02-28 | -0.14 | 2020-02 (announced 2020-06-08) | 1 month |
| 2022-10-28 | 2025-09-12 | -1.82 | none dated by NBER as of the data | — |

Episodes separated by fewer than 13 weeks of positive readings are merged. The latest reading is +0.67 pp on 2026-12-04.
The longest episode began on 2022-10-28 and lasted 150 weeks; the deepest began on 2022-10-28 (-1.82 pp).
Lead to peak counts from the first inverted week. As of the data, the NBER has dated no recession after the episode that
began on 2022-10-28, so that episode tests the rule rather than confirming it.

## Point-in-time use

- The NBER announced the March 2001 peak on 26 November 2001, the December 2007 peak on 1 December 2008 and the February 2020
  peak on 8 June 2020. A replay that "knows" a recession started before those dates leaks future information.
- The curve itself is known daily, without revision, so it can be used as of any date.
- The Brain's macro panel treats the curve as context, not as a trading rule ([[Recession lights are context, not trading rules]]).

## Sources

- FRED series T10Y3M, as stored in `state/macro.json` (source FRED, Federal Reserve Bank of St. Louis, generated 2026-12-04)
- NBER, US Business Cycle Expansions and Contractions, and Business Cycle Dating Committee announcements (nber.org/research/business-cycle-dating)

## Related

[[Interest-rate changes reach every sector through a different channel]] · [[A bond portfolio's loss from a rise in yields is about its duration times the change in yield]] · [[Macro and crash filters have not beaten the plain momentum rule]]
