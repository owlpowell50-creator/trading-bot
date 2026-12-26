---
categories:
  - "[[Research]]"
tags: [volatility, options, research-only]
updated: 2026-12-25
---

# Implied volatility surface (SPY, QQQ)

> [!info] Context only, research only
> Built every weekday after the close from the free Alpaca indicative options feed (delayed 15 minutes, quotes modified), by inverting Black-Scholes on out-of-the-money mid prices. It trades nothing and no bot reads it. Code: `tools/volsurface` (PLAYBOOK section 45). Part B findings: [[Volatility Premium Findings]].

## Latest: 2026-12-25

| | Spot | ATM vol 30d | ATM vol 1y | Put skew 30d (90% minus ATM) | Term slope (1y minus 30d) | Expiries | Contracts used | Matches Alpaca's own IV (median gap) |
|---|---|---|---|---|---|---|---|---|
| SPY | 740.08 | 12.0% | 17.2% | +10.0 pts | +5.3 pts | 27 | 3148 of 8648 | +0.34 pts |
| QQQ | 679.83 | 17.7% | 23.5% | +8.4 pts | +5.8 pts | 25 | 2619 of 6966 | +0.06 pts |

Drag-to-rotate 3D view with hover values and table views: [IV Surface.html](IV%20Surface.html)

### SPY

![[charts/SPY-surface.svg]]

![[charts/SPY-skew.svg]]

### QQQ

![[charts/QQQ-surface.svg]]

![[charts/QQQ-skew.svg]]

### Term structure

![[charts/term-structure.svg]]

## History (last 20 rows)

| Date | | ATM 30d | ATM 1y | Put skew 30d | Slope |
|---|---|---|---|---|---|
| 2026-12-11 | QQQ | 28.1% | 25.3% | +6.7 pts | -2.8 pts |
| 2026-12-11 | SPY | 19.8% | 19.9% | +8.5 pts | +0.1 pts |
| 2026-12-15 | QQQ | 28.8% | 26.3% | +7.8 pts | -2.6 pts |
| 2026-12-15 | SPY | 21.1% | 20.9% | +9.2 pts | -0.1 pts |
| 2026-12-16 | QQQ | 27.3% | 25.8% | +7.0 pts | -1.5 pts |
| 2026-12-16 | SPY | 20.3% | 20.2% | +8.1 pts | -0.0 pts |
| 2026-12-17 | QQQ | 23.9% | 24.7% | +8.4 pts | +0.8 pts |
| 2026-12-17 | SPY | 17.0% | 19.4% | +8.7 pts | +2.4 pts |
| 2026-12-18 | QQQ | 20.2% | 24.3% | +8.7 pts | +4.1 pts |
| 2026-12-18 | SPY | 14.1% | 18.0% | +9.6 pts | +3.8 pts |
| 2026-12-21 | QQQ | 19.0% | 23.5% | +8.8 pts | +4.6 pts |
| 2026-12-21 | SPY | 13.4% | 18.5% | +10.0 pts | +5.1 pts |
| 2026-12-22 | QQQ | 20.0% | 23.9% | +8.6 pts | +3.9 pts |
| 2026-12-22 | SPY | 13.8% | 17.5% | +9.8 pts | +3.7 pts |
| 2026-12-23 | QQQ | 18.0% | 23.1% | +8.7 pts | +5.1 pts |
| 2026-12-23 | SPY | 12.4% | 17.7% | +9.8 pts | +5.4 pts |
| 2026-12-24 | QQQ | 17.2% | 23.5% | +8.4 pts | +6.3 pts |
| 2026-12-24 | SPY | 11.7% | 17.2% | +10.0 pts | +5.6 pts |
| 2026-12-25 | QQQ | 17.7% | 23.5% | +8.4 pts | +5.8 pts |
| 2026-12-25 | SPY | 12.0% | 17.2% | +10.0 pts | +5.3 pts |

## Options level of the paper accounts

Checked 2026-12-26T01:26:07Z (read only, GET /v2/account; only the options fields are kept).

| Account | Approved level | Trading level | Meaning |
|---|---|---|---|
| day trader paper account | 3 | 3 | level 2 plus spreads (multi-leg, defined risk) |
| long-term paper account | 3 | 3 | level 2 plus spreads (multi-leg, defined risk) |

Alpaca's levels: 0 disabled; 1 covered calls and cash-secured puts; 2 adds buying calls and puts; 3 adds call and put spreads (Alpaca's options trading overview, linked in [[Volatility Premium Findings]]). Changing a level is an account change only the owner makes.

## Method

1. Forward and discount per expiry from put-call parity: a straight line through call minus put mid prices of strikes within 10% of spot (no rate or dividend assumed). Fallback: 4% rate and the pair nearest the money.
2. Quotes dropped before any inversion: no bid, crossed, under 2 days to expiry, mid under $0.05, spread over 50% of mid, mid at or below intrinsic or above the no-arbitrage bound. In-the-money contracts are skipped (American early exercise; the out-of-the-money side carries the same information).
3. Implied vol by Newton-Raphson from a Brenner-Subrahmanyam start, inside a bracket, bisection when a Newton step leaves it; none when no vol from 0.5% to 500% reproduces the mid.
4. Grid: moneyness ln(K/F) from -0.30 to +0.20 and tenors 7 days to 1 year, linear in strike, linear in total variance across expiries, never extrapolated.

> [!warning] Limits
> The free feed is indicative (delayed and modified), so a mid can sit away from the real market, mostly in far strikes. The European formula on American options adds a small error (about 2% of an out-of-the-money SPY put's value 3 months out, per the binomial cross-check). Nothing here is a forecast.

Related: [[Volatility Premium Findings]] · [[00 - Research Loop]]
