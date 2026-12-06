---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/valuation
  - method
  - sector/health-care
sources:
  - data/fb64/cases/FB64-A-2017-09-29-XLV
  - data/fb68/sec
---

# A pre-revenue company is analysed by cash runway, burn and dilution, not by margins
## Idea

A company that has not yet sold a product has no revenue to put margins on. Revenue growth from a near-zero base, net
margin of -2,000% and price / earnings on a loss are numbers without meaning. What decides such a company's fate is how
long its cash lasts at the current burn (runway), what it spends the cash on (research and development), how much its
share count grows each time it raises money (dilution), and the binary events ahead (trial results, approval). These are
measurable from the filings; the probability of an approval is not.

## How the Brain computes it

`metrics.revenue_meaningful()` treats revenue as meaningless when none is filed for the year or when it is under 1% of
operating expenses; the router then replaces margins and growth with the `runway` family: cash and short-term investments,
operating cash burn (negative operating cash flow), runway = cash / burn, annualised growth of the weighted-average share
count, R&D expense. Interest cover is suppressed on an operating loss.

## Evidence from the Brain's data (each as known on the date shown)

| Company | As of | FY | Revenue meaningful | Revenue | R&D | Cash + short-term inv. | Operating burn | Runway (years) | Share growth / yr |
|---|---|---|---|---|---|---|---|---|---|
| [[INSMED Inc (INSM)]] | 2017-09-29 | 2016 | no | n/a | $122.7m | $162.6m | $146.7m | 1.1 | 23.6% |
| [[Madrigal Pharmaceuticals, Inc. (MDGL)]] | 2024-03-15 | 2023 | no | $0 | $272.4m | $634.1m | $324.2m | 2.0 | 6.6% |
| [[Moderna, Inc. (MRNA)]] | 2020-03-15 | 2019 | yes | $60.2m | $496.3m | n/a | n/a | n/a | n/a |

Insmed on 29 September 2017 is the FB64 case whose decision engine crashed with a division by zero (`ZeroDivisionError`),
the zero-revenue failure FB63.1 had already recorded and BOT 3's cio-631.1 branch fixes. Read the right way, the filings showed about 1.1 years of cash at the 2016 burn and a
share count growing about 24% a year, which is the financing risk a margin cannot show. Madrigal before its 2024
approval shows the same shape with about two years of runway. Moderna's 2019 collaboration revenue was above the 1%
threshold, so it is analysed with margins, which are deeply negative: the threshold is a floor, not a judgement that such
revenue is a business.

## Pitfalls

- Runway uses the latest annual burn; burn usually rises before a launch.
- Cash on the balance sheet may already be committed (milestones, debt covenants).
- The share-count growth is historical; the next raise depends on the share price at the time.

## Sources

- SEC companyfacts snapshots (FB64 case snapshot for Insmed; `data/fb68/sec/` for the others)
- FB64 engine error: `data/fb64/cases/FB64-A-2017-09-29-XLV/decision/decision.json`

## Related

[[Health Care sector research]] · [[Why FB64 approved no investments]] · [[Financial data defect registry]]
