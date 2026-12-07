---
categories:
  - "[[Research]]"
type: demonstration
generated: tools/fb68/demos.py
tags:
  - type/case-study
---

# Demo 5 - Weighted-average shares vs period-end shares (JPMorgan, Insmed)

**Question.** Explain the difference between weighted-average shares and period-end shares outstanding

**Method chosen by the router:** SHARE_STRUCTURE

**Notes the retriever returned:** [[Share classes change who controls a company but not how its earnings are divided]] · [[Per-class share counts are missing from SEC companyfacts]] · [[Lesson - share counts - per-class counts and several registrants make a cover page ambiguous]] · [[Joby Aviation, Inc. (JOBY)]] · [[A share count far below the diluted average is often one class of several]]

## Result

| Company | FY | Weighted basic | Weighted diluted | Cover-page count | Reading |
|---|---|---|---|---|---|
| JPM | 2025-12-31 | 2,776.5m | 2,781.5m | 2,697.0m on 2026-01-31 | period-end below the average: shares bought back |
| INSM | 2025-12-31 | 199.0m | 199.0m | 215.6m on 2026-02-13 | period-end above the average: shares issued |

## Independent check

all counts read from 10-K facts with their accession in the company notes; EPS uses the weighted counts, market value the cover-page count

## Before and after

before: no note in the vault explained the denominators; after: the share-class method note and the companyfacts lesson

## Evidence still missing

per-class counts for multi-class companies (Alphabet, Meta) are not in companyfacts; they need the 10-K instance

## Related

[[00 - Financial Brain 68.0 Vault Intelligence Command Center]] · [[Why FB64 approved no investments]]
