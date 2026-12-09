---
categories:
  - "[[Evergreen]]"
created: 2026-12-02
source: "state/orb_research.json (sealed period: 710 trades, +0.147R, t = 3.25), state/daytrade_live.json, state/yearsim/result.json"
tags:
  - evergreen
---

# A small sample cannot tell skill from luck

## Idea

Single trades of the live day-trading rule swing by about 1.2R (standard deviation, from the sealed-period statistics). With an expected edge near +0.08R per trade, the 95% band around the average after n trades is about 2.4R divided by the square root of n: plus or minus 0.24R after 100 trades, 0.15R after 250, and 0.08R after about 830. At about 220 trades a year, proving the edge exists takes roughly four years. Spotting a rule that is clearly worse than its backtest (an average below about -0.07R) takes about 250 trades. On 2 Dec 2026 the new rules had made 2 live trades, both stopped out at about -1R, which says nothing yet.

The same holds for the long-term bot. In the one-year replay of 9 Dec 2026 ([[23 - One-Year Learning Simulation]]), core@v1 made +19.0% against SPY's +6.6% from 9 Dec 2025 to 8 Dec 2026, after costs, yet a block bootstrap of the daily excess returns gives p = 0.18: a 12-point lead over one year is well inside what luck produces for a portfolio with a beta of 0.58 and a large commodity and gold weight.

## Why it matters

A few bad or good weeks are noise. Judging the day trader too early leads to switching rules on luck, which is how strategies get worse. Decisions about it should wait for the sample sizes above, while the kill switch handles real damage in the meantime.

## Related

- [[A rule picked from many tests will do worse live]]
- [[A kill switch belongs in code, not in a prompt]]
- [[12 - Live Day Trading]]
