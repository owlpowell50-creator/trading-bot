---
type: research
categories:
  - "[[Research]]"
updated: 2026-12-06
generated: tools/new_edges.py
tags:
  - trading-bot
  - research
---

# 20 - New Edges Research

Independent day-trading ideas, each written down before testing with one version only, on real 5-minute SIP bars of SPY and QQQ since 2016. 1R = 1% of the entry price; costs 2 bp a round trip. Dead if it fails the both-halves rule or any breaker test.

| Idea | Trades | Avg R | 2016-20 | 2021-now | Last 30% | At 2x costs | Corr. with live rule | Verdict |
|---|---|---|---|---|---|---|---|---|
| Intraday momentum: the move to 10:00 sets the direction of the last half hour (SPY/QQQ) | 5482 | -0.022 | -0.011 | -0.031 | -0.023 | -0.043 | -0.02 | **dead**: not positive in both halves; loses in the last 30% of history; loses there at double costs; 2022 at double costs worse than -20R |
| Overnight drift: hold SPY/QQQ from the close to the next open | 5488 | +0.021 | +0.027 | +0.016 | +0.048 | +0.028 | -0.03 | **dead**: 2022 at double costs worse than -20R |
| Gap fade: trade against opening gaps over 0.5% from 09:35 to 11:00 (SPY/QQQ) | 1888 | -0.034 | -0.015 | -0.046 | -0.017 | -0.037 | -0.16 | **dead**: not positive in both halves; loses in the last 30% of history; loses there at double costs; 2022 at double costs worse than -20R |

A 'testing' idea is a candidate for paper trading, chosen by the owner; it is never switched on automatically. Low correlation with the live rule is what makes a new edge worth having.

Related: [[Every trading idea is logged before it is tested]] · [[A rule must survive the try-to-kill-it tests before it trades]] · [[17 - Day Trader Research]]
