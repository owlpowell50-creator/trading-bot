---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/fx
  - method
  - sector/industrials
  - sector/consumer-staples
sources:
  - data/fb68/sec
---

# A stronger dollar reaches a multinational through cash, revenue and transaction gains, each reported separately
## Idea

A US company that earns abroad is exposed to the dollar in three separate places, and the filings report each one on its
own line:

1. **Translation of foreign cash.** Cash held in euros or yen is worth fewer dollars when the dollar strengthens. The cash
   flow statement shows this as the "effect of exchange rate changes on cash", a reconciling line outside operating,
   investing and financing cash flow.
2. **Translation of revenue and profit.** Foreign sales convert into fewer dollars. This is inside revenue and is not a
   separate XBRL fact; companies describe it in the results discussion ("excluding currency, sales grew x%").
3. **Transaction gains and losses.** Receivables, payables and loans in a foreign currency are revalued through the income
   statement (`ForeignCurrencyTransactionGainLossBeforeTax`), net of any hedges.

So "currency hurt the company" is three different claims. The research step is to say which channel is meant and read the
matching line, and to compare growth "at constant currency" when the company gives it.

## Evidence from the Brain's data: effect of exchange rates on cash (fiscal years)

| Company | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|
| [[Caterpillar Inc (CAT)]] | -$44.0m | -$13.0m | -$29.0m | -$194.0m | -$110.0m | -$106.0m | -$43.0m |
| [[Deere & Co (DE)]] | -$56.0m | $32.0m | $55.0m | -$224.0m | $31.0m | -$37.0m | $77.0m |
| [[PROCTER & GAMBLE Co (PG)]] | -$88.0m | -$139.0m | $101.0m | -$497.0m | -$170.0m | -$251.0m | $112.0m |
| [[NIKE, Inc. (NKE)]] | -$129.0m | -$66.0m | $143.0m | -$143.0m | -$91.0m | -$16.0m | $1.0m |
| [[Exxon Mobil Corp (XOM)]] | $33.0m | -$219.0m | -$33.0m | -$78.0m | $105.0m | -$676.0m | $532.0m |

In fiscal 2022, 5 of the 5 companies reporting the line showed a negative effect on cash. Procter & Gamble's
fiscal year ends in June and Nike's in May, so their "2022" covers mostly calendar 2021-2022; comparing fiscal years
across companies needs that alignment first.

## Transaction gains and losses through the income statement

| Company | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|
| [[Caterpillar Inc (CAT)]] | -$67.0m | -$193.0m | $110.0m | $104.0m | -$96.0m | $71.0m | -$168.0m |
| [[Deere & Co (DE)]] | -$13.0m | $18.0m | -$134.0m | -$175.0m | -$159.0m | -$63.0m | -$60.0m |
| [[Honeywell International Inc (HON)]] | $120.0m | $68.0m | -$25.0m | -$48.0m | $1.0m | -$45.0m | $48.0m |
| [[Exxon Mobil Corp (XOM)]] | -$104.0m | -$24.0m | -$18.0m | -$218.0m | -$100.0m | -$500.0m | $200.0m |

Transaction gains and losses change sign from year to year and between companies in the same year (2021: Caterpillar a
gain, Deere a loss), because they depend on each company's currency mix and hedging, not on the dollar alone.

## Pitfalls

- The cash line is not a profit or loss; excluding it from free cash flow is correct.
- Revenue "at constant currency" is a company calculation, not an XBRL fact: quote it from the filing text with the source.
- Hedging moves the effect between lines (into other comprehensive income for designated hedges).

## Sources

- SEC companyfacts snapshots in `data/fb68/sec/` (concepts named above, latest presentation filed per fiscal year)

## Related

[[Interest-rate changes reach every sector through a different channel]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]
