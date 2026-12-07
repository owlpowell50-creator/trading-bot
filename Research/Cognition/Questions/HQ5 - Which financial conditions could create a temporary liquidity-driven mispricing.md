---
categories:
  - "[[Research]]"
type: question
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "HQ5"
status: "ANSWERED"
tags:
  - type/research
  - domain/methods
---

# HQ5 - Which financial conditions could create a temporary liquidity-driven mispricing

**Question.** Which financial conditions could create a temporary liquidity-driven mispricing?

Answered from computed evidence: 3 mechanisms, 5 figures naming their filing. The answer shows each mechanism at work; it does not say which one dominates.

## Forced selling and funding stress

redemptions, margin calls and index deletions force sales unrelated to value; credit spreads and funding conditions show when it is system-wide.

- Baa corporate spreads (FRED, PROJECT TITAN labels) were labelled stressed in 3 episodes: 2002-09 to 2002-11; 2008-09 to 2009-07; 2016-02 to 2016-02
- the Chicago Fed financial conditions index peaked at +3.09 on 2008-11-28 in the stored series (positive = tighter than average)
- SVB Financial deposits -9% in 2022 before its March 2023 run

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| CIK 719739 deposits for 2021-12-31 | 189.20bn | `Deposits` | 2021-12-31 | 0000719739-23-000021 | 2023-02-24 |
| CIK 719739 deposits for 2022-12-31 | 173.11bn | `Deposits` | 2022-12-31 | 0000719739-23-000021 | 2023-02-24 |

## Deposit runs and thin trading

a run on funding (deposits) or thin trading (wide bid-ask spreads, small float) moves prices beyond fundamentals for a while.


No filing-level figures in this record (its evidence is a registered test result, a market-data series or a source named above).

## Temporary versus structural

a screener sees a bad year; the question is whether the cause (a restructuring charge) is temporary.

- after restructuring years, underlying operating margin beat the sector median change by +1.2% (median, 223 cases, registered test T1); a matched mean-reversion control (T7) decides whether that is more than a bad year reverting

| Figure | Value | XBRL concept | Period end | Accession | Filed |
|---|---|---|---|---|---|
| DAL restructuring charges, fiscal 2020 (48.1% of revenue) | 8.22bn | `RestructuringCharges` | 2020-12-31 | 0000027904-21-000003 | 2021-02-12 |
| DAL operating_income for the year ended 2020-12-31 | -12.47bn | `OperatingIncomeLoss` | 2020-12-31 | 0000027904-21-000003 | 2021-02-12 |
| DAL operating_income for the year ended 2021-12-31 | 1.89bn | `OperatingIncomeLoss` | 2021-12-31 | 0000027904-22-000003 | 2022-02-11 |

## Competing explanations

- deposit runs and thin trading: a run on funding (deposits) or thin trading (wide bid-ask spreads, small float) moves prices beyond fundamentals for a while
- temporary versus structural: a screener sees a bad year; the question is whether the cause (a restructuring charge) is temporary

## Missing evidence

- daily volume, bid-ask spreads and fund flows are not in an allowed source

## Follow-up

- register a fundamental test for 'forced selling and funding stress' across the panel
- ask BOT 1 for the missing data named above

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[Interest-rate changes reach every sector through a different channel]]
