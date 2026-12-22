---
categories:
  - "[[Bot docs]]"
date: 2026-12-10
tags: [firm, projections, experimental]
generated: firm/projections.py
---
# Projections (paper books)

<!-- old-page warning, written by tools/front_page.py -->
> [!warning] Out of date. Last written 10 Dec 2026, so the numbers below are old.
> Today's numbers are in [[00 - Start Here]].

Updated 2026-12-10 by the nightly firm run. The firm's 13-week review ends 2027-03-10. That isn't the real-money quarter: [[00 - Go-Live Check]] says where that stands.

> [!warning] These are ranges, not promises
> Every book here failed the firm's research gate. Backtests are flattered by hindsight, so the middle case
> takes each backtest's yearly return halfway toward the stock market's long-run 8%.
> The low and high cases are one standard deviation: about 2 years in 3 land between them, 1 in 3 does not.

## Where each book could be

| Book | Value now | Live so far | End of the review (low / middle / high) | One year (low / middle / high) | Backtest a year → used |
|---|---|---|---|---|---|
| Theme account (all 5) | $100,000 | started 2026-12-09, no full day yet | $91,360 / $104,546 / $119,634 | $91,285 / $119,770 / $157,145 | +32% → +20% |
| T1-musk-ecosystem | $20,000 | started 2026-12-09, no full day yet | $18,168 / $20,979 / $24,225 | $18,172 / $24,280 / $32,442 | +35% → +21% |
| T2-ai-compute-power | $20,000 | started 2026-12-09, no full day yet | $18,469 / $21,036 / $23,961 | $18,888 / $24,552 / $31,914 | +38% → +23% |
| T3-musk-plus-ai | $20,000 | started 2026-12-09, no full day yet | $18,471 / $20,997 / $23,869 | $18,819 / $24,365 / $31,544 | +36% → +22% |
| T4-us-grid | $20,000 | started 2026-12-09, no full day yet | $18,510 / $20,800 / $23,373 | $18,541 / $23,451 / $29,661 | +27% → +17% |
| T5-space | $20,000 | started 2026-12-09, no full day yet | $17,420 / $20,728 / $24,664 | $16,291 / $23,123 / $32,821 | +23% → +16% |
| Long-term account (CORE) | | no CORE run since 9 Dec yet | | | +10% → +9% |

For comparison, $100,000 in the S&P 500 on the same method: $95,928 / $111,467 / $129,522 in a year (backtest +15% a year → +11% used).

## Theme account: actual and the next six months

```chart
type: line
labels: ['2026-12-09', '+1m', '+2m', '+3m', '+4m', '+5m', '+6m']
series:
  - title: Actual
    data: [100000, null, null, null, null, null, null]
  - title: Middle case
    data: [100000, 101515, 103052, 104613, 106198, 107807, 109440]
  - title: Low case
    data: [100000, 93860, 92237, 91330, 90786, 90471, 90317]
  - title: High case
    data: [100000, 109794, 115136, 119829, 124227, 128464, 132611]
tension: 0.2
width: 100%
labelColors: true
fill: false
beginAtZero: false
spanGaps: true
```

## How it is made

- Values: the theme account's own record (`state/firm/themes_live.json`) and the long-term account's equity (`state/equity.csv`), both from Alpaca paper.
- Backtests: `state/firm/equities.json` (theme baskets and S&P 500, 2016 to the latest month end) and the firm research run (F3-rotation-top3, the CORE rule).
- Live pace appears after 20 trading days; before that a few days say nothing.
- The long-term account is shown from 9 Dec 2026, when CORE was approved for paper.
