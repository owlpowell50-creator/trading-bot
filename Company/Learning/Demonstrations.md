---
type: demonstrations
categories:
  - "[[Research]]"
updated: 2026-12-04
tags:
  - financial-brain-39
  - learning
---

# Demonstrations

Eight worked examples of the learning system. **HISTORICAL** ones read the bots' real records (or the owner's point-in-time SEC facts) without changing them; **SYNTHETIC** ones are fixtures kept only in `state/learn/demo/`, never in the real journal. Rebuild with `python -m bot.learn demo`.

## A. A compliant loss

> [!example] HISTORICAL
> Record: `DT-2026-11-30-orb-pair-QQQ-1515`

**Result:** sound decision / bad outcome: valid thesis, unfavourable outcome - no lesson, no rule change

```json
{
 "r": -1.05,
 "how": "stopped out",
 "risk_usd": 248.0
}
```

## B. A win that broke the rules

> [!example] HISTORICAL
> Record: `DT-2026-11-18-orb-SPY-1450`

**Result:** sound decision, flawed execution / good outcome: execution: position carried overnight - the profit does not excuse it; it is evidence for lesson L-001

```json
{
 "r": 0.25,
 "exit_date": "2026-11-19",
 "carried_overnight": true
}
```

## C. An execution mistake (slippage)

> [!note] SYNTHETIC
> Record: `DT-2026-12-01-orb-pair-SPY-1005-SYNTH`

**Result:** sound decision, flawed execution / good outcome: execution: slippage (entry 9.0 bp, exit 1.0 bp (assumed 2 bp a round trip))

```json
{
 "entry_bp": 9.0,
 "exit_bp": 1.0,
 "cost_r": 0.18
}
```

## D. A long-term thesis on point-in-time fundamentals

> [!example] HISTORICAL (SEC facts with their public dates)
> Record: `LT-THESIS-NVDA-2026-05-21`

**Result:** thesis invalidated: revenue +17.9% vs inventory +22.4% quarter on quarter; cash part unknown (no Q2 cash-flow fact). Judged on fundamentals at the stated horizon, not on price moves.

```json
{
 "as_of": "2026-05-21",
 "visible_facts": 14,
 "hidden_until_later": [
  "net_income 2026-07-26 (public 2026-08-26)",
  "revenue 2026-07-26 (public 2026-08-26)",
  "inventory 2026-07-26 (public 2026-08-26)"
 ],
 "revenue_qoq": "+17.9%",
 "inventory_qoq": "+22.4%"
}
```

## E. A challenger that fails out of sample

> [!example] HISTORICAL (day-trading kernels 2016-2026)
> Record: `CR-search-gap-aapl@c4@daytrade_kernels@2026-12-02`

**Result:** search-gap-aapl@c4: REJECT - validation Sharpe gain -1.03 below +0.10; the holdout was not touched

```json
{
 "development_sharpe": 1.7009,
 "validation_sharpe": 0.2985,
 "champion_validation_sharpe": 1.3323,
 "search": {
  "searched": 5242,
  "top": [
   {
    "kernel": "g131 GAP AAPL",
    "dev_sharpe": 1.701,
    "validation_sharpe": 0.299
   },
   {
    "kernel": "g67 VWAP_REVERT IWM",
    "dev_sharpe": 1.615,
    "validation_sharpe": -0.206
   },
   {
    "kernel": "g72 VWAP_TREND PLTR",
    "dev_sharpe": 1.442,
    "validation_sharpe": 0.651
   },
   {
    "kernel": "g14 ORB AMD",
    "dev_sharpe": 1.432,
    "validation_sharpe": 0.343
   },
   {
    "kernel": "g133 GAP AAPL",
    "dev_sharpe": 1.419,
    "validation_sharpe": 0.513
   },
   {
    "kernel": "g12 ORB AMD",
    "dev_sharpe": 1.359,
    "validation_sharpe": 0.441
   },
   {
    "kernel": "g8 ORB AMD",
    "dev_sharpe": 1.325,
    "validation_sharpe": 0.464
   },
   {
    "kernel": "g67 VWAP_REVERT QQQ",
    "dev_sharpe": 1.278,
    "validation_sharpe": -0.128
   },
   {
    "kernel": "g67 VWAP_REVERT MSFT",
    "dev_sharpe": 1.276,
    "validation_sharpe": 0.363
   },
   {
    "kernel": "g15 ORB AMD",
    "dev_sharpe": 1.275,
    "validation_sharpe": 0.613
   },
   {
    "kernel": "g10 ORB AMD",
    "dev_sharpe": 1.251,
    "validation_sharpe": 0.357
   },
   {
    "kernel": "g4 ORB AMD",
    "dev_sharpe": 1.2,
    "validation_sharpe": 0.316
   },
   {
    "kernel": "g67 VWAP_REVERT DIA",
    "dev_sharpe": 1.181,
    "validation_sharpe": -0.712
   },
   {
    "kernel": "g6 ORB AMD",
    "dev_sharpe": 1.165,
    "validation_sharpe": 0.111
   },
   {
    "kernel": "g66 VWAP_REVERT INTC",
    "dev_sharpe": 1.161,
    "validation_sharpe": -0.869
   },
   {
    "kernel": "g11 ORB AMD",
    "dev_sharpe": 1.151,
    "validation_sharpe": 0.516
   },
   {
    "kernel": "g32 ORB AMD",
    "dev_sharpe": 1.137,
    "validation_sharpe": -0.663
   },
   {
    "kernel": "g67 VWAP_REVERT INTC",
    "dev_sharpe": 1.118,
    "validation_sharpe": -0.838
   },
   {
    "kernel": "g67 VWAP_REVERT SPY",
    "dev_sharpe": 1.118,
    "validation_sharpe": 0.115
   },
   {
    "kernel": "g65 VWAP_REVERT SPY",
    "dev_sharpe": 1.116,
    "validation_sharpe": 0.445
   }
  ],
  "top_dev_avg": 1.286,
  "top_validation_avg": 0.107,
  "top_negative_in_validation": 6,
  "note": "the 20 best development-period kernels, measured on 2021-2022 only (the holdout stays sealed)"
 }
}
```

## F. Approval gates

> [!note] SYNTHETIC
> Record: `L-DEMO-1, demo-rule@v1 (demo logs only)`

**Result:** approval without the owner is refused; versions cannot be overwritten

```json
{
 "lesson_without_owner": "refused: L-DEMO-1: APPROVED needs the owner's approval with a reference (chat or commit)",
 "lesson_with_owner_stub": "approved in the DEMO log only",
 "champion_without_owner": "refused: demo-rule@v1: promotion to champion needs the owner's approval with a reference",
 "overwrite_version": "refused: demo-rule@v1 exists; versions are immutable - add a new version instead"
}
```

## G. An unstable strategy

> [!example] HISTORICAL (day-trading kernels 2016-2022; holdout sealed)
> Record: `ST-search-gap-aapl@c4`

**Result:** search-gap-aapl@c4: unstable (after it was chosen (on data to 2020-12-31) it kept 13% of its Sharpe (1.70 -> 0.22)). Live rule: not flagged by S1; its yearly Sharpe ranged -0.92 to +1.46, a spread of 0.9 against about 1.0 from noise alone.

```json
{
 "candidate_yearly_sharpe": {
  "2016": 1.25,
  "2017": 0.25,
  "2018": 2.36,
  "2019": 1.77,
  "2020": 2.3,
  "2021": -0.33,
  "2022": 0.62
 },
 "live_rule_yearly_sharpe": {
  "2016": 0.16,
  "2017": -0.92,
  "2018": 0.33,
  "2019": 0.01,
  "2020": -0.89,
  "2021": 1.46,
  "2022": 1.44
 }
}
```

## H. A data error corrected without overwriting

> [!example] HISTORICAL
> Record: `LT-2026-12-03`

**Result:** original kept, amendment on top; hash chain intact

```json
{
 "original": {
  "equity": 91728.111521,
  "equity_with_payouts": null
 },
 "as_amended": {
  "equity": 91728.111521,
  "equity_with_payouts": 97474.98,
  "payout_omitted": 5746.87
 },
 "amendments": [
  {
   "id": "LT-2026-12-03~A1",
   "reason": "PDBC payout omitted: PDBC went ex on 3 Dec 2026 and Alpaca's paper account never credits fund payouts; the 3 Dec run stored only the broker's equity (see CA-PDBC-2026-12-03 and lesson L-003)",
   "at": "2026-12-04T17:03:29Z"
  }
 ],
 "chain_intact_after": true
}
```

Related: [[00 - Financial Brain 39.0 Trading Learning Command Center]] · [[Post-Trade Reviews]] · [[Champion vs Challenger]]
