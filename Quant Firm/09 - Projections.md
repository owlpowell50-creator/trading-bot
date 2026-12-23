---
categories:
  - "[[Bot docs]]"
date: 2026-12-23
tags: [firm, projections, experimental]
generated: firm/projections.py
---
# Projections (paper books)

Updated 2026-12-23 by the nightly firm run. The firm's 13-week review ends 2027-03-10. That isn't the real-money quarter: [[00 - Go-Live Check]] says where that stands.

> [!warning] These are ranges, not promises
> Every book here failed the firm's research gate. Backtests are flattered by hindsight, so the middle case
> takes each backtest's yearly return halfway toward the stock market's long-run 8%.
> The low and high cases are one standard deviation: about 2 years in 3 land between them, 1 in 3 does not.

## Where each book could be

| Book | Value now | Live so far | End of the review (low / middle / high) | One year (low / middle / high) | Backtest a year → used |
|---|---|---|---|---|---|
| Theme account (all 5) | $106,250 | +6.2% in 4 days (too early for a pace) | $97,430 / $110,369 / $125,026 | $96,991 / $127,256 / $166,964 | +32% → +20% |
| T1-musk-ecosystem | $21,050 | +5.2% in 4 days (too early for a pace) | $19,196 / $21,928 / $25,048 | $19,126 / $25,555 / $34,144 | +35% → +21% |
| T2-ai-compute-power | $21,740 | +8.7% in 4 days (too early for a pace) | $20,125 / $22,701 / $25,606 | $20,531 / $26,688 / $34,691 | +38% → +23% |
| T3-musk-plus-ai | $21,438 | +7.2% in 4 days (too early for a pace) | $19,850 / $22,348 / $25,162 | $20,172 / $26,116 / $33,810 | +36% → +22% |
| T4-us-grid | $20,673 | +3.4% in 4 days (too early for a pace) | $19,192 / $21,378 / $23,813 | $19,165 / $24,239 / $30,658 | +27% → +17% |
| T5-space | $21,537 | +7.7% in 4 days (too early for a pace) | $18,908 / $22,206 / $26,080 | $17,543 / $24,900 / $35,343 | +23% → +16% |
| Long-term account (CORE) | $91,629 | started 2026-12-22, no full day yet | $89,161 / $93,304 / $97,641 | $90,445 / $99,851 / $110,236 | +10% → +9% |

For comparison, $100,000 in the S&P 500 on the same method: $95,932 / $111,467 / $129,517 in a year (backtest +15% a year → +11% used).

## Theme account: actual and the next six months

```chart
type: line
labels: ['2026-12-09', '2026-12-10', '2026-12-11', '2026-12-22', '+1m', '+2m', '+3m', '+4m', '+5m', '+6m']
series:
  - title: Actual
    data: [100000, 97608, 96984, 106250, null, null, null, null, null, null]
  - title: Middle case
    data: [null, null, null, 106250, 107859, 109493, 111152, 112835, 114544, 116280]
  - title: Low case
    data: [null, null, null, 106250, 99726, 98002, 97038, 96460, 96126, 95963]
  - title: High case
    data: [null, null, null, 106250, 116656, 122331, 127318, 131990, 136492, 140898]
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
