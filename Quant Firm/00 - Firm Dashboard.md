---
categories:
  - "[[Bot docs]]"
date: 2026-12-23
tags: [firm, dashboard]
---
# Quant Firm dashboard (paper only)

Updated 2026-12-23. Benchmark S&P 500 (SPY adjusted close).

The firm's own 13-week review runs 2026-12-09 to 2027-03-10. It isn't the real-money quarter: [[00 - Go-Live Check]] says where that stands.

## Needs Oliver

- Review the long-term account drawdown: -8.36% from peak (limit 8%), worst day -5.62%. It is in cash by your 4 Dec policy, so it takes no new risk. The 2%/8% kill switch covers the day trader; this account halts at the 25% in '02 - Risk Limits' (max_drawdown_halt). Decide whether the 8% limit should apply to this account too.
- Playbook (shadow): 16 rule breaks in past fills, mostly P5 (single holding above 25%; the bot's own cap is 60%). Decide whether the playbook should ENFORCE.

## Accounts

- Long-term paper account: $91,629, -8.36% since 2026-11-12, drawdown -8.36% (limit -8%).
- Paper guard: **PASS**; bot mode alpaca-paper. Keys are checked in GitHub, where they live.

## Research family (registered, no tuning)

| Rule | Deflated Sharpe (record) | (family) | Out-of-sample Sharpe | Worst drawdown | Gate |
|---|---|---|---|---|---|
| F1-faber-10m | 0.644 | 0.986 | 0.34 | 22.4% | FAIL: deflated_sharpe |
| F2-dual-momentum | 0.433 | 0.953 | 0.46 | 20.3% | FAIL: deflated_sharpe |
| F3-rotation-top3 | 0.833 | 0.997 | 0.86 | 13.9% | FAIL: deflated_sharpe |
| F4-monthly-breakout | 0.473 | 0.959 | 0.54 | 22.4% | FAIL: deflated_sharpe |
| S&P 500 buy and hold | | | 0.66 | 46.3% | benchmark |

## Post-trade review: 16 playbook breaks in 13 fills; 19 records in the mistake log

## Links

- [[01 - Agents and Protocol]]
- [[02 - Firm Playbook]]
- [[03 - Quarter Scorecard]] (the 13-week review)
- [[04 - Firm Office]] (live picture)
- Weekly reports: `Quant Firm/Weekly/`
- Raw: `state/firm/status.json`, `state/firm/bus.jsonl`, `state/firm/mistakes.jsonl`
