---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/real-estate
  - method
  - sector/real-estate
sources:
  - https://www.reit.com/sites/default/files/2018-FFO-white-paper-(11-27-18).pdf
  - data/fb68/sec
---

# A REIT's earnings are measured as funds from operations, not net income
## Idea

GAAP depreciates buildings as if they lose value every year, while well-located real estate often holds or gains value.
Net income therefore understates what a property company earns, and a REIT's dividend regularly exceeds its net income.
Nareit's funds from operations (FFO) adds real estate depreciation back to net income and removes gains and losses on
property sales and impairments of real estate, so the measure is comparable from period to period. The SEC staff accepts
the Nareit definition as a supplemental performance measure.

## How the Brain computes it

`metrics.py` family `reit` (SIC 6798): FFO = net income to common + real estate depreciation and amortisation - gains on
sale of real estate + real estate impairments, from consolidated figures. Companies' own FFO also adjusts for joint
ventures and non-controlling interests, so the Brain's figure can differ from the reported one and is labelled
"consolidated". Payout is measured as dividends / FFO, never dividends / net income. Debt is read in three tagging shapes
(total debt; long-term plus current; notes plus secured debt plus credit lines), because REITs often tag their notes
rather than a total.

## Evidence from the Brain's data

| REIT | FY | Net income | FFO (consolidated) | FFO / net income | FFO / share | Dividends / FFO | Debt / real estate at cost | Debt / EBITDA |
|---|---|---|---|---|---|---|---|---|
| [[Prologis, Inc. (PLD)]] | 2025 | $3.33bn | $5.95bn | 1.79x | $6.22 | 63.3% | 36.8% | 5.02x |
| [[Realty Income Corp (O)]] | 2025 | $1.06bn | $4.05bn | 3.83x | $4.46 | 72.0% | 41.1% | 5.38x |
| [[Simon Property Group Inc. (SPG)]] | 2025 | $5.36bn | $6.05bn | 1.13x | $18.54 | n/a | 55.8% | 6.18x |
| [[Vivmark Residential (EQR)]] | 2025 | $1.12bn | $1.50bn | 1.34x | $3.85 | 69.6% | 29.0% | 3.55x |
| [[Public Storage (PSA)]] | 2025 | $1.78bn | $2.74bn | 1.54x | $15.58 | n/a | 34.1% | 3.16x |

FFO runs 1.1x to 3.8x net income in this set: dividends of 63% to 72% of FFO are covered, while the same dividends are
several times net income (the router suppresses a net-income payout ratio for REITs). Occupancy and same-store growth are
text disclosures, **not in XBRL**; the Brain names them as missing rather than estimating them.

## A data trap found here

Since lessor accounting changed (ASC 842, 2019), many REITs tag their rental revenue as `OperatingLeaseLeaseIncome`. The
shared revenue concept map (`tools/fb631/pitfund.LABELS`, `tools/factor_data.py`) does not hold it, so for Equity
Residential the newest revenue it finds is 2019: see [[Financial data defect registry]].

## Sources

- Nareit, Funds From Operations White Paper, 2018 restatement: https://www.reit.com/sites/default/files/2018-FFO-white-paper-(11-27-18).pdf
- Nareit glossary, FFO: https://reit.com/glossary-detail/funds-operation-ffo
- SEC companyfacts (`data/fb68/sec/`)

## Related

[[Real Estate sector research]] · [[Interest-rate changes reach every sector through a different channel]] · [[Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income]] · [[A landlord's revenue moved to a lease-income tag in 2019]]
