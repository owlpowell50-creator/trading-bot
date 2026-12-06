---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/macro
  - method
sources:
  - data/fb68/sec
---

# Interest-rate changes reach every sector through a different channel
## Idea

A change in interest rates is one event with different mechanisms by sector, so the analysis starts by naming the channel:

| Sector | Main channel | What to measure |
|---|---|---|
| Banks | asset yields vs deposit costs; value of fixed-rate securities | net interest income trend; unrealised losses on HTM and AFS securities against equity; deposit outflows |
| Insurers | reinvestment yield on the float; value of bond portfolios | investment income; unrealised losses (mostly AFS, through equity) |
| Utilities | refinancing cost; allowed returns reset only at rate cases | interest cover; current debt to refinance; time to next rate case |
| REITs | refinancing cost; cap rates (property values) | debt / EBITDA; debt maturities; FFO sensitivity |
| Long-duration growth companies | discount rate on distant cash flows | little debt; valuation, not solvency |
| Pre-revenue companies | cost and availability of equity funding | runway; share issuance |

## Evidence from the Brain's data (latest 10-K; SVB's last)

| Company | Profile | Channel measure | Value | FY |
|---|---|---|---|---|
| [[SVB Financial Group (SIVB)]] | BANK | htm unrealized loss to equity | -94.7% | 2022 |
| [[JPMorgan Chase & Co (JPM)]] | BANK | net interest income | $95.44bn | 2025 |
| [[American Electric Power Co Inc (AEP)]] | UTILITY | interest coverage | 2.63x | 2025 |
| [[Duke Energy CORP (DUK)]] | UTILITY | interest coverage | 2.37x | 2025 |
| [[Realty Income Corp (O)]] | REIT | debt to ebitda | 5.38x | 2025 |
| [[Prologis, Inc. (PLD)]] | REIT | debt to ebitda | 5.02x | 2025 |
| [[Meta Platforms, Inc. (META)]] | SOFTWARE_INTERNET | interest coverage | 71.48x | 2025 |
| [[Madrigal Pharmaceuticals, Inc. (MDGL)]] | BIOPHARMA | cash and short investments | n/a | 2025 |

SVB's 2022 10-K showed unrealised held-to-maturity losses of about 95% of equity ([[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]]);
the utilities' interest cover near 2.4x to 2.6x leaves little room for higher refinancing costs before rate relief; the REITs
carry about 5x debt / EBITDA; Meta's interest cover is above 70x, so for it rates are a valuation question, not a solvency one.

## Pitfalls

- The same rate move can help a bank's income (higher asset yields) while hurting its capital (securities values).
- Fixed-rate debt delays the effect until refinancing; read maturity schedules in the notes (text, not XBRL).

## Sources

- SEC companyfacts (`data/fb68/sec/`); Federal Reserve SVB review (28 April 2023)

## Related

[[Utility leverage is judged against the rate base and cash flow, not against industrial companies]] · [[A REIT's earnings are measured as funds from operations, not net income]] · [[A pre-revenue company is analysed by cash runway, burn and dilution, not by margins]]
