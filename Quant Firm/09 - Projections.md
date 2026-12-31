---
categories:
  - "[[Bot docs]]"
date: 2026-12-31
tags: [firm, projections, experimental]
generated: firm/projections.py
---
# Projections (paper books)

Updated 2026-12-31 by the nightly firm run. The firm's 13-week review ends 2027-03-10. That isn't the real-money quarter: [[00 - Go-Live Check]] says where that stands.

> [!warning] These are ranges, not promises
> Every book here failed the firm's research gate. Backtests are flattered by hindsight, so the middle case
> takes each backtest's yearly return halfway toward the stock market's long-run 8%.
> The low and high cases are one standard deviation: about 2 years in 3 land between them, 1 in 3 does not.

## Where each book could be

| Book | Value now | Live so far | End of the review (low / middle / high) | One year (low / middle / high) | Backtest a year → used |
|---|---|---|---|---|---|
| Theme account (all 5) | $105,238 | +5.2% in 9 days (too early for a pace) | $96,763 / $108,887 / $122,529 | $96,067 / $126,044 / $165,374 | +32% → +20% |
| T1-musk-ecosystem | $21,429 | +7.1% in 9 days (too early for a pace) | $19,598 / $22,229 / $25,212 | $19,471 / $26,015 / $34,759 | +35% → +21% |
| T2-ai-compute-power | $21,862 | +9.3% in 9 days (too early for a pace) | $20,277 / $22,726 / $25,470 | $20,646 / $26,838 / $34,886 | +38% → +23% |
| T3-musk-plus-ai | $21,678 | +8.4% in 9 days (too early for a pace) | $20,113 / $22,502 / $25,174 | $20,398 / $26,409 / $34,190 | +36% → +22% |
| T4-us-grid | $20,903 | +4.5% in 9 days (too early for a pace) | $19,450 / $21,541 / $23,857 | $19,378 / $24,510 / $31,000 | +27% → +17% |
| T5-space | $19,734 | -1.3% in 9 days (too early for a pace) | $17,419 / $20,282 / $23,617 | $16,074 / $22,816 / $32,384 | +23% → +16% |
| Long-term account (CORE) | $90,826 | -0.9% in 6 days (too early for a pace) | $88,417 / $92,315 / $96,384 | $89,635 / $98,988 / $109,316 | +10% → +9% |

For comparison, $100,000 in the S&P 500 on the same method: $95,932 / $111,467 / $129,517 in a year (backtest +15% a year → +11% used).

## Theme account: actual and the next six months

```chart
type: line
labels: ['2026-12-09', '2026-12-10', '2026-12-11', '2026-12-22', '2026-12-23', '2026-12-24', '2026-12-28', '2026-12-29', '2026-12-30', '+1m', '+2m', '+3m', '+4m', '+5m', '+6m']
series:
  - title: Actual
    data: [100000, 97608, 96984, 106250, 105886, 107583, 105955, 107006, 105238, null, null, null, null, null, null]
  - title: Middle case
    data: [null, null, null, null, null, null, null, null, 105238, 106832, 108450, 110093, 111761, 113454, 115172]
  - title: Low case
    data: [null, null, null, null, null, null, null, null, 105238, 98777, 97069, 96114, 95542, 95210, 95049]
  - title: High case
    data: [null, null, null, null, null, null, null, null, 105238, 115545, 121167, 126105, 130733, 135192, 139556]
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
