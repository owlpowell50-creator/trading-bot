---
categories:
  - "[[Research]]"
type: premarket-briefing-latest
date: 2026-12-18
generated: 2026-12-18T17:46:22+00:00
source: bot/premarket (workflow premarket.yml)
tags:
  - premarket
  - briefing
---
# Pre-market briefing (latest: 2026-12-18)

> [!info] Context only. This briefing never trades, never changes a strategy, a risk limit, a stop or a switch, and is not a recommendation.
> Built 2026-12-18T17:46:22+00:00 from daily bars through 2026-12-17 (Alpaca daily bars (SIP, adjusted)). Times are New York.

**In one line:** SPY short sideways / medium down / long sideways; breadth 31% above 50-day; high-impact today: Quarterly options and futures expiry (quad witching), S&P 500 and Nasdaq-100 quarterly rebalance, effective after the close (Nasdaq-100 annual reconstitution)

**Market regime:** volatile (as of 2026-12-16, hmm; A description of the market at the last close, from the HMM (filtered: no later data). It is not a trading signal; no bot reads it to trade. Regime switching is a strategy change: version gate and the owner's approval first.)

## 1. Trend

Rule: up / down when the move over the window is larger than half a typical move for that window and the close is on the same side of its average; sideways otherwise. Short = 20 sessions, medium = 50, long = 200.

| Symbol | Traded by | Close | Pre-market | Short | Medium | Long |
|---|---|---|---|---|---|---|
| VOO | long-term (US) | 660.95 | 669.55 (+1.3%) | ▶ sideways | ▼ down | ▶ sideways |
| IEFA | long-term (INTL) | 90.75 | 91.16 (+0.4%) | ▶ sideways | ▼ down | ▶ sideways |
| IEF | long-term (BONDS) | 90.84 | 90.95 (+0.1%) | ▶ sideways | ▲ up | ▼ down |
| TLT | long-term (LONGBONDS) | 80.25 | 80.33 (+0.1%) | ▶ sideways | ▲ up | ▼ down |
| VNQ | long-term (REIT) | 95.91 | 96.59 (+0.7%) | ▶ sideways | ▲ up | ▶ sideways |
| GLDM | long-term (GOLD) | 73.23 | 72.31 (-1.3%) | ▶ sideways | ▼ down | ▼ down |
| PDBC | long-term (COMMOD) | 13.05 | 13.05 (+0.0%) | ▶ sideways | ▼ down | ▶ sideways |
| SGOV | long-term (CASH) | 100.25 | 100.29 (+0.0%) | ▲ up | ▲ up | ▲ up |
| SPY | day trader (ORB pair, shadow) | 716.80 | 726.36 (+1.3%) | ▶ sideways | ▼ down | ▶ sideways |
| QQQ | day trader (ORB pair, shadow) | 667.39 | 675.30 (+1.2%) | ▶ sideways | ▼ down | ▶ sideways |
| AAPL | day trader (skill pack watchlist, shadow) | 328.73 | 336.95 (+2.5%) | ▼ down | ▶ sideways | ▲ up |
| MSFT | day trader (skill pack watchlist, shadow) | 439.20 | 448.48 (+2.1%) | ▼ down | ▼ down | ▶ sideways |
| NVDA | day trader (skill pack watchlist, shadow) | 137.77 | 139.16 (+1.0%) | ▶ sideways | ▼ down | ▶ sideways |
| AMZN | day trader (skill pack watchlist, shadow) | 259.43 | 265.19 (+2.2%) | ▶ sideways | ▶ sideways | ▲ up |
| META | day trader (skill pack watchlist, shadow) | 703.80 | 713.92 (+1.4%) | ▲ up | ▶ sideways | ▶ sideways |
| GOOGL | day trader (skill pack watchlist, shadow) | 279.92 | 282.34 (+0.9%) | ▶ sideways | ▼ down | ▶ sideways |
| TSLA | day trader (skill pack watchlist, shadow) | 376.03 | 390.63 (+3.9%) | ▶ sideways | ▶ sideways | ▶ sideways |
| AMD | day trader (skill pack watchlist, shadow) | 507.18 | 512.21 (+1.0%) | ▶ sideways | ▶ sideways | ▲ up |
| AVGO | day trader (skill pack watchlist, shadow) | 389.05 | 391.38 (+0.6%) | ▲ up | ▶ sideways | ▶ sideways |
| NFLX | day trader (skill pack watchlist, shadow) | 60.48 | 61.66 (+1.9%) | ▶ sideways | ▼ down | ▼ down |
| JPM | day trader (skill pack watchlist, shadow) | 300.90 | 305.86 (+1.7%) | ▼ down | ▼ down | ▶ sideways |
| BAC | day trader (skill pack watchlist, shadow) | 46.11 | 46.74 (+1.4%) | ▼ down | ▼ down | ▶ sideways |
| XOM | day trader (skill pack watchlist, shadow) | 150.13 | 153.53 (+2.3%) | ▼ down | ▼ down | ▶ sideways |
| COST | day trader (skill pack watchlist, shadow) | 1,019.70 | 1,038.93 (+1.9%) | ▼ down | ▶ sideways | ▶ sideways |
| WMT | day trader (skill pack watchlist, shadow) | 120.12 | 122.03 (+1.6%) | ▼ down | ▶ sideways | ▶ sideways |
| LLY | day trader (skill pack watchlist, shadow) | 1,325.00 | 1,308.10 (-1.3%) | ▶ sideways | ▶ sideways | ▲ up |
| UNH | day trader (skill pack watchlist, shadow) | 349.16 | 349.39 (+0.1%) | ▶ sideways | ▶ sideways | ▶ sideways |
| V | day trader (skill pack watchlist, shadow) | 423.64 | 430.61 (+1.7%) | ▶ sideways | ▲ up | ▲ up |
| MA | day trader (skill pack watchlist, shadow) | 645.77 | 658.52 (+2.0%) | ▶ sideways | ▲ up | ▲ up |
| ORCL | day trader (skill pack watchlist, shadow) | 120.01 | 120.14 (+0.1%) | ▶ sideways | ▶ sideways | ▶ sideways |
| CRM | day trader (skill pack watchlist, shadow) | 159.24 | 157.59 (-1.0%) | ▼ down | ▼ down | ▶ sideways |
| ADBE | day trader (skill pack watchlist, shadow) | 202.45 | 202.65 (+0.1%) | ▼ down | ▼ down | ▼ down |
| INTC | day trader (skill pack watchlist, shadow) | 58.59 | 58.15 (-0.8%) | ▶ sideways | ▼ down | ▶ sideways |
| MU | day trader (skill pack watchlist, shadow) | 859.81 | 795.09 (-7.5%) | ▲ up | ▶ sideways | ▲ up |
| QCOM | day trader (skill pack watchlist, shadow) | 168.01 | 169.56 (+0.9%) | ▶ sideways | ▶ sideways | ▶ sideways |
| PLTR | day trader (skill pack watchlist, shadow) | 194.80 | 204.42 (+4.9%) | ▲ up | ▶ sideways | ▲ up |
| UBER | day trader (skill pack watchlist, shadow) | 58.93 | 59.78 (+1.5%) | ▼ down | ▼ down | ▼ down |
| DIS | day trader (skill pack watchlist, shadow) | 126.37 | 129.21 (+2.2%) | ▶ sideways | ▲ up | ▲ up |
| BA | day trader (skill pack watchlist, shadow) | 152.20 | 155.82 (+2.4%) | ▼ down | ▼ down | ▼ down |
| CAT | day trader (skill pack watchlist, shadow) | 569.64 | 575.50 (+1.0%) | ▶ sideways | ▼ down | ▶ sideways |

### Sectors and flows

Ranked by 20-day return against SPY. *Flow* is a price-and-volume proxy, not fund-flow data: the last 5 sessions' up-day dollar volume minus down-day dollar volume, in multiples of an average day (50 sessions).

| ETF | Sector | 1 day | 5 days | 20 days | vs SPY 20d | Flow (5d) | Volume vs avg | Trend 20d |
|---|---|---|---|---|---|---|---|---|
| XLC | Communication services | +2.1% | +1.5% | +5.2% | +6.8% | +2.1 | 1.01x | ▲ up |
| XLRE | Real estate | +1.0% | +1.9% | +1.4% | +2.9% | +1.2 | 0.94x | ▶ sideways |
| XLK | Technology | +5.7% | +7.3% | +1.0% | +2.5% | +1.5 | 0.99x | ▶ sideways |
| XLI | Industrials | +2.2% | +0.7% | -0.6% | +0.9% | +1.1 | 1.04x | ▶ sideways |
| XLV | Health care | +0.8% | -1.0% | -1.9% | -0.3% | -1.1 | 1.09x | ▶ sideways |
| XLU | Utilities | +1.8% | -0.4% | -1.9% | -0.4% | +0.9 | 1.08x | ▶ sideways |
| XLY | Consumer discretionary | +1.8% | +0.9% | -3.2% | -1.7% | +0.8 | 0.82x | ▶ sideways |
| XLP | Consumer staples | +0.3% | -2.1% | -3.5% | -1.9% | -2.7 | 0.85x | ▼ down |
| XLF | Financials | +2.0% | -0.8% | -3.9% | -2.3% | -1.6 | 1.38x | ▼ down |
| XLB | Materials | +1.1% | -2.6% | -3.9% | -2.4% | -1.1 | 1.02x | ▼ down |
| XLE | Energy | +2.6% | -5.0% | -4.2% | -2.7% | -2.4 | 1.22x | ▼ down |

### Breadth

Basket: the 64 ETFs and stocks in this briefing (not the whole market). weak: most of the basket is below its 50-day average; equal-weight S&P level with cap-weight over 20 days.

- Above 20 / 50 / 200-day average: 44% / 31% / 39%
- Last session: 57 up, 6 down; at a 52-week high 1, low 0
- Equal-weight minus cap-weight S&P 500 (RSP − SPY), 20 days: +0.2%

## 2. Key levels

Nearest swing resistance above and support below the last close (swings over 120 sessions, merged within half an ATR; touches = swings in the zone), then prior session high / low and the 50 / 200-day averages.

| Symbol | Close | Resistance (touches) | Support (touches) | Prior high / low | 20-day range | SMA 50 / 200 |
|---|---|---|---|---|---|---|
| VOO | 660.95 | 671.00 (2), 677.06 (3) | 631.24 (1) | 661.13 / 647.77 | 631.24–681.44 | 682.94 / 674.29 |
| IEFA | 90.75 | 93.51 (1), 94.55 (8) | 88.65 (1) | 90.81 / 89.62 | 88.39–94.31 | 94.05 / 94.74 |
| IEF | 90.84 | 91.16 (3), 91.43 (2) | 90.81 (3), 90.45 (1) | 91.08 / 90.81 | 89.78–91.88 | 90.29 / 91.19 |
| TLT | 80.25 | 80.48 (3), 81.02 (3) | 80.09 (2), 79.63 (3) | 80.65 / 80.23 | 79.17–82.15 | 80.01 / 81.52 |
| VNQ | 95.91 | 96.58 (3), 97.53 (2) | 95.60 (2), 94.58 (1) | 95.91 / 94.35 | 92.45–97.49 | 94.28 / 94.11 |
| GLDM | 73.23 | 76.36 (2), 78.70 (3) | 67.78 (1) | 73.52 / 72.38 | 67.78–76.17 | 76.96 / 84.99 |
| PDBC | 13.05 | 13.22 (1), 13.57 (3) | 12.88 (1), 12.73 (1) | 13.06 / 12.93 | 12.67–13.56 | 13.95 / 13.50 |
| SGOV | 100.25 | none in 120 sessions | none in 120 sessions | 100.26 / 100.25 | 99.94–100.26 | 99.88 / 98.79 |
| SPY | 716.80 | 727.63 (2), 734.28 (3) | 684.52 (1) | 716.90 / 702.57 | 684.52–738.91 | 740.51 / 731.28 |
| QQQ | 667.39 | 675.98 (2), 686.04 (1) | 658.94 (2), 647.05 (1) | 667.68 / 650.19 | 606.23–676.49 | 679.53 / 686.00 |
| AAPL | 328.73 | 330.56 (1), 335.20 (2) | 325.32 (2), 320.04 (1) | 329.90 / 324.96 | 323.20–359.50 | 345.42 / 309.87 |
| MSFT | 439.20 | 446.13 (1), 476.58 (2) | 404.45 (1), 394.07 (1) | 441.96 / 430.91 | 418.67–526.49 | 502.63 / 447.73 |
| NVDA | 137.77 | 148.56 (1), 159.72 (1) | 124.30 (1) | 138.46 / 130.35 | 118.25–171.23 | 175.69 / 198.62 |
| AMZN | 259.43 | 260.72 (3), 265.61 (4) | 256.83 (3), 249.91 (3) | 260.30 / 253.87 | 235.96–274.00 | 256.39 / 249.48 |
| META | 703.80 | 711.89 (2), 747.03 (1) | 685.02 (1), 647.95 (1) | 712.45 / 687.50 | 558.25–712.45 | 649.41 / 626.79 |
| GOOGL | 279.92 | 295.73 (2), 303.09 (2) | 276.78 (2), 262.53 (1) | 280.85 / 270.91 | 259.00–301.45 | 298.61 / 333.82 |
| TSLA | 376.03 | 386.48 (3), 404.40 (1) | 366.50 (1), 351.69 (2) | 381.13 / 371.08 | 343.60–430.50 | 381.24 / 379.13 |
| AMD | 507.18 | 524.76 (3), 557.76 (3) | 500.38 (2), 488.07 (3) | 509.38 / 471.92 | 370.40–555.01 | 496.19 / 450.78 |
| AVGO | 389.05 | 402.32 (2), 431.94 (1) | 378.38 (2), 369.30 (5) | 389.64 / 368.00 | 278.00–389.64 | 334.16 / 367.21 |
| NFLX | 60.48 | 61.65 (2), 62.71 (1) | 57.93 (1), 56.56 (1) | 60.69 / 59.23 | 56.56–62.71 | 63.10 / 77.82 |
| JPM | 300.90 | 309.18 (1), 324.96 (4) | none in 120 sessions | 301.56 / 293.83 | 288.09–329.91 | 327.02 / 323.73 |
| BAC | 46.11 | 46.56 (1), 48.93 (3) | none in 120 sessions | 46.19 / 45.06 | 43.55–49.04 | 49.11 / 53.60 |
| XOM | 150.13 | 154.61 (2), 157.44 (4) | 149.95 (1), 147.20 (1) | 150.39 / 148.03 | 145.68–166.03 | 166.90 / 155.83 |
| COST | 1,019.70 | 1,052.78 (2), 1,071.22 (1) | 992.07 (1), 979.36 (1) | 1,020.70 / 1,008.34 | 997.06–1,118.45 | 1,024.94 / 959.08 |
| WMT | 120.12 | 121.65 (2), 122.91 (2) | 117.72 (2), 116.09 (3) | 120.34 / 118.28 | 118.28–132.93 | 123.29 / 118.39 |
| LLY | 1,325.00 | 1,325.61 (2), 1,341.46 (1) | 1,291.08 (1), 1,256.10 (1) | 1,331.50 / 1,315.25 | 1,315.25–1,451.26 | 1,347.06 / 1,147.37 |
| UNH | 349.16 | 361.97 (2), 370.67 (2) | 317.09 (1) | 349.33 / 337.17 | 317.09–370.14 | 377.68 / 369.88 |
| V | 423.64 | 430.99 (1), 441.45 (2) | 423.37 (1), 412.91 (2) | 424.26 / 416.39 | 400.74–441.49 | 415.74 / 357.77 |
| MA | 645.77 | 657.15 (1), 668.31 (1) | 635.65 (2), 624.11 (1) | 647.57 / 637.92 | 624.11–682.16 | 641.65 / 555.61 |
| ORCL | 120.01 | 122.76 (1), 127.87 (2) | 118.70 (1), 114.08 (1) | 121.06 / 116.49 | 92.27–121.06 | 118.66 / 148.14 |
| CRM | 159.24 | 167.41 (1), 173.11 (2) | 155.11 (2) | 159.57 / 155.82 | 153.09–199.83 | 208.56 / 195.86 |
| ADBE | 202.45 | 212.12 (2), 216.95 (1) | none in 120 sessions | 203.29 / 198.61 | 194.89–237.00 | 234.21 / 242.28 |
| INTC | 58.59 | 59.77 (1), 63.99 (2) | 51.51 (1), 49.16 (1) | 58.83 / 54.87 | 49.16–63.92 | 69.37 / 88.51 |
| MU | 859.81 | 893.82 (3), 925.97 (3) | 858.00 (1), 838.41 (2) | 877.00 / 811.67 | 548.13–877.00 | 796.42 / 800.22 |
| QCOM | 168.01 | 169.72 (3), 175.85 (2) | 166.69 (3), 161.14 (2) | 168.48 / 161.25 | 145.82–180.46 | 167.60 / 170.75 |
| PLTR | 194.80 | 202.63 (1), 212.94 (1) | 193.89 (3), 185.88 (3) | 195.95 / 186.74 | 142.28–195.95 | 180.45 / 157.60 |
| UBER | 58.93 | 63.67 (2), 65.41 (1) | none in 120 sessions | 59.81 / 58.42 | 56.13–69.26 | 66.54 / 71.48 |
| DIS | 126.37 | 132.86 (1) | 122.42 (1), 119.87 (1) | 126.83 / 124.95 | 116.56–133.35 | 118.49 / 105.06 |
| BA | 152.20 | 155.56 (1), 165.01 (1) | none in 120 sessions | 153.33 / 150.00 | 147.97–177.80 | 172.21 / 205.02 |
| CAT | 569.64 | 609.12 (2), 702.34 (1) | 550.81 (1), 528.00 (1) | 569.85 / 558.00 | 508.11–604.67 | 621.50 / 784.08 |

## 3. Today's events

| Time (NY) | Event | Impact | Source |
|---|---|---|---|
| after close | S&P 500 and Nasdaq-100 quarterly rebalance, effective after the close (Nasdaq-100 annual reconstitution) | 🔴 HIGH | estimated by rule |
| close | Quarterly options and futures expiry (quad witching) | 🔴 HIGH | estimated by rule |
| 08:30 | U.S. International Transactions and Investment Position, 3rd Quarter 2026 | LOW | BEA |
| 10:00 | Experimental Quarterly Consumer Spending by State | LOW | BEA |
| 10:00 | State Employment and Unemployment (Monthly) | LOW | BLS |
| 10:00 | Work Experience of the Population (Annual) | LOW | BLS |

**Rest of the week (medium and high impact):** Wed 23 08:30 GDP (Third Estimate), Industries, Corporate Profits, State GDP, and State Personal Income, 3rd Quarter 2026 (high); Wed 23 08:30 Personal Income and Outlays, November 2026 (high)

Earnings coverage: only dates a company has announced and the news agent picked up; a traded stock with no row may still report this week. Index dates marked *estimated by rule* follow the provider's published rule and should be confirmed with the provider.

## 4. Options positioning (context only)

VIX term structure: VIX 24.61 vs VIX3M 25.06 (ratio 0.982, flat), 2026-12-14.

- **SPY** (close 716.80, open interest as of 2026-12-16, 3128 contracts within 35 days and 12% of the close): put/call OI 0.99; call wall 750.00, put wall 650.00; max pain 725.00 for 2026-12-18; ATM implied vol 13.9% (2026-12-28); dealer gamma positive (naive): hedging would tend to damp moves.

- **QQQ** (close 667.39, open interest as of 2026-12-16, 2718 contracts within 35 days and 12% of the close): put/call OI 0.83; call wall 700.00, put wall 600.00; max pain 650.00 for 2026-12-18; ATM implied vol 17.8% (2026-12-28); dealer gamma positive (naive): hedging would tend to damp moves.

These describe where open interest sits. They are not forecasts and no rule uses them.

## 5. Game plan

> [!check] Risk layer: Orders allowed on paper only (mode alpaca-paper). Long-term: at most 80% in one ETF, no leverage, long only, halt at 25% drawdown. Day trader: at most 1% ($500) risked per order, stop for the day at 2% loss, halt at 8% drawdown.

- **long-term** (mode paper; active: core@v1; shadow: none): core@v1 is a month-end rotation; its last signal (2026-11-30) targets REIT 36%, CASH 33%, COMMOD 31%. No new signal today; the next is computed after the close on 2026-12-31. The bot's daily run only re-checks drift and the stops.
- **day-trader** (mode no-trade; active: none; shadow: orb-pair@v1, skill-pack@v1): No approved day-trading strategy (cash / no-trade policy). Shadow trials orb-pair@v1, skill-pack@v1 log decisions without orders; the opening-range setup forms from 09:30 to 09:45 New York, so it cannot be known before the open.
- The long-term bot's last recorded run (2026-12-08, state/last_run.json) is older than its current setting (core@v1 since 2026-12-09): check that its daily workflow is running.
- Long-term account drawdown at its last run (2026-12-08): -8.2% (halt at 25%).

Owner's standing strategy grants: GRANT-0002 PROMOTE_STRATEGY_TO_PAPER {"bot": "long-term", "active": ["core@v1"]}

Approved strategies only: a strategy without the owner's grant never appears here as a plan.

## 6. Price levels to watch

Sent to the owner as a GitHub Issue assigned to him (the existing alert channel; it holds only public prices).

| Symbol | Above (kind, distance) | Below (kind, distance) |
|---|---|---|
| VOO | 671.00 (swing resistance, +1.5%) | 631.24 (swing support, -4.5%) |
| IEFA | 93.51 (swing resistance, +3.0%) | 88.65 (swing support, -2.3%) |
| IEF | 91.16 (swing resistance, +0.4%) | 90.81 (swing support, -0.0%) |
| TLT | 80.48 (swing resistance, +0.3%) | 80.09 (swing support, -0.2%) |
| VNQ | 96.58 (swing resistance, +0.7%) | 95.60 (swing support, -0.3%) |
| GLDM | 76.36 (swing resistance, +4.3%) | 67.78 (swing support, -7.4%) |
| PDBC | 13.22 (swing resistance, +1.3%) | 12.88 (swing support, -1.3%) |
| SGOV | 100.26 (20-day high, +0.0%) | 99.94 (20-day low, -0.3%) |
| SPY | 727.63 (swing resistance, +1.5%) | 684.52 (swing support, -4.5%) |
| QQQ | 675.98 (swing resistance, +1.3%) | 658.94 (swing support, -1.3%) |

---
Every briefing is kept in the Pre-Market folder; the latest is [[00 - Pre-Market Briefing]]. How it works: PLAYBOOK section 32. Context only. This briefing never trades, never changes a strategy, a risk limit, a stop or a switch, and is not a recommendation.
