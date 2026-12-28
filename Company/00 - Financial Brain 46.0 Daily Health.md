---
categories:
  - "[[Bot docs]]"
tags:
  - financial-brain-46
  - health-check
updated: 2026-12-28 02:07 UTC
generated_by: python -m tools.fb46 daily (GitHub Actions, every day)
---
# Financial Brain 46.0 Daily Health

> [!info] Generated every day by GitHub Actions; do not edit by hand
> Paper accounts only; real money is disabled. This check can add a stop (the CRO kill switch) when an automatic trigger is active; it never clears one and never sends an order. The full picture: the Financial Brain 46.0 Master Command Center in the vault's Company folder; the rules: [[PLAYBOOK]].

> [!success] Nothing needs attention
> No component failed, every hash-chained log is intact and no automatic stop trigger is active.

**Checked:** 2026-12-28 02:07 UTC. **Kill switches:** 🟢 clear (no stop active).

## Risk officer decisions since the last check

Since 2026-12-27 01:29 UTC. Every paper order either bot tried to send went through the gate first.

| Bot | Orders reviewed | Approved | Rejected | Last rejections |
|---|---|---|---|---|
| day-trader | 0 | 0 | 0 | none |
| long-term | 0 | 0 | 0 | none |

## Components

| Status | Component | Detail |
|---|---|---|
| 🟡 DEGRADED | Market data (price files) | 10 series OK, 47 to investigate, 0 failing; stale: AUDUSD=X, CL=F, DX-Y.NYB, EURUSD=X, FDFAX, FSCPX, FSDPX, FSELX, FSPTX, FSRBX, FSUTX, GBPUSD=X, GC=F, JPY=X, NAESX, PDBC, SGOV, VBMFX, VDIGX, VEIEX, VEIPX, VGENX, VGHCX,  |
| 🟡 DEGRADED | Macro data (FRED) | generated 2026-12-26T02:37 (2.0 days ago), errors none; paused, no source allows an automatic download: ICSA, BAMLH0A0HYM2, NFCI |
| 🟡 DEGRADED | News intelligence (FB43) | source probe 2026-12-26T01:21; failing sources: none |
| 🟡 DEGRADED | SEC data | 8-K feed and submissions work (probe); point-in-time statements come from tools/factor_data.py (first-filed). The sec-data branch holds restated values (F-004) and must not feed backtests |
| 🟡 DEGRADED | Scheduled jobs | Heartbeat: DEGRADED (2026-12-26T03:01 schedule success) |
| ⚫ UNKNOWN | Trading opportunity agent (FB41) | bot/opportunity present; no functional check defined yet |
| ⚫ UNKNOWN | Technical analyst (FB45) | bot/technical present; no functional check defined yet |
| 🟢 HEALTHY | Learning journal integrity (39.0) | 5 hash-chained files verified intact |
| 🟢 HEALTHY | Paper accounting (ledger vs broker fills) | ledger -1,700.87 vs broker -1,700.87 USD (gap -0.00) for trades to 2026-12-04; account change not explained by fills -17.77 |
| 🟢 HEALTHY | Kill switches (CRO, day-trader halt, owner off switch) | all clear: no stop is active |
| 🟢 HEALTHY | Real money disabled | mode alpaca-paper, live_trading_confirmed false |
| 🟢 HEALTHY | Strategy configuration | day-trader: paper (active ['orb-pair@v1', 'learning-lab@v1'], shadow skill-pack@v1); long-term: paper (active ['core@v1'], shadow ) |
| 🟢 HEALTHY | Self-tests and playbook checks (Checks workflow) | 2026-12-25T22:20 push success |
| 🟢 HEALTHY | Portfolio risk agent (FB42) | ran on the long-term paper snapshot: vol 10.0%, review 0 failed / 1 warnings |
| 🟢 HEALTHY | Trade review agent (FB44) | read 21 round trips and linked 21 to decisions |
| 🟢 HEALTHY | Strategy testing (FB40 protocol) | pre-registered competition record 2026-12-07T18:15:46Z |
| 🟢 HEALTHY | Paper-trading infrastructure | Alpaca data reachable from GitHub (2026-12-24); day-trader on paper; long-term on paper |

## Market data

Reference market day 2026-12-24: 10 series clean, 47 with items to investigate, 0 failing. Stale: AUDUSD=X, CL=F, DX-Y.NYB, EURUSD=X, FDFAX, FSCPX, FSDPX, FSELX, FSPTX, FSRBX, FSUTX, GBPUSD=X, GC=F, JPY=X, NAESX, PDBC, SGOV, VBMFX, VDIGX, VEIEX, VEIPX, VGENX, VGHCX, VGPMX, VIGRX, VIMSX, VIPSX, VIVAX, VWEHX, ^DJI, ^GSPC, ^IXIC, ^TNX, ^VIX.


## Scheduled jobs

66 workflows; 1 whose last run did not succeed; Actions minutes in the last 7 days: 18838.5.

- Heartbeat (`heartbeat.yml`): DEGRADED, 2026-12-26T03:01 schedule success; owner claude-1

## Hash-chained logs

| Log | Entries | Integrity |
|---|---|---|
| `state/fb46/audit_log.jsonl` | 48 | intact |
| `state/fb46/cio_decisions.jsonl` | 2 | intact |
| `state/fb46/gate_long-term.jsonl` | 6 | intact |
| `state/fb46/health_log.jsonl` | 24 | intact |
| `state/fb46/lab_registry.jsonl` | 8 | intact |

## If something is red

- A FAILED component or a broken log: open the matching section of the 46.0 Master Command Center (vault, Company folder) and the workflow run in GitHub Actions (*FB46 daily health check*).
- A CRO stop: new paper entries are refused; closing orders and moves to the cash fund still go. To clear it after fixing the cause: `python -m tools.fb46 kill recover "<why it is safe>" --confirm` (refused while a trigger is still active).
- The day trader's own kill switch (`state/halt.json`) and the owner's off switch are separate and are never changed by this check.
