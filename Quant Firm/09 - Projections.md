---
categories:
  - "[[Bot docs]]"
date: 2026-12-29
tags: [firm, projections, experimental]
generated: firm/projections.py
---
# Projections (paper books)

Updated 2026-12-29 by the nightly firm run. The firm's 13-week review ends 2027-03-10. That isn't the real-money quarter: [[00 - Go-Live Check]] says where that stands.

> [!warning] These are ranges, not promises
> Every book here failed the firm's research gate. Backtests are flattered by hindsight, so the middle case
> takes each backtest's yearly return halfway toward the stock market's long-run 8%.
> The low and high cases are one standard deviation: about 2 years in 3 land between them, 1 in 3 does not.

## Where each book could be

| Book | Value now | Live so far | End of the review (low / middle / high) | One year (low / middle / high) | Backtest a year → used |
|---|---|---|---|---|---|
| Theme account (all 5) | $105,955 | +6.0% in 7 days (too early for a pace) | $97,353 / $109,737 / $123,695 | $96,722 / $126,903 / $166,501 | +32% → +20% |
| T1-musk-ecosystem | $21,495 | +7.5% in 7 days (too early for a pace) | $19,644 / $22,321 / $25,363 | $19,531 / $26,096 / $34,867 | +35% → +21% |
| T2-ai-compute-power | $21,969 | +9.8% in 7 days (too early for a pace) | $20,366 / $22,862 / $25,665 | $20,747 / $26,969 / $35,056 | +38% → +23% |
| T3-musk-plus-ai | $21,759 | +8.8% in 7 days (too early for a pace) | $20,177 / $22,610 / $25,337 | $20,475 / $26,507 / $34,317 | +36% → +22% |
| T4-us-grid | $21,117 | +5.6% in 7 days (too early for a pace) | $19,638 / $21,781 / $24,157 | $19,577 / $24,760 / $31,317 | +27% → +17% |
| T5-space | $19,922 | -0.4% in 7 days (too early for a pace) | $17,560 / $20,492 / $23,914 | $16,228 / $23,033 / $32,693 | +23% → +16% |
| Long-term account (CORE) | $91,754 | +0.1% in 4 days (too early for a pace) | $89,307 / $93,301 / $97,474 | $90,551 / $99,998 / $110,430 | +10% → +9% |

For comparison, $100,000 in the S&P 500 on the same method: $95,932 / $111,467 / $129,517 in a year (backtest +15% a year → +11% used).

## Theme account: actual and the next six months

```chart
type: line
labels: ['2026-12-09', '2026-12-10', '2026-12-11', '2026-12-22', '2026-12-23', '2026-12-24', '2026-12-28', '+1m', '+2m', '+3m', '+4m', '+5m', '+6m']
series:
  - title: Actual
    data: [100000, 97608, 96984, 106250, 105886, 107583, 105955, null, null, null, null, null, null]
  - title: Middle case
    data: [null, null, null, null, null, null, 105955, 107560, 109189, 110843, 112522, 114226, 115957]
  - title: Low case
    data: [null, null, null, null, null, null, 105955, 99449, 97730, 96769, 96193, 95859, 95696]
  - title: High case
    data: [null, null, null, null, null, null, 105955, 116332, 121992, 126964, 131624, 136113, 140506]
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
