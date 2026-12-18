---
categories:
  - "[[Bot docs]]"
tags:
  - financial-brain-46
  - health-check
updated: 2026-12-18 01:29 UTC
generated_by: python -m tools.fb46 daily (GitHub Actions, every day)
---
# Financial Brain 46.0 Daily Health

> [!info] Generated every day by GitHub Actions; do not edit by hand
> Paper accounts only; real money is disabled. This check can add a stop (the CRO kill switch) when an automatic trigger is active; it never clears one and never sends an order. The full picture: the Financial Brain 46.0 Master Command Center in the vault's Company folder; the rules: [[PLAYBOOK]].

> [!success] Nothing needs attention
> No component failed, every hash-chained log is intact and no automatic stop trigger is active.

**Checked:** 2026-12-18 01:29 UTC. **Kill switches:** 🟢 clear (no stop active).

## Risk officer decisions since the last check

Since 2026-12-17 02:22 UTC. Every paper order either bot tried to send went through the gate first.

| Bot | Orders reviewed | Approved | Rejected | Last rejections |
|---|---|---|---|---|
| day-trader | 0 | 0 | 0 | none |
| long-term | 0 | 0 | 0 | none |

## Components

| Status | Component | Detail |
|---|---|---|
| 🟡 DEGRADED | Market data (price files) | 0 series OK, 56 to investigate, 1 failing; failing: PDBC (2026-12-03: -25.5% vs -0.4% for DBC: unadjusted distribution or split in the fun); stale: AUDUSD=X, BIL, CL=F, DBC, DX-Y.NYB, EFA, EURUSD=X, FDFAX, FSCPX, FSDPX,  |
| 🟡 DEGRADED | SEC data | 8-K feed and submissions work (probe); point-in-time statements come from tools/factor_data.py (first-filed). The sec-data branch holds restated values (F-004) and must not feed backtests |
| 🟡 DEGRADED | Self-tests and playbook checks (Checks workflow) | 2026-12-17T21:55 push failure |
| 🟡 DEGRADED | Scheduled jobs | Checks: DEGRADED (2026-12-17T21:55 push failure); Trading bot daily run: DEGRADED (2026-12-17T23:03 schedule success); Quant Firm daily: FAILED (2026-12-18T00:55 schedule failure); Heartbeat: FAILED (2026-12-17T03:15 sch |
| ⚫ UNKNOWN | Trading opportunity agent (FB41) | bot/opportunity present; no functional check defined yet |
| ⚫ UNKNOWN | Technical analyst (FB45) | bot/technical present; no functional check defined yet |
| 🟢 HEALTHY | Macro data (FRED) | generated 2026-12-17T02:46 (0.9 days ago), errors none |
| 🟢 HEALTHY | News intelligence (FB43) | source probe 2026-12-18T00:47; failing sources: none |
| 🟢 HEALTHY | Learning journal integrity (39.0) | 5 hash-chained files verified intact |
| 🟢 HEALTHY | Paper accounting (ledger vs broker fills) | ledger -1,700.87 vs broker -1,700.87 USD (gap -0.00) for trades to 2026-12-04; account change not explained by fills -17.77 |
| 🟢 HEALTHY | Kill switches (CRO, day-trader halt, owner off switch) | all clear: no stop is active |
| 🟢 HEALTHY | Real money disabled | mode alpaca-paper, live_trading_confirmed false |
| 🟢 HEALTHY | Strategy configuration | day-trader: no-trade (active none, shadow orb-pair@v1, skill-pack@v1); long-term: paper (active ['core@v1'], shadow ) |
| 🟢 HEALTHY | Portfolio risk agent (FB42) | ran on the long-term paper snapshot: vol 0.3%, review 0 failed / 1 warnings |
| 🟢 HEALTHY | Trade review agent (FB44) | read 21 round trips and linked 21 to decisions |
| 🟢 HEALTHY | Strategy testing (FB40 protocol) | pre-registered competition record 2026-12-07T18:15:46Z |
| 🟢 HEALTHY | Paper-trading infrastructure | Alpaca data reachable from GitHub (2026-12-17); both bots on no-trade / cash policy |

## Market data

Reference market day 2026-12-18: 0 series clean, 56 with items to investigate, 1 failing. Stale: AUDUSD=X, BIL, CL=F, DBC, DX-Y.NYB, EFA, EURUSD=X, FDFAX, FSCPX, FSDPX, FSELX, FSPTX, FSRBX, FSUTX, GBPUSD=X, GC=F, GLD, IEF, JPY=X, NAESX, PDBC, QQQ, SGOV, SPY, TLT, VBMFX, VDIGX, VEIEX, VEIPX, VFINX, VFITX, VGENX, VGHCX, VGPMX, VGSIX, VGTSX, VIGRX, VIMSX, VIPSX, VIVAX, VNQ, VUSTX, VWEHX, ^DJI, ^GSPC, ^IRX, ^IXIC, ^TNX, ^VIX.

- **PDBC**: 2026-12-03: -25.5% vs -0.4% for DBC: unadjusted distribution or split in the fund's adjusted price; stale: last bar 2026-12-04, 10 market days behind 2026-12-18. The risk officer refuses new buys of it until the data is repaired; sells still go.

## Scheduled jobs

58 workflows; 7 whose last run did not succeed; Actions minutes in the last 7 days: 1254.9.

- Checks (`checks.yml`): DEGRADED, 2026-12-17T21:55 push failure; owner claude-1
- Trading bot daily run (`daily.yml`): DEGRADED, 2026-12-17T23:03 schedule success; owner claude-1
- Quant Firm daily (`firm.yml`): FAILED, 2026-12-18T00:55 schedule failure; owner claude-1
- Heartbeat (`heartbeat.yml`): FAILED, 2026-12-17T03:15 schedule failure; owner claude-1
- Day trader research (`orb_research.yml`): FAILED, 2026-12-14T00:09 schedule failure; owner claude-1
- Reality checks (accounting, point-in-time, replay) (`reality.yml`): FAILED, 2026-12-18T01:28 schedule failure; owner claude-1
- Research loop (`research_loop.yml`): DEGRADED, 2026-12-17T11:45 schedule success; owner claude-1

## Hash-chained logs

| Log | Entries | Integrity |
|---|---|---|
| `state/fb46/audit_log.jsonl` | 48 | intact |
| `state/fb46/cio_decisions.jsonl` | 2 | intact |
| `state/fb46/gate_long-term.jsonl` | 3 | intact |
| `state/fb46/health_log.jsonl` | 13 | intact |
| `state/fb46/lab_registry.jsonl` | 8 | intact |

## If something is red

- A FAILED component or a broken log: open the matching section of the 46.0 Master Command Center (vault, Company folder) and the workflow run in GitHub Actions (*FB46 daily health check*).
- A CRO stop: new paper entries are refused; closing orders and moves to the cash fund still go. To clear it after fixing the cause: `python -m tools.fb46 kill recover "<why it is safe>" --confirm` (refused while a trigger is still active).
- The day trader's own kill switch (`state/halt.json`) and the owner's off switch are separate and are never changed by this check.
