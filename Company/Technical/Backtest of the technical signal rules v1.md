---
categories:
  - "[[Research]]"
type: backtest
rule_version: ta-signal@1
protocol: TA-HISTORY-PROTOCOL-1
generated: 2026-12-05T14:48:09Z
supported: false
---

# Backtest ta-signal@1: the Technical Market Analyst's signal rules

> [!warning] Research only
> A point-in-time replay on today's S&P 500 members. Historically supported is not validated, and nothing here changes what a bot trades. The protocol was written to the signal log before the replay ran.

**Headline.** 2329 BUY candidates, 1547 trades with a result: mean -0.0035 R net of costs (p 0.939, Holm 1); 20-session excess over the same-date universe -0.0038 (p 0.999, Holm 1). NOT historically supported by the pre-registered bar. Weekly condition not shown to add value (P5: p 0.865, Holm 1); sell rule not shown to be informative (P4: p 0.98, Holm 1).

Window 2016-01-01 to 2026-11-27, 569 weekly sample dates, 215056 stock-weeks (502 symbols, data: Alpaca Market Data v2).

## Pre-registered tests (Holm-Bonferroni, family-wise 5%)

| id | test | clusters | mean | t | p | Holm p | rejects |
|---|---|---|---|---|---|---|---|
| P1 | BUY: mean net R per triggered trade > 0 | 408 | -0.08594 | -1.548 | 0.938815 | 1.0 | no |
| P2 | BUY: 20-session return minus the same-date universe mean > 0 | 456 | -0.00754 | -3.18 | 0.999212 | 1.0 | no |
| P3 | BUY: 60-session return minus the same-date universe mean > 0 | 450 | -0.00978 | -2.603 | 0.995226 | 1.0 | no |
| P4 | SELL/REDUCE (hypothetical holdings): 20-session return minus the same-date universe mean < 0 | 505 | 0.00285 | 2.051 | 0.979606 | 1.0 | no |
| P5 | timeframe agreement: daily-only candidates, mean net R with the weekly trend bullish minus with it not bullish > 0 | 408 vs 198 | -0.14394 | -1.107 | 0.86537 | 1.0 | no |
| P6 | timeframe agreement: the same difference for the 20-session excess return > 0 | 456 vs 257 | -0.00597 | -1.137 | 0.871844 | 1.0 | no |

## BUY candidates as trades

- 2329 signals, 1624 triggered, 1547 with a result; outcomes {'AMBIGUOUS': 72, 'EXPIRED': 705, 'OPEN': 5, 'STOPPED': 818, 'STOPPED (gap)': 137, 'TARGET 1': 253, 'TARGET 1 (gap)': 47, 'TIME EXIT': 292}
- mean -0.0035 R net (95% interval [-0.1458, 0.1289]), median -1.048, win share 0.3478, target 1 before the stop 0.239
- at double costs -0.0698 R; mean cost 0.0663 R; planned reward-to-risk 2.7663
- worst sequential drawdown -89.85 R, worst month -23.07 R; mean adverse excursion -1.095 R (0.6283 beyond 1 R)
- false breakouts (stopped within 3 sessions): {'triggered_breakouts': 328, 'stopped_within_3_sessions': 82, 'share': 0.25}
- design 2016-2020: -0.0115 R on 637 trades; out of sample 2021-2026: 0.0021 R on 910

## Holding periods (close to close after the signal)

| sessions | BUY mean | BUY minus universe | BUY minus SPY | SELL minus universe | universe | SPY |
|---|---|---|---|---|---|---|
| 5 | 0.0008 | -0.0012 | -0.0009 | 0.0014 | 0.0029 | 0.003 |
| 20 | 0.0021 | -0.0038 | -0.0041 | 0.005 | 0.0114 | 0.012 |
| 60 | 0.0225 | -0.0059 | -0.0069 | 0.006 | 0.0342 | 0.0369 |

## Does the weekly chart add anything? (daily-only candidates split by the weekly trend)

- weekly bullish: 1547 trades, mean -0.0035 R, 20-session excess -0.0038
- weekly not bullish: 287 trades, mean 0.0451 R, 20-session excess -0.005

## Stability (descriptive, tests nothing)

### By year

| group | signals | trades | mean net R | 20-session excess |
|---|---|---|---|---|
| 2017 | 254 | 187 | 0.2397 | -0.0029 |
| 2018 | 224 | 156 | -0.5671 | -0.0035 |
| 2019 | 232 | 153 | 0.2206 | -0.0117 |
| 2020 | 210 | 141 | 0.0184 | -0.013 |
| 2021 | 394 | 277 | 0.1428 | -0.0029 |
| 2022 | 134 | 76 | -0.4003 | 0.0052 |
| 2023 | 181 | 116 | 0.039 | 0.0025 |
| 2024 | 299 | 197 | 0.1531 | 0.0003 |
| 2025 | 207 | 127 | -0.2586 | -0.0084 |
| 2026 | 194 | 117 | -0.0772 | -0.0006 |

### By market trend (SPY vs its 200-day average)

| group | signals | trades | mean net R | 20-session excess |
|---|---|---|---|---|
| bear | 95 | 70 | -0.4509 | -0.0277 |
| bull | 2107 | 1402 | 0.0052 | -0.0033 |
| sideways | 127 | 75 | 0.2511 | 0.0063 |

### By volatility (method R1)

| group | signals | trades | mean net R | 20-session excess |
|---|---|---|---|---|
| high | 413 | 274 | -0.2069 | -0.0051 |
| low | 619 | 421 | 0.0791 | -0.0032 |
| normal | 1297 | 852 | 0.0211 | -0.0036 |

### By trigger

| group | signals | trades | mean net R | 20-session excess |
|---|---|---|---|---|
| breakout | 416 | 283 | 0.1416 | -0.0034 |
| pullback | 1913 | 1264 | -0.036 | -0.0038 |

### By sector

| group | signals | trades | mean net R | 20-session excess |
|---|---|---|---|---|
| Communication Services | 87 | 57 | 0.5329 | 0.0027 |
| Consumer Discretionary | 188 | 126 | -0.1374 | -0.0101 |
| Consumer Staples | 157 | 109 | -0.0548 | -0.0039 |
| Energy | 83 | 59 | 0.1136 | 0.0153 |
| Financials | 408 | 275 | -0.0764 | -0.0099 |
| Health Care | 295 | 189 | -0.1802 | -0.0024 |
| Industrials | 396 | 260 | 0.0455 | -0.0085 |
| Information Technology | 326 | 218 | 0.2826 | -0.0003 |
| Materials | 83 | 59 | -0.1853 | 0.014 |
| Real Estate | 140 | 87 | 0.2812 | 0.0008 |
| Utilities | 166 | 108 | -0.4728 | -0.0047 |

## Caveats

- survivorship bias: today's S&P 500 members only (from their date added); companies that left the index are missing
- every window has now been looked at once: a later rule version cannot reuse it as unseen data
- daily bars cannot order a stop and a target touched on the same day: those trades are AMBIGUOUS and excluded from R
- costs are a flat 20 bp round trip; no borrow, no taxes, no market impact beyond that
- signals of the same week are averaged before testing; trades can overlap in time (the R drawdown is sequential, not a portfolio)

## Related

- [[Trend-aligned chart buy signals did not beat the average stock]]
- [[00 - Technical Analysis Command Center]]
- [[00 - Trading Opportunity Agent]]
- [[02 - Risk Limits]]
