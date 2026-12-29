---
categories:
  - "[[Bot docs]]"
date: 2026-12-26
tags: [firm, projections, experimental]
generated: firm/projections.py
---
# Projections (paper books)

<!-- old-page warning, written by tools/front_page.py -->
> [!warning] Out of date. Last written 26 Dec 2026, so the numbers below are old.
> Today's numbers are in [[00 - Start Here]].

Updated 2026-12-26 by the nightly firm run. The firm's 13-week review ends 2027-03-10. That isn't the real-money quarter: [[00 - Go-Live Check]] says where that stands.

> [!warning] These are ranges, not promises
> Every book here failed the firm's research gate. Backtests are flattered by hindsight, so the middle case
> takes each backtest's yearly return halfway toward the stock market's long-run 8%.
> The low and high cases are one standard deviation: about 2 years in 3 land between them, 1 in 3 does not.

## Where each book could be

| Book | Value now | Live so far | End of the review (low / middle / high) | One year (low / middle / high) | Backtest a year → used |
|---|---|---|---|---|---|
| Theme account (all 5) | $107,583 | +7.6% in 6 days (too early for a pace) | $98,748 / $111,588 / $126,097 | $98,208 / $128,852 / $169,059 | +32% → +20% |
| T1-musk-ecosystem | $21,820 | +9.1% in 6 days (too early for a pace) | $19,919 / $22,694 / $25,856 | $19,826 / $26,489 / $35,393 | +35% → +21% |
| T2-ai-compute-power | $22,229 | +11.1% in 6 days (too early for a pace) | $20,591 / $23,171 / $26,075 | $20,992 / $27,287 / $35,470 | +38% → +23% |
| T3-musk-plus-ai | $22,044 | +10.2% in 6 days (too early for a pace) | $20,426 / $22,944 / $25,772 | $20,743 / $26,855 / $34,767 | +36% → +22% |
| T4-us-grid | $21,084 | +5.4% in 6 days (too early for a pace) | $19,590 / $21,775 / $24,204 | $19,546 / $24,722 / $31,268 | +27% → +17% |
| T5-space | $20,634 | +3.2% in 6 days (too early for a pace) | $18,150 / $21,250 / $24,878 | $16,807 / $23,856 / $33,861 | +23% → +16% |
| Long-term account (CORE) | $91,908 | +0.3% in 3 days (too early for a pace) | $89,439 / $93,524 / $97,796 | $90,704 / $100,166 / $110,615 | +10% → +9% |

For comparison, $100,000 in the S&P 500 on the same method: $95,932 / $111,467 / $129,517 in a year (backtest +15% a year → +11% used).

## Theme account: actual and the next six months

```chart
type: line
labels: ['2026-12-09', '2026-12-10', '2026-12-11', '2026-12-22', '2026-12-23', '2026-12-24', '+1m', '+2m', '+3m', '+4m', '+5m', '+6m']
series:
  - title: Actual
    data: [100000, 97608, 96984, 106250, 105886, 107583, null, null, null, null, null, null]
  - title: Middle case
    data: [null, null, null, null, null, 107583, 109213, 110867, 112546, 114251, 115982, 117738]
  - title: Low case
    data: [null, null, null, null, null, 107583, 100978, 99232, 98256, 97671, 97332, 97167]
  - title: High case
    data: [null, null, null, null, null, 107583, 118119, 123866, 128915, 133646, 138205, 142665]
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
