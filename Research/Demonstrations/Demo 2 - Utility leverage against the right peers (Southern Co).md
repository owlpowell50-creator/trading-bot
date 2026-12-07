---
categories:
  - "[[Research]]"
type: demonstration
generated: tools/fb68/demos.py
tags:
  - type/case-study
---

# Demo 2 - Utility leverage against the right peers (Southern Co)

**Question.** Analyze Southern Company, a regulated utility, with sector-appropriate leverage measures

**Method chosen by the router:** UTILITY

**Notes the retriever returned:** [[Southern Co (SO)]] · [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]] · [[Lesson - sector methods - an industrial leverage threshold misjudges a regulated utility]] · [[Utilities sector research]] · [[00 - Daily Market Intelligence]]

## Result

| Measure (FY2025) | Southern Co | Utility median | Industrial median | Software / internet median |
|---|---|---|---|---|
| debt to ebitda | 4.98 | 5.50 | 2.70 | 0.45 |
| interest coverage | 2.71 | 2.45 | 6.05 | 123.40 |
| ocf to debt | 0.15 | 0.14 | 0.32 | 2.66 |
| capex to da | 2.11 | 1.82 | 0.66 | n/a |
| dividend payout | 0.69 | 0.69 | n/a | n/a |

## Independent check

debt / EBITDA inputs: `LongTermDebtAndCapitalLeaseObligations` 0000092122-26-000006; `ShortTermBorrowings` 0000092122-26-000006; `OperatingIncomeLoss` 0000092122-26-000006; `Deprecia; total debt reading: long-term debt (non-current) + current debt

## Before and after

before: the CIO's one-threshold leverage challenge on the 2021-12-31 Southern case: ['Leverage']; after: the same debt is compared with utility peers and with cash flow and interest cover (no blanket exemption: interest cover near 2.7x is thin)

## Evidence still missing

rate base, allowed ROE and rate-case calendar are regulatory text, not XBRL

## Related

[[00 - Financial Brain 68.0 Vault Intelligence Command Center]] · [[Why FB64 approved no investments]]
