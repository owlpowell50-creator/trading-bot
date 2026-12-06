---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/accounting
  - method
  - domain/private-markets
sources:
  - https://www.sec.gov/corpfin/cf-manual/topic-12
  - state/fb64/status_631.json
---

# A SPAC merger is a reverse recapitalisation: the target becomes the company and its history
## Idea

In most SPAC mergers the private target, not the listed shell, is the accounting acquirer. The deal is accounted for as a
reverse recapitalisation: the target's historical financial statements become the registrant's, the SPAC's net assets
(mostly cash) are added at historical cost, and no goodwill is recorded. The SEC staff's reporting manual says reports after
a reverse acquisition or recapitalisation should be prepared as if the accounting acquirer had been the registrant all
along, because it is the registrant's predecessor.

The data consequence: the registrant's CIK carries two histories. Before the merger it filed as an empty shell; after it,
the same CIK reports the operating company's past years. A database that reads values in the order they were filed will
mix the shell's tiny numbers with the operating company's.

## The case: NuScale Power (FB63.0)

The FB63.0 case decision used NuScale's fiscal 2021 net income as first filed under that CIK, 3,202,748 USD, which
the SPAC shell had filed for itself. The operating company's fiscal 2021 net income, as re-presented under the same CIK
(accession 0001822966-24-000039), was -102,493,000 USD. FB63.1 fixed this by using, for each year, the
latest presentation filed before the decision and never a value the shell filed before the combination (BOT 3,
`tools/fb631/continuity.py`); FB64 verified it independently (`state/fb64/status_631.json`).

## How to check a SPAC-born company

1. Find the combination: an 8-K with item 2.01, often a Form 8-K12B or a name change, and the S-4 / proxy.
2. Treat every value filed for periods before the combination by the shell as the shell's, not the company's.
3. Use the operating company's re-presented history (the post-merger 10-K comparatives).
4. Expect share classes and earn-out shares created by the deal (see [[Share classes change who controls a company but not how its earnings are divided]]).

## Sources

- SEC Financial Reporting Manual, Topic 12 (reverse acquisitions and reverse recapitalisations): https://www.sec.gov/corpfin/cf-manual/topic-12
- Deloitte Roadmap, SPAC considerations D.5 (presentation for reverse recapitalisations, by analogy to ASC 805-40-45-1 and 45-2)
- `state/fb64/status_631.json` (SPAC contamination: FIXED AND INDEPENDENTLY VERIFIED)

## Related

[[NUSCALE POWER Corp (SMR)]] · [[A backtest must use the numbers as first filed]] · [[A ticker is an identity only on a date]] · [[First-filed early years of a SPAC successor belong to the shell]] · [[An SEC fact's fiscal-period tag describes the filing, not the figure]] · [[Demo 4 - The reporting identity of a SPAC-born company (NuScale Power)]] · [[Lesson - reporting identity - a SPAC successor's first filings describe the shell, not the company]]
