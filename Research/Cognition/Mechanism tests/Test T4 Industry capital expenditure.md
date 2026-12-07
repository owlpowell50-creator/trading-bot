---
categories:
  - "[[Research]]"
type: mechanism test
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "T4"
spec_hash: "409acb5b45a754e9"
tags:
  - type/research
  - domain/quantitative
---

# Test T4 Industry capital expenditure

> [!info] Registered before it ran: the specification below (hash `409acb5b45a754e9`) was committed to git first and recorded in the registry at 2026-12-07T18:20:25+00:00 UTC. Fundamentals only, S&P 500 members today (survivorship), first-filed 10-K values.

## Specification

- **name:** Industry capital expenditure: does the big cloud spenders' capex growth line up with semiconductor revenue growth?
- **premise:** a customer industry's capex is a supplier industry's revenue; capex plans could identify suppliers with improving demand
- **sample:** calendar years 2012-2025; spenders = MSFT, AMZN, GOOGL, META, ORCL (capex summed by fiscal year end's calendar year); suppliers = S&P 500 members in the Semiconductors sub-industry (revenue summed)
- **measure:** Pearson correlation of yearly growth rates, same year and supplier one year later
- **support:** same-year or one-year-lagged correlation above 0.5
- **falsify:** both correlations at or below 0.2

## Results (every run on record)

| When (UTC) | Verdict | Result |
|---|---|---|
| 2026-12-07T18:20:25+00:00 | SUPPORTED | {"years": 13, "same_year_corr": 0.7805, "lag1_corr": 0.2697} |
| 2026-12-07T18:26:11+00:00 | SUPPORTED | {"years": 13, "same_year_corr": 0.8846, "lag1_corr": 0.1342} |

> [!warning] Correction (2026-12-07T18:26:11+00:00): the panel lists Alphabet under GOOG, so the first T4 and T9 runs silently skipped GOOGL (one of the five registered spenders); including it also showed that spender capex growth must be computed over companies reporting in both years (Alphabet's own filings start in 2013) Verdict SUPPORTED → SUPPORTED; the earlier result stays on record above.

## Hypotheses that depend on it

- [[H71-0003 The big cloud companies' capital spending is the chip makers' revenue in the same year]] (CHALLENGED)

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[A small sample cannot tell skill from luck]]
- [[Every trading idea is logged before it is tested]]
