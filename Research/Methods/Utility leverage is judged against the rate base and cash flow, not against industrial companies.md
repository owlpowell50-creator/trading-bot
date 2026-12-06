---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/credit
  - method
  - sector/utilities
sources:
  - data/fb68/sec
  - state/fb68/rejections.json
---

# Utility leverage is judged against the rate base and cash flow, not against industrial companies
## Idea

A regulated electric utility borrows to build assets that its regulator lets it recover through rates, with a permitted
return on the equity part. Its cash flows are stable, its capital spending is large and continuous (capex well above
depreciation means the asset base, the rate base, is growing), and the business is designed to carry debt. A growth
company with the same debt / EBITDA has none of that protection: its EBITDA can fall by half in a bad year. So the same
ratio means different things. The test for a utility is whether its cash flow and interest cover support the debt and
whether regulators keep allowing recovery; the test is **not** whether it borrows more than an industrial company.

That is not a blanket exemption. High leverage is still a risk for a utility: interest cover near 2x leaves little room,
refinancing at higher rates passes through to customers only after a rate case, and disallowed costs (storms, wildfires,
failed projects) hit equity directly.

## How the Brain computes it

`metrics.py` families `leverage` and `capital_intensity`: total debt (largest of three tagging shapes), EBITDA (operating
income, or pre-tax income plus interest when no operating income line is filed, plus D&A), debt / EBITDA, interest
coverage, operating cash flow / debt (a public-data approximation of the funds-from-operations / debt ratio rating agencies
use), capex / depreciation and payout. The rate base and the allowed return on equity are set in regulatory proceedings and
are **not in XBRL**: reported as such.

## Evidence from the Brain's data

| Company | Profile | FY | Debt / EBITDA | Interest cover | OCF / debt | Capex / D&A | Dividend payout |
|---|---|---|---|---|---|---|---|
| [[American Electric Power Co Inc (AEP)]] | UTILITY | 2025 | 5.47x | 2.63x | 14.7% | 1.04x | 54.3% |
| [[Southern Co (SO)]] | UTILITY | 2025 | 4.98x | 2.71x | 14.8% | 2.11x | 69.5% |
| [[Dominion Energy, Inc (D)]] | UTILITY | 2025 | 7.17x | 2.45x | 11.0% | n/a | 76.0% |
| [[Duke Energy CORP (DUK)]] | UTILITY | 2025 | 5.50x | 2.37x | 13.7% | 1.82x | n/a |
| [[NextEra Energy Inc (NEE)]] | UTILITY | 2025 | 6.26x | 2.37x | 13.4% | n/a | 68.5% |
| [[Verizon Communications Inc (VZ)]] | COMMUNICATION | 2025 | 3.32x | 4.37x | 23.5% | n/a | 66.9% |
| [[Caterpillar Inc (CAT)]] | INDUSTRIAL | 2025 | 2.70x | 6.05x | 32.4% | 1.25x | n/a |
| [[Honeywell International Inc (HON)]] | INDUSTRIAL | 2025 | 3.67x | 6.25x | 18.3% | 0.71x | n/a |
| [[Meta Platforms, Inc. (META)]] | SOFTWARE_INTERNET | 2025 | 0.58x | 71.48x | 197.1% | n/a | n/a |
| [[Nvidia Corp (NVDA)]] | SEMICONDUCTOR | 2026 | 0.06x | 503.42x | 1213.0% | 2.13x | n/a |

Utilities in this set run 5x to 7x debt / EBITDA with interest cover of about 2.4x to 2.7x and capex up to twice
depreciation; the industrials sit near 3x, the platform and chip companies below 1x. In the FB64 decisions the CIO's
leverage challenge was HIGH on 7 of 9 utility cases: one threshold for every sector. FB65 recorded a
sector-aware leverage challenger (CH-4) and deferred it because it cannot change a decision while the track-record gate
blocks every buy; see [[Why FB64 approved no investments]].

## Pitfalls

- Several utilities tag capital expenditure under company-specific concepts; the Brain then reports capex / D&A as
  unavailable rather than guessing (NextEra and Dominion here).
- A pipeline company (SIC 4922) is routed as MIDSTREAM, not as a rate-regulated utility.
- Holding-company debt and subsidiary debt are combined in consolidated figures; regulators look at each subsidiary.

## Sources

- SEC companyfacts (`data/fb68/sec/`); FB64 rejection analysis (`state/fb68/rejections.json`)

## Related

[[Utilities sector research]] · [[Interest-rate changes reach every sector through a different channel]] · [[Industrials sector research]]
