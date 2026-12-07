---
categories:
  - "[[Research]]"
type: framework
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
frameworks: 16
tags:
  - type/concept
  - domain/methods
---

# Intuition framework - sixteen ways investors read a company

Intuition is a way to form hypotheses, not evidence. Each framework is a procedure: questions, the evidence it needs, a rule for when it signals, and a translation of any signal into competing hypotheses, a measurable prediction and the condition that would invalidate it (tools/fb71/frameworks.translate).

| Framework | Questions | Evidence it needs |
|---|---|---|
| incentives | Who benefits financially from the current situation, and who loses? / What are managers paid to do, and does the share count show it? / What are customers, competitors and investors pushed to do? | stock-based pay, buybacks, dividends and diluted shares (10-K); executive pay targets need the proxy statement (DEF 14A), not in XBRL |
| second_order | What happens after the obvious effect? / Which industries benefit or pay indirectly? / Which companies inherit unexpected costs? | the company's sector and sub-industry, PROJECT TITAN's observed sector sensitivities and documented supplier links |
| contrarian | What does the market price imply it believes? / What if that belief is wrong? / What evidence would show the market is mistaken? | the latest price-based statistics (TITAN: 252-day return, drawdown, earnings-yield rank in sector) against reported fundamentals |
| business_quality | Why can this company earn money? / What protects its margins? / What could destroy its advantage? | ten years of gross and operating margins, revenue growth and return on assets |
| capital_allocation | Where does management put the cash? / Has that spending earned its keep? / What would change if allocation improved or worsened? | five years of operating cash flow and its uses (capex, acquisitions, buybacks, dividends, debt repayment), goodwill impairments |
| temporary_vs_structural | Is the problem temporary or a lasting deterioration? / How could the difference be measured? | the latest margins against the company's own history, one-off charges and the revenue trend |
| reflexivity | Could investors' behaviour change the business itself (cheap equity funding growth, a falling price cutting off funding)? | share issuance or buybacks against the valuation; financing flows; price history |
| optionality | Are there opportunities or risks not in current earnings? / Are they meaningful after cost and uncertainty? | research spending, cash and debt, remaining performance obligations (backlog) |
| microstructure | Could liquidity, timing, volatility or market mechanics explain part of a price move? | volatility, beta and drawdown (TITAN); volume and bid-ask spreads are not in an allowed source |
| expectations | Was a favourable development already expected? / Could good results still disappoint because expectations were higher? | pre-event consensus estimates (BOT 1's FB57 interface: NVDA, COST and V only, one point-in-time estimate), the valuation and the price reaction |
| fear_and_greed | Is the price moving more than the business? / Is the whole market fearful or complacent (credit spreads, financial conditions)? | the stock's drawdown and return (TITAN), its revenue and cash-flow change (10-K), credit-spread labels (TITAN) and the Chicago Fed financial conditions index (FRED) |
| management_behavior | Does management buy back stock with cash it earned or with debt? / Does share-based pay grow faster than the business? / Are dividends covered by free cash flow? | buybacks, dividends, stock-based pay, operating cash flow, capex, debt raised and repaid (10-K cash flow statement) |
| competitive_advantage | Has return on assets stayed above the sector's for years, against the base rate of mean reversion? / Is the margin steadier than its peers'? | ten years of return on assets and operating margin for the company and its sector; FB71's out-of-time base rate for return-on-assets declines |
| narrative_change | Did the price move far more, or in a different direction, than revenue and earnings? / Was there a material company event in the record? | the 252-day return (TITAN), revenue and earnings growth (10-K), FB43 market-intelligence events for the company |
| technological_disruption | Is the company gaining or losing share inside its sub-industry? / Is it spending more on research than its peers? | revenue of every S&P 500 company in the sub-industry over five years; research and development spending |
| positioning | How crowded is the trade: short interest, fund ownership, options? | short interest, 13F holdings and options open interest: none is in an allowed source |

## Worked examples (computed now)

**NVDA, narrative change**: SIGNAL. price -28.3% over 252 days vs revenue +65.5% and net income +64.7% in fiscal 2026 / the price moved at least 60 points away from revenue growth: the market is pricing a changed story, not last year's numbers
- competing hypotheses: the new story is right and results will follow the price | the price over-reacted to a story results will not confirm
- measurable prediction: revenue growth over the next four quarters against the price move
- invalidated if: revenue growth stays near its old rate for four quarters

**NVDA, technological disruption**: SIGNAL. share of S&P 500 Semiconductors revenue: 6.4% in fiscal 2021 -> 50.9% in fiscal 2026 (15 companies) / research spending 8.6% of revenue (sub-industry median 17.2%) / gaining at least 5 points of sub-industry revenue share in five years: a shift inside the industry, from technology, acquisitions or both
- competing hypotheses: products are taking share | share moved through acquisitions or a one-off contract
- measurable prediction: organic revenue share in the sub-industry (excluding acquired revenue) over the next two years
- invalidated if: share falls back or the gain is explained by acquisitions

**INTC, technological disruption**: SIGNAL. share of S&P 500 Semiconductors revenue: 36.0% in fiscal 2020 -> 12.2% in fiscal 2025 (15 companies) / research spending 26.1% of revenue (sub-industry median 17.2%) / losing at least 5 points of sub-industry revenue share in five years: a shift inside the industry, from technology, acquisitions or both
- competing hypotheses: competitors' products are taking share from it | it shed businesses (divestitures) or lost one-off contracts
- measurable prediction: organic revenue share in the sub-industry (excluding acquired revenue) over the next two years
- invalidated if: share recovers, or the loss is explained by divestitures

**MSFT, competitive advantage**: SIGNAL. return on assets above the sector median in 9 of 10 years (latest 17.6% vs sector 9.7%) / base rate: a top-quintile return on assets fell the next year in 61% of company-years (fitted 2011-2016); persistence is the exception / above the sector in nearly every year for a decade: persistence well beyond the base rate, so something protects the returns
- competing hypotheses: a durable advantage keeps returns above the sector | returns are high because of a cycle or an accounting choice and will revert
- measurable prediction: return on assets against the sector median over the next three fiscal years
- invalidated if: two years below the sector median

**ON, fear and greed**: NO SIGNAL. price +16.7% over 252 days, -52.3% from its high (to 2026-12-07) / fiscal 2025: revenue -15.3%, operating cash flow -7.7% / financial conditions index -0.41 on 2026-11-27 (positive = tighter than average)

Positioning (short interest, fund holdings, options) has no allowed source, so that framework always answers INSUFFICIENT EVIDENCE rather than guessing from prices.

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[Framework - Incentives]]
- [[Framework - Second-order effects]]
- [[Framework - Contrarian reasoning]]
- [[Framework - Business quality]]
