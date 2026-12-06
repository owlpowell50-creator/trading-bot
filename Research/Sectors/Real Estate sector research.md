---
categories:
  - "[[Research]]"
type: sector
generated: tools/fb68/sectors.py (framework written by BOT 2; tables computed)
tags:
  - sector/real-estate
  - type/sector
---

# Real Estate sector research

## What drives the sector

REITs own property and must distribute most of their taxable income. Depreciation makes net income understate earnings, so the sector reports funds from operations; leverage and refinancing drive the risk. The FB64 decision engine excluded REITs.

Measures that fit: FFO and FFO per share; dividends / FFO; debt / real estate at cost; debt / EBITDA; occupancy (text, not XBRL).

Methods: [[A REIT's earnings are measured as funds from operations, not net income]] · [[Interest-rate changes reach every sector through a different channel]]

## Companies with current statements (latest 10-K)

Profile **REIT**:

| Company | FY | FFO (Nareit definition, consolidated) | FFO per diluted share | Dividends / FFO | Debt / EBITDA |
|---|---|---|---|---|---|
| [[Prologis, Inc. (PLD)]] | 2025-12 | $5.95bn | $6.22 | 63.3% | 5.02x |
| [[Public Storage (PSA)]] | 2025-12 | $2.74bn | $15.58 | n/a | 3.16x |
| [[Realty Income Corp (O)]] | 2025-12 | $4.05bn | $4.46 | 72.0% | 5.38x |
| [[Simon Property Group Inc. (SPG)]] | 2025-12 | $6.05bn | $18.54 | n/a | 6.18x |
| [[Vivmark Residential (EQR)]] | 2025-12 | $1.50bn | $3.85 | 69.6% | 3.55x |
| median (5) | | $4.05bn | $6.22 | 69.6% | 5.02x |

## The FB64 record for the sector

- no case: the FB64 decision engine has no bank, insurer or REIT metrics and the protocol made the sector ineligible (14 strata in cohort B, 4 in cohort A). These research measures do not change that until a decision method using them is built and tested.

## Connected concepts

- [[A REIT's earnings are measured as funds from operations, not net income]]: FFO instead of net income; payout against FFO
- [[A landlord's revenue moved to a lease-income tag in 2019]]: the reporting change behind Equity Residential's stale revenue
- [[Interest-rate changes reach every sector through a different channel]]: refinancing cost and property values move with rates
- [[Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income]]: lease income is revenue for a landlord

## Data limits found in this sector

- 1 STALE_REVENUE; 1 MISSING_REVENUE_CONCEPT

## Related

[[Financial data defect registry]] · [[Why FB64 approved no investments]] · [[00 - Financial Brain 68.0 Vault Intelligence Command Center]]
