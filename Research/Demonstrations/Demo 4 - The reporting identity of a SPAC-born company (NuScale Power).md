---
categories:
  - "[[Research]]"
type: demonstration
generated: tools/fb68/demos.py
tags:
  - type/case-study
---

# Demo 4 - The reporting identity of a SPAC-born company (NuScale Power)

**Question.** Reconstruct NuScale Power's financial reporting identity across its 2022 SPAC merger

**Method chosen by the router:** SPAC / reverse recapitalisation

**Notes the retriever returned:** [[NUSCALE POWER Corp (SMR)]] · [[A SPAC merger is a reverse recapitalisation: the target becomes the company and its history]] · [[Lesson - reporting identity - a SPAC successor's first filings describe the shell, not the company]] · [[00 - Financial Brain 69.1 Data Integrity Repair]] · [[First-filed early years of a SPAC successor belong to the shell]]

## Result

| Accession | Form | Available | FY2021 net income (USD) | Whose number |
|---|---|---|---|---|
| 0001104659-22-032501 | 10-K | 2022-03-10 | 3,202,748 | SPAC shell, filed for itself |
| 0001822966-23-000059 | 10-K | 2023-03-16 | -102,493,000 | operating company, re-presented |
| 0001822966-24-000039 | 10-K | 2024-03-15 | -102,493,000 | operating company, re-presented |

| FY | Revenue | Net income | Latest presentation |
|---|---|---|---|
| 2020 | $600,000 | -$88.4m | 0001822966-23-000059 |
| 2021 | $2.9m | -$102.5m | 0001822966-24-000039 |
| 2022 | $11.8m | -$25.9m | 0001822966-25-000024 |
| 2023 | $22.8m | -$58.4m | 0001822966-26-000018 |
| 2024 | $37.0m | -$136.6m | 0001822966-26-000018 |
| 2025 | $31.5m | -$355.8m | 0001822966-26-000018 |

## Independent check

BOT 1's point-in-time store (state/reality/pit) and FB68's SEC snapshot agree on the operating company's FY2021 net income of -102,493,000; the contradiction detector classifies the sign flip as K2, resolved (shell vs operating company)

## Before and after

before (FB63.0): the decision used the shell's first-filed +3,202,748; after (FB63.1, verified in FB64 and here): the operating company's history

## Evidence still missing

earn-out and sponsor share conditions are in the merger documents, not in XBRL

## Related

[[00 - Financial Brain 68.0 Vault Intelligence Command Center]] · [[Why FB64 approved no investments]]
