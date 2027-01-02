---
categories:
  - "[[Bot docs]]"
date: 2027-01-02
tags: [firm, projections, experimental]
generated: firm/projections.py
---
# Projections (paper books)

Updated 2027-01-02 by the nightly firm run. The firm's 13-week review ends 2027-03-10. That isn't the real-money quarter: [[00 - Go-Live Check]] says where that stands.

> [!warning] These are ranges, not promises
> Every book here failed the firm's research gate. Backtests are flattered by hindsight, so the middle case
> takes each backtest's yearly return halfway toward the stock market's long-run 8%.
> The low and high cases are one standard deviation: about 2 years in 3 land between them, 1 in 3 does not.

## Where each book could be

| Book | Value now | Live so far | End of the review (low / middle / high) | One year (low / middle / high) | Backtest a year → used |
|---|---|---|---|---|---|
| Theme account (all 5) | $103,232 | +3.2% in 10 days (too early for a pace) | $94,988 / $106,705 / $119,867 | $94,236 / $123,641 / $162,221 | +32% → +20% |
| T1-musk-ecosystem | $21,140 | +5.7% in 10 days (too early for a pace) | $19,349 / $21,905 / $24,800 | $19,208 / $25,664 / $34,290 | +35% → +21% |
| T2-ai-compute-power | $21,323 | +6.6% in 10 days (too early for a pace) | $19,787 / $22,140 / $24,772 | $20,137 / $26,175 / $34,025 | +38% → +23% |
| T3-musk-plus-ai | $21,252 | +6.3% in 10 days (too early for a pace) | $19,728 / $22,036 / $24,613 | $19,998 / $25,890 / $33,518 | +36% → +22% |
| T4-us-grid | $20,630 | +3.1% in 10 days (too early for a pace) | $19,208 / $21,241 / $23,489 | $19,125 / $24,189 / $30,595 | +27% → +17% |
| T5-space | $19,348 | -3.3% in 10 days (too early for a pace) | $17,102 / $19,870 / $23,086 | $15,760 / $22,370 / $31,751 | +23% → +16% |
| Long-term account (CORE) | $91,043 | -0.6% in 7 days (too early for a pace) | $88,641 / $92,491 / $96,509 | $89,846 / $99,225 / $109,582 | +10% → +9% |

For comparison, $100,000 in the S&P 500 on the same method: $95,932 / $111,467 / $129,517 in a year (backtest +15% a year → +11% used).

## Theme account: actual and the next six months

```chart
type: line
labels: ['2026-12-09', '2026-12-10', '2026-12-11', '2026-12-22', '2026-12-23', '2026-12-24', '2026-12-28', '2026-12-29', '2026-12-30', '2026-12-31', '+1m', '+2m', '+3m', '+4m', '+5m', '+6m']
series:
  - title: Actual
    data: [100000, 97608, 96984, 106250, 105886, 107583, 105955, 107006, 105238, 103232, null, null, null, null, null, null]
  - title: Middle case
    data: [null, null, null, null, null, null, null, null, null, 103232, 104795, 106383, 107994, 109630, 111290, 112976]
  - title: Low case
    data: [null, null, null, null, null, null, null, null, null, 103232, 96893, 95218, 94282, 93720, 93395, 93237]
  - title: High case
    data: [null, null, null, null, null, null, null, null, null, 103232, 113342, 118856, 123701, 128240, 132615, 136895]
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
