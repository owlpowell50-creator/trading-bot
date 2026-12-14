---
categories:
  - "[[Evergreen]]"
created: 2026-12-14
source: "tools/risk/scorecard.py and state/risk/scorecard.json (run 14 Dec 2026); state/equity.csv, state/daytrade_live.json, data/history.csv"
tags:
  - evergreen
  - risk
---

# A short live record must be compared with backtest windows of the same length

## Idea

A risk measure taken over a few weeks of live trading is noisy, so comparing it with the same measure over a twenty-year backtest says little. The fair comparison is with every window of the same length inside the backtest. On 14 Dec 2026 the long-term bot had 18 live days. Its 18-day max drawdown of 7.0% (fund payouts added back) sat above the 5.6% that 95% of CORE's 18-day backtest windows stayed under, but below the worst 18-day window ever seen (9.7%). Against the whole 1997-2026 backtest's 17.6% max drawdown it would have looked calm. The risk scorecard therefore measures each strategy's beta, CVaR and drawdown on its latest window and ranks it against every same-length backtest window (5th to 95th percentile band, plus the extremes).

Two data traps showed up in the same work. Paper equity records skip days (no record on 2 Dec 2026), so a return spanning two sessions has to be paired with the market's two-session move, or beta comes out wrong. And a payout the paper broker never credits shows up as a loss on its ex-date (see the dividends note below).

## Why it matters

Without same-length windows, a short live record either looks alarming for normal noise or reassuring when it is not. Same-length windows put the noise of short samples into the range itself, so a flag means something even at 15 days. Below 60 days the scorecard still marks every flag as low confidence.

## Related

- [[A paper account that skips dividends understates a fund strategy]]
- [[A kill switch belongs in code, not in a prompt]]
- [[Risk Scorecard]]
