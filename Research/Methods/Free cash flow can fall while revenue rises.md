---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/corporate-finance
  - method
sources:
  - data/fb68/sec
---

# Free cash flow can fall while revenue rises
## Idea

Free cash flow is operating cash flow minus capital expenditure. Revenue growth reaches it only through operating cash
flow, and two things can take it away on the way: working capital (receivables and inventory growing with sales, or faster)
and investment (capex rising ahead of future capacity). A rising top line with falling free cash flow is therefore a
question with a structured answer: split the change into the part from operating cash flow and the part from capex,
then look inside operating cash flow at working capital, before reaching for a story.

## Evidence from the Brain's data: the largest cases in the research set

Companies whose revenue grew more than 5% in a year while free cash flow fell, ranked by the fall:

| Company | Years | Revenue growth | FCF before | FCF after | Change from operating cash flow | Change from capex |
|---|---|---|---|---|---|---|
| [[Duke Energy CORP (DUK)]] | 2024->2025 | 5.6% | $48.0m | -$1.69bn | $2.0m | -$1.74bn |
| [[Southern Co (SO)]] | 2024->2025 | 10.6% | $833.0m | -$2.94bn | $14.0m | -$3.78bn |
| [[Nucor Corp (NUE)]] | 2024->2025 | 5.7% | $806.0m | -$188.0m | -$745.0m | -$249.0m |
| [[Deere & Co (DE)]] | 2021->2022 | 19.4% | $6.88bn | $3.56bn | -$3.03bn | -$286.0m |
| [[American Electric Power Co Inc (AEP)]] | 2024->2025 | 10.9% | $6.41bn | $3.49bn | $140.0m | -$3.05bn |
| [[Walmart Inc. (WMT)]] | 2024->2025 | 5.1% | $15.12bn | $12.66bn | $717.0m | -$3.18bn |

The last two columns add up to the change in free cash flow. Where most of it comes from capex, the next question is what
the capex buys (capacity, AI data centres, a new plant) and whether it is recurring; where it comes from operating cash flow,
the next question is working capital (see each company note's receivable and inventory days) and one-off items in the
cash flow statement.

## Method the router applies (`router.plan`, intent FCF_BRIDGE)

1. Identify the company and the fiscal years (same fiscal-year basis).
2. Revenue, operating cash flow and capex for both years, each from its filing.
3. Split the change in FCF into operating cash flow and capex.
4. Working capital: receivable and inventory days.
5. Sector accounting: capitalised costs, leases, regulated assets.
6. Observations (filed numbers) apart from hypotheses (causes the filings do not state).

## Sources

- SEC companyfacts (`data/fb68/sec/`)

## Related

[[Order backlog and working capital show an industrial cycle before revenue does]] · [[Semiconductor results swing with the inventory cycle, so margins are read over a cycle]]
