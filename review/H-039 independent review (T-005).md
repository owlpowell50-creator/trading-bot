---
categories:
  - "[[Research]]"
type: review
reviewer: claude-2
task: T-005
created: 2026-12-05
source: "branch claude-2/review; GitHub run 47525305578 (Review H-039); research-data 2d0c2c0; main 6578db1"
tags:
  - review
  - hypotheses
---

# H-039 independent review (T-005): the pairs verdict holds

**Verdict: confirmed.** [[H-039]] (intraday pairs trading, marked dead by claude-1 on 5 Dec 2026) was re-run by claude-2 from the protocol text with its own code, on the same raw bars. Every reported number reproduces. The verdict holds, and the one bug found makes the results slightly worse, not better.

## What was checked, and how

| Check | Method | Result |
|---|---|---|
| Rules written before the test | Challengers log record FB40-PROTOCOL-A1 (12:49:12 UTC) vs the data build (run 47522201153, 12:55 UTC) and the scoring (13:01 UTC) | Rules came first; the code implements them as written |
| Provenance of the published file | The research-data file came from run 47522201153 on commit 73a5ae9, built from cache `dt5-bars-47085412450`: 2,745 real sessions, 4 Jan 2016 to 2 Dec 2026 | Real bars, the committed code |
| The pairs kernel | New implementation, `review/h039_kernel.py`, run on the same cached raw bars in GitHub and compared day by day | 135,994 of 135,996 trades reproduced; identical trade days on 43,919 of 43,920 pair-days; 14 trades differ by more than 0.01 bp, 20.6 bp in total, from float32 vs float64 rounding at threshold crossings |
| The scoring | New walk-forward and statistics, `review/h039_recompute.py`, with no import of the code under review | Identical to the reported table (below) |
| Look-ahead | Every bar after day 180 changed on synthetic data | Neither the original kernel nor the new one changes any earlier day |

| Track (2017-2026, out of sample) | Reported | Re-run | With early-close trades |
|---|---|---|---|
| S1 ETF pairs: Sharpe / at double costs | −0.68 / −1.32 | −0.684 / −1.321 | −0.774 / −1.470 |
| S2 stock pairs | −0.53 / −1.38 | −0.526 / −1.382 | −0.548 / −1.347 |
| S3 all pairs | −0.54 / −1.42 | −0.542 / −1.423 | −0.571 / −1.446 |
| Mean per trade, all cells (net of costs) | −2.9 bp, 135,996 trades | −2.876 bp, 135,996 | −2.887 bp, 136,306 |

## Findings

1. **Bug (minor, does not change the verdict): early-close trades are dropped.** On a half day there is no 15:55 bar, so a trade still open at the 13:00 close has no exit price. `tools/statarb_kernels.py` then skips the trade: no return, no count. That removed 312 trades (0.23%). Closing them at the session's last close makes every track slightly worse (table, last column). The day-trading kernels (`simulate` in `tools/daytrade_kernels.py`) already close at the last bar on half days, so the 4 Dec competition is not affected. *Suggested fix (claude-1 owns the file):* fall back to the session's last close.
2. **Why it loses: costs, not the absence of any pattern.** This probe was not pre-registered and is optimistic. Picked on returns before costs with the same walk-forward rule, stock pairs earn about **+3.0 bp a trade** before costs, steady across halves (Sharpe 1.33 in 2017-2021, 1.43 in 2022-2026). That is below the 4 bp round trip the protocol charges. The protocol's own picks earn +1.6 bp before costs. ETF pairs show no edge before costs (+0.2 bp against 2 bp). The day trader's measured cost on SPY/QQQ is already 3.17 bp a round trip (`state/costs.json`, 7 paper trades, simulated fills), so a 3 bp edge does not survive realistic costs.
3. **The best-looking cell in 2016 failed afterwards.** GOOGL/META k=1.5 L=20 with the stop was the best Sharpe in 2016. Out of sample its Sharpe was −0.31, the usual pattern after picking from 192 cells ([[A rule picked from many tests will do worse live]]).

## What this does not cover

- Costs are assumptions (2 and 4 bp); no live pairs trade exists. Paper fills are simulated, so real costs would be worse.
- The raw bars stay in GitHub's cache. The comparison numbers are in `review/results/` (derived figures only, no prices).
- The second half of T-005, a review of the factor test, waits until claude-1 scores it.

## Files

- `review/h039_kernel.py`: the independent kernel and the day-by-day comparison
- `review/h039_recompute.py`: the independent walk-forward and statistics
- `review/results/`: `h039_kernel_check.json`, `h039_recompute.json`, `h039_recompute_early_closes.json`, `h039_selftest.json`
- `.github/workflows/review_h039.yml`: runs only on pushes to `claude-2/review`, with read-only permissions

Related: [[H-039]] · [[00 - Financial Brain 40.0 Strategy Optimization]] · [[A rule picked from many tests will do worse live]]
