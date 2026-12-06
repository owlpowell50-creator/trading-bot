---
categories:
  - "[[Research]]"
type: demonstration
generated: tools/fb68/demos.py
tags:
  - type/case-study
---

# Demo 1 - Pre-revenue biotech without revenue ratios (Insmed 2017)

**Question.** Analyze Insmed as of 29 September 2017, a pre-revenue biotechnology company, without invalid revenue ratios

**Method chosen by the router:** PRE_REVENUE_BIOTECH

**Notes the retriever returned:** [[INSMED Inc (INSM)]] · [[A pre-revenue company is analysed by cash runway, burn and dilution, not by margins]] · [[Lesson - pre-revenue analysis - a company without revenue needs runway, burn and dilution, not margins]] · [[Health Care sector research]] · [[Lessons from FB63 to FB65]]

## Result

| Measure | Value | Source / reason |
|---|---|---|
| Revenue meaningful | no | no revenue reported for the year ending 2016-12-31 |
| Net margin, revenue growth | suppressed | net_margin: revenue is zero or negligible: a margin divides by nothing; revenue_growth: growth from a near-zero base says nothing; pe_ratio: losses: a |
| Cash + short-term investments | $162.6m | `CashAndCashEquivalentsAtCarryingValue` 0001047469-17-000856 |
| Operating cash burn | $146.7m | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0001047469-17-000856 |
| Runway | 1.11 years | cash / burn |
| Share count growth | 23.6% | weighted-average basic shares |
| R&D | $122.7m | `ResearchAndDevelopmentExpense` 0001047469-17-000856 |

## Independent check

independent reference calculator: operating cash flow FY2016 -$146.7m vs engine -$146.7m: PASS

## Before and after

before: the frozen CIO engine stopped with ZeroDivisionError: float division by zero and recorded ERROR (FB64-A-2017-09-29-XLV); after: the router routes the company to runway analysis and computes it with filings

## Evidence still missing

trial timelines and approval probability are not in the filings' XBRL; cash commitments are in text

## Related

[[00 - Financial Brain 68.0 Vault Intelligence Command Center]] · [[Why FB64 approved no investments]]
