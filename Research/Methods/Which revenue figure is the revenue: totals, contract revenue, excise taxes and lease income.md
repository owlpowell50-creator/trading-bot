---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/accounting
  - method
sources:
  - state/fb68/data_defects.json
---

# Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income
## Idea

"Revenue" in XBRL is several concepts that can all be right at once and still differ: total `Revenues`, revenue from
contracts with customers (ASC 606, with or without assessed taxes), regulated and unregulated operating revenue, operating
lease income for landlords, and older concepts such as `SalesRevenueNet`. They differ for real reasons:

- **taxes collected for governments**: ASC 606-10-32-2A lets a company exclude sales and some excise taxes from revenue;
  a brewer's revenue "including assessed tax" is larger than its net revenue (Boston Beer here);
- **items outside ASC 606**: commodity derivative gains and losses, alternative revenue programmes, leases. An oil
  producer's total revenue can be below its contract revenue because hedge losses are netted in (Murphy, SM Energy,
  Ovintiv); a utility's contract revenue is below its total operating revenue (NextEra, Duke);
- **lessor accounting**: since ASC 842 (2019), landlords tag rent as `OperatingLeaseLeaseIncome`;
- **a tag that is simply wrong**: Flowserve's 10-Ks tagged `Revenues` as 0 next to the real $3.9bn of contract revenue.

A concept map that takes "the first concept in priority order" therefore makes silent choices. The Brain's shared map
(BOT 3 `pitfund.LABELS` = BOT 1 `factor_data.py` FLOW) picked the 0 for Flowserve, which made FB64's 2020 Flowserve decision
INSUFFICIENT EVIDENCE, and lacks the lease-income and hospital revenue concepts, which froze Equity Residential's revenue at
2019 and HCA's at 2014.

## Evidence from the Brain's data (registry, 155 snapshots)

| Company | Snapshot | Finding | Detail | Likely cause (hypothesis for review) |
|---|---|---|---|---|
| TMDX | FB63.1 | PRIORITY_PICKS_SMALLER | year ending 2020-12-31: the map picks Revenues 25,639,000; RevenueFromContractWithCustomerExcludingAssessedTax 28,356,000 (+10.6%) | total Revenues smaller than contract revenue: usually derivative losses or other non-contr |
| HCA | FB64 | STALE_REVENUE | newest revenue on the map ends 2014-12-31; net income is filed through 2016-12-31, and the newer year's revenue sits under a concept the map |  |
| RRC | FB64 | PRIORITY_PICKS_SMALLER | year ending 2018-12-31: the map picks Revenues 3,282,645,000; RevenueFromContractWithCustomerExcludingAssessedTax 3,333,836,000 (+1.6%) | total Revenues smaller than contract revenue: usually derivative losses or other non-contr |
| SAM | FB64 | PRIORITY_PICKS_SMALLER | year ending 2016-12-31: the map picks Revenues 906,446,000; RevenueFromContractWithCustomerIncludingAssessedTax 968,994,000 (+6.9%) | excise or sales taxes: the larger figure includes taxes collected for governments; net rev |
| SM | FB64 | PRIORITY_PICKS_SMALLER | year ending 2017-12-31: the map picks Revenues 1,129,376,000; RevenueFromContractWithCustomerIncludingAssessedTax 1,253,783,000 (+11.0%) | excise or sales taxes: the larger figure includes taxes collected for governments; net rev |
| NEE | FB64 | PRIORITY_PICKS_SMALLER | year ending 2018-12-31: the map picks RevenueFromContractWithCustomerIncludingAssessedTax 15,400,000,000; RegulatedAndUnregulatedOperatingRe | the picked contract revenue leaves out revenue outside ASC 606 (alternative revenue progra |
| OVV | FB64 | PRIORITY_PICKS_SMALLER | year ending 2019-12-31: the map picks Revenues 6,726,000,000; RevenueFromContractWithCustomerExcludingAssessedTax 7,013,000,000 (+4.3%) | total Revenues smaller than contract revenue: usually derivative losses or other non-contr |
| FLS | FB64 | ZERO_REVENUE_PICKED | year ending 2017-12-31: the map's first concept Revenues is 0 while RevenueFromContractWithCustomerExcludingAssessedTax 3,660,831,000, Sales |  |
| VST | FB64 | PRIORITY_PICKS_SMALLER | year ending 2018-12-31: the map picks Revenues 9,144,000,000; RevenueFromContractWithCustomerExcludingAssessedTax 9,797,000,000 (+7.1%) | total Revenues smaller than contract revenue: usually derivative losses or other non-contr |
| SO | FB64 | PRIORITY_PICKS_SMALLER | year ending 2018-12-31: the map picks Revenues 23,495,000,000; RevenueFromContractWithCustomerIncludingAssessedTax 25,241,000,000 (+7.4%) | excise or sales taxes: the larger figure includes taxes collected for governments; net rev |
| AEP | FB68 | PRIORITY_PICKS_SMALLER | year ending 2023-12-31: the map picks Revenues 18,982,000,000; RevenueFromContractWithCustomerExcludingAssessedTax 19,456,000,000 (+2.5%) | total Revenues smaller than contract revenue: usually derivative losses or other non-contr |
| EQR | FB68 | STALE_REVENUE | newest revenue on the map ends 2019-12-31; net income is filed through 2025-12-31, and the newer year's revenue sits under a concept the map |  |
| DUK | FB68 | PRIORITY_PICKS_SMALLER | year ending 2023-12-31: the map picks RevenueFromContractWithCustomerIncludingAssessedTax 28,674,000,000; RegulatedAndUnregulatedOperatingRe | the picked contract revenue leaves out revenue outside ASC 606 (alternative revenue progra |

## Rule the FB68 engine uses

Take the first concept in priority order, but skip a zero when another revenue concept has a value for the same period,
and add lease-income and hospital revenue concepts at the end of the list. Each pick names its concept. Differences are
reported for review; nothing is changed automatically in BOT 1's or BOT 3's code.

## Sources

- Deloitte Roadmap, revenue recognition 6.7 (ASC 606-10-32-2A sales and similar taxes)
- `state/fb68/data_defects.json` (the full registry)

## Related

[[Financial data defect registry]] · [[A revenue concept the shared map does not know makes the latest year look years old]] · [[A REIT's earnings are measured as funds from operations, not net income]] · [[A zero in a revenue tag can hide the real revenue under another concept]]
