---
categories:
  - "[[Bot docs]]"
tags: [firm, office]
cssclasses: [wide-page]
---
# Basilica of the Firm

The firm at work, animated, redrawn after every run (weekdays after the US close) and brought into the vault within minutes. Read-only and paper only: nothing here can trade.

![[Firm Office.svg]]

## The gods of the firm

Who answers to whom, with each agent's latest word.

![[Firm Hierarchy.svg]]

## The cards

In the Firm tab, click any worker in the temple to pop up its card.

![[Cards/CIO.svg|200]]
![[Cards/RISK.svg|200]]
![[Cards/RESEARCH.svg|200]]
![[Cards/EXECUTION.svg|200]]
![[Cards/THEMES.svg|200]]
![[Cards/GUARD.svg|200]]
![[Cards/SKEPTIC.svg|200]]
![[Cards/DATA.svg|200]]
![[Cards/LONG.svg|200]]
![[Cards/DAY.svg|200]]

## The ledger

Paper equity of both bots, from the repo's own records (Charts plugin).

```chart
type: line
labels: ['2026-11-12', '2026-11-13', '2026-11-16', '2026-11-17', '2026-11-18', '2026-11-19', '2026-11-20', '2026-11-23', '2026-11-24', '2026-11-25', '2026-11-26', '2026-11-27', '2026-11-30', '2026-12-01', '2026-12-02', '2026-12-03', '2026-12-04', '2026-12-07', '2026-12-08', '2026-12-09', '2026-12-10', '2026-12-11', '2026-12-14', '2026-12-22', '2026-12-23', '2026-12-24', '2026-12-28', '2026-12-29', '2026-12-30', '2026-12-31']
series:
  - title: Long-term bot
    data: [99989.15, 99470.61, 99230.92, 97159.32, 96244.06, 95888.87, 93690.08, 95020.75, 94050.58, 92968.31, 94848.32, 95944.05, 96242.06, 97191.65, null, 91728.11, 91951.03, 91793.16, 91797.40, null, null, null, null, 91629.39, 91388.78, 91908.22, 91753.62, 91608.53, 90826.46, 91042.60]
  - title: Day-trader bot
    data: [null, null, null, 100235.60, 99957.04, 100663.44, 100361.59, 99917.63, 98799.79, 98236.05, null, null, 97468.65, null, 97465.68, 98546.46, 98285.27, 98281.36, 98281.36, 98281.36, 98281.36, 98281.36, 98281.36, 98281.36, 98281.36, null, 98472.71, 98408.30, 98319.61, 98260.61]
tension: 0.25
width: 100%
labelColors: true
fill: false
beginAtZero: false
spanGaps: true
```

| Date | Long-term bot | Day-trader bot |
|---|---|---|
| 2026-12-31 | $91,043 | $98,261 |
| 2026-12-30 | $90,826 | $98,320 |
| 2026-12-29 | $91,609 | $98,408 |
| 2026-12-28 | $91,754 | $98,473 |
| 2026-12-24 | $91,908 |  |
| 2026-12-23 | $91,389 | $98,281 |
| 2026-12-22 | $91,629 | $98,281 |
| 2026-12-14 |  | $98,281 |
| 2026-12-11 |  | $98,281 |
| 2026-12-10 |  | $98,281 |

## Weekly reports

```dataview
TABLE file.mtime AS "Updated" FROM "Bot/Quant Firm/Weekly"
SORT file.name DESC
```
