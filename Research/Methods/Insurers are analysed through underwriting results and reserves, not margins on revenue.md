---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/banking-insurance
  - method
  - sector/financials
sources:
  - data/fb68/sec
---

# Insurers are analysed through underwriting results and reserves, not margins on revenue
## Idea

An insurer is paid first and learns its costs later. The income statement's "revenue" mixes premiums with investment
income, and the cost of what was sold (claims) is an estimate that keeps moving for years through reserve changes. So the
measures are the loss ratio (claims and claim expenses against premiums earned), the expense ratio, their sum the combined
ratio (below 100% means underwriting made money), the investment income earned on the float, and the size of the claim
reserves against equity (how much a reserve error would hurt).

## How the Brain computes it

`metrics.py` family `insurer` (SIC 6311-6399): loss ratio = `PolicyholderBenefitsAndClaimsIncurredNet` (or the
property-casualty claims concept) / `PremiumsEarnedNet`; expense ratio = (amortisation of deferred acquisition costs +
other underwriting expense) / premiums earned; combined ratio = their sum. Companies publish their own combined ratio
in text using their own expense definitions, so the Brain labels its figure **approximate** and keeps the inputs.

## Evidence from the Brain's data

| Insurer | FY | Premiums earned | Loss ratio | Expense ratio (approx.) | Combined (approx.) | Investment income | Reserves / equity |
|---|---|---|---|---|---|---|---|
| [[Progressive Corp (PGR)]] | 2025 | $81.66bn | 66.1% | 21.3% | 87.4% | $3.55bn | 1.43x |
| [[Travelers Companies, Inc. (TRV)]] | 2025 | $43.91bn | 62.0% | 16.5% | 78.5% | $3.96bn | 2.00x |
| [[Allstate Corp (ALL)]] | 2025 | $61.45bn | 91.3% | 13.7% | 105.0% | $3.45bn | 1.34x |
| [[Chubb Ltd (CB)]] | 2025 | $53.01bn | 50.4% | 27.1% | 77.4% | $6.46bn | 1.19x |

Allstate over six years (approximate combined ratio):

| FY | Premiums earned | Loss ratio | Combined (approx.) |
|---|---|---|---|
| 2020 | $38.17bn | 57.6% | 72.0% |
| 2021 | $44.05bn | 66.6% | 80.7% |
| 2022 | $47.74bn | 78.1% | 92.0% |
| 2023 | $52.52bn | 78.2% | 92.1% |
| 2024 | $58.31bn | 100.1% | 113.8% |
| 2025 | $61.45bn | 91.3% | 105.0% |

A personal-lines insurer's combined ratio swings with catastrophe losses and with how fast premiums catch up with claim
inflation; a single year says little. The reserves-to-equity column shows the lever: a 5% error in reserves at 1.3x to
2.0x equity is 7% to 10% of equity.

## Pitfalls

- Gross margin and debt / EBITDA are meaningless for an insurer (the router suppresses them).
- Life insurers and health insurers use different concepts (policy benefits, medical cost ratios); this note covers
  property and casualty.
- Expense-ratio definitions differ between companies; compare an insurer with itself over time before comparing peers.

## Sources

- SEC companyfacts (`data/fb68/sec/`), accession numbers in each company note

## Related

[[Financials sector research]] · [[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]]
