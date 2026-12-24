---
categories:
  - "[[Bot docs]]"
date: 2026-12-24
tags: [firm, projections, experimental]
generated: firm/projections.py
---
# Projections (paper books)

Updated 2026-12-24 by the nightly firm run. The firm's 13-week review ends 2027-03-10. That isn't the real-money quarter: [[00 - Go-Live Check]] says where that stands.

> [!warning] These are ranges, not promises
> Every book here failed the firm's research gate. Backtests are flattered by hindsight, so the middle case
> takes each backtest's yearly return halfway toward the stock market's long-run 8%.
> The low and high cases are one standard deviation: about 2 years in 3 land between them, 1 in 3 does not.

## Where each book could be

| Book | Value now | Live so far | End of the review (low / middle / high) | One year (low / middle / high) | Backtest a year → used |
|---|---|---|---|---|---|
| Theme account (all 5) | $105,886 | +5.9% in 5 days (too early for a pace) | $97,127 / $109,936 / $124,435 | $96,659 / $126,820 / $166,393 | +32% → +20% |
| T1-musk-ecosystem | $21,262 | +6.3% in 5 days (too early for a pace) | $19,397 / $22,138 / $25,266 | $19,319 / $25,813 / $34,488 | +35% → +21% |
| T2-ai-compute-power | $21,860 | +9.3% in 5 days (too early for a pace) | $20,241 / $22,813 / $25,712 | $20,644 / $26,835 / $34,882 | +38% → +23% |
| T3-musk-plus-ai | $21,609 | +8.0% in 5 days (too early for a pace) | $20,013 / $22,515 / $25,330 | $20,334 / $26,325 / $34,081 | +36% → +22% |
| T4-us-grid | $20,577 | +2.9% in 5 days (too early for a pace) | $19,108 / $21,270 / $23,675 | $19,076 / $24,127 / $30,516 | +27% → +17% |
| T5-space | $20,678 | +3.4% in 5 days (too early for a pace) | $18,165 / $21,312 / $25,003 | $16,843 / $23,907 / $33,933 | +23% → +16% |
| Long-term account (CORE) | $91,389 | -0.3% in 2 days (too early for a pace) | $88,932 / $93,038 / $97,333 | $90,208 / $99,589 / $109,947 | +10% → +9% |

For comparison, $100,000 in the S&P 500 on the same method: $95,932 / $111,467 / $129,517 in a year (backtest +15% a year → +11% used).

## Theme account: actual and the next six months

```chart
type: line
labels: ['2026-12-09', '2026-12-10', '2026-12-11', '2026-12-22', '2026-12-23', '+1m', '+2m', '+3m', '+4m', '+5m', '+6m']
series:
  - title: Actual
    data: [100000, 97608, 96984, 106250, 105886, null, null, null, null, null, null]
  - title: Middle case
    data: [null, null, null, null, 105886, 107490, 109118, 110771, 112449, 114152, 115881]
  - title: Low case
    data: [null, null, null, null, 105886, 99385, 97667, 96706, 96130, 95797, 95634]
  - title: High case
    data: [null, null, null, null, 105886, 116256, 121913, 126882, 131538, 136025, 140415]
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
