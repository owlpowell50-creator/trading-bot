---
categories:
  - "[[Bot docs]]"
date: 2026-12-11
tags: [firm, dashboard]
---
# Quant Firm dashboard (paper only)

<!-- old-page warning, written by tools/front_page.py -->
> [!warning] Out of date. Last written 11 Dec 2026, so the numbers below are old.
> Today's numbers are in [[00 - Start Here]].

Updated 2026-12-11. Benchmark S&P 500 (SPY adjusted close).

The firm's own 13-week review runs 2026-12-09 to 2027-03-10. It isn't the real-money quarter: [[00 - Go-Live Check]] says where that stands.

## Needs Oliver

- Review the long-term account drawdown: -8.19% from peak (limit 8%), worst day -5.62%. It is in cash by your 4 Dec policy, so it takes no new risk. The 2%/8% kill switch covers the day trader; this account halts at the 25% in '02 - Risk Limits' (max_drawdown_halt). Decide whether the 8% limit should apply to this account too.
- Data quality: 1 problem(s) in the price data, first: QQQ: missing 19 of the last 60 trading days (first 2026-11-12). The bots read the same prices; check before trusting today's numbers.
- No strategy passes the gate at the trial count of record (243,888). F3-rotation-top3 would pass at the family count (deflated Sharpe 0.998). Your pending decision on which count is the bar of record decides whether it can trade on paper.
- Playbook (shadow): 3 rule breaks in past fills, mostly P5 (single holding above 25%; the bot's own cap is 60%). Decide whether the playbook should ENFORCE.

## Accounts

- Long-term paper account: $91,797, -8.19% since 2026-11-12, drawdown -8.19% (limit -8%).
- Paper guard: **PASS**; bot mode alpaca-paper. Keys are checked in GitHub, where they live.

## Research family (registered, no tuning)

| Rule | Deflated Sharpe (record) | (family) | Out-of-sample Sharpe | Worst drawdown | Gate |
|---|---|---|---|---|---|
| F1-faber-10m | 0.615 | 0.984 | 0.32 | 22.4% | FAIL: deflated_sharpe |
| F2-dual-momentum | 0.427 | 0.955 | 0.49 | 20.3% | FAIL: deflated_sharpe |
| F3-rotation-top3 | 0.832 | 0.998 | 0.90 | 13.0% | FAIL: deflated_sharpe |
| F4-monthly-breakout | 0.454 | 0.958 | 0.54 | 22.4% | FAIL: deflated_sharpe |
| S&P 500 buy and hold | | | 0.64 | 46.3% | benchmark |

## Post-trade review: 3 playbook breaks in 10 fills; 6 records in the mistake log

## Links

- [[01 - Agents and Protocol]]
- [[02 - Firm Playbook]]
- [[03 - Quarter Scorecard]] (the 13-week review)
- [[04 - Firm Office]] (live picture)
- Weekly reports: `Quant Firm/Weekly/`
- Raw: `state/firm/status.json`, `state/firm/bus.jsonl`, `state/firm/mistakes.jsonl`
