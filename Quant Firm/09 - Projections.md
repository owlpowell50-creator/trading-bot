---
categories:
  - "[[Bot docs]]"
date: 2026-12-30
tags: [firm, projections, experimental]
generated: firm/projections.py
---
# Projections (paper books)

Updated 2026-12-30 by the nightly firm run. The firm's 13-week review ends 2027-03-10. That isn't the real-money quarter: [[00 - Go-Live Check]] says where that stands.

> [!warning] These are ranges, not promises
> Every book here failed the firm's research gate. Backtests are flattered by hindsight, so the middle case
> takes each backtest's yearly return halfway toward the stock market's long-run 8%.
> The low and high cases are one standard deviation: about 2 years in 3 land between them, 1 in 3 does not.

## Where each book could be

| Book | Value now | Live so far | End of the review (low / middle / high) | One year (low / middle / high) | Backtest a year → used |
|---|---|---|---|---|---|
| Theme account (all 5) | $107,006 | +7.0% in 8 days (too early for a pace) | $98,353 / $110,770 / $124,755 | $97,681 / $128,161 / $168,152 | +32% → +20% |
| T1-musk-ecosystem | $21,594 | +8.0% in 8 days (too early for a pace) | $19,742 / $22,412 / $25,443 | $19,621 / $26,216 / $35,027 | +35% → +21% |
| T2-ai-compute-power | $22,132 | +10.7% in 8 days (too early for a pace) | $20,522 / $23,019 / $25,820 | $20,901 / $27,169 / $35,317 | +38% → +23% |
| T3-musk-plus-ai | $21,884 | +9.4% in 8 days (too early for a pace) | $20,299 / $22,728 / $25,448 | $20,593 / $26,660 / $34,515 | +36% → +22% |
| T4-us-grid | $21,036 | +5.2% in 8 days (too early for a pace) | $19,568 / $21,687 / $24,036 | $19,501 / $24,665 / $31,196 | +27% → +17% |
| T5-space | $20,527 | +2.6% in 8 days (too early for a pace) | $18,106 / $21,106 / $24,603 | $16,720 / $23,733 / $33,686 | +23% → +16% |
| Long-term account (CORE) | $91,609 | -0.0% in 5 days (too early for a pace) | $89,172 / $93,132 / $97,267 | $90,407 / $99,840 / $110,257 | +10% → +9% |

For comparison, $100,000 in the S&P 500 on the same method: $95,932 / $111,467 / $129,517 in a year (backtest +15% a year → +11% used).

## Theme account: actual and the next six months

```chart
type: line
labels: ['2026-12-09', '2026-12-10', '2026-12-11', '2026-12-22', '2026-12-23', '2026-12-24', '2026-12-28', '2026-12-29', '+1m', '+2m', '+3m', '+4m', '+5m', '+6m']
series:
  - title: Actual
    data: [100000, 97608, 96984, 106250, 105886, 107583, 105955, 107006, null, null, null, null, null, null]
  - title: Middle case
    data: [null, null, null, null, null, null, null, 107006, 108627, 110272, 111943, 113638, 115360, 117107]
  - title: Low case
    data: [null, null, null, null, null, null, null, 107006, 100436, 98700, 97729, 97147, 96810, 96646]
  - title: High case
    data: [null, null, null, null, null, null, null, 107006, 117486, 123202, 128224, 132929, 137464, 141900]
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
