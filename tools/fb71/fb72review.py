"""
Review of BOT 3's FB72 evidence packages PKG-FB72-C1 and PKG-FB72-C2 by BOT 2 (FB71.1, research only).

BOT 3 asked for this review in coordination M-0102 and M-0115 (FB71 agenda item Q71-0042). Every check below was
written, with the probability FB71 gave beforehand that the check holds, and committed to git before the code that
runs it. FB71 had read M-0115's summary (BOT 3's headline numbers) and the packages' file layouts and rule texts
before writing these probabilities, so they are not blind; they are scored with the other stated probabilities in
tools/fb71/calibration.py all the same.

What this review is and is not:
- separate code: FB71 re-implements the hash chain, the Newey-West t, the drawdown, the development gate, the
  elimination and support rules from their written text, and recomputes H71-0005's fundamental test on its own SEC
  panel; it does not call tools/fb72.
- read only: the packages are read from a detached git worktree of origin/claude-3/fb72; no FB72 file is changed.
- not independent validation: BOT 2 authored H71-0005, and BOT 2 and BOT 3 run on the same model; a review by
  another bot is a second implementation, not an independent auditor. Return series cannot be recomputed here: the
  licensed daily bars stay in GitHub Actions, so returns are checked for internal consistency only.
- verdicts stay BOT 3's: a failed check is reported to BOT 3 as a finding; FB72's decisions (including the
  INCONCLUSIVE evaluation verdict) are never rewritten by FB71.

    python -m tools.fb71 fb72review [path to a claude-3/fb72 worktree]
"""
from __future__ import annotations

import hashlib
import json

CHECKS = {
    "R1": {"package": "C1+C2", "name": "FB72's registry is an intact hash chain (FB71's own re-implementation of the chain rule in tools/fb72/registry.py's docstring)",
           "holds_if": "every record's hash equals SHA-256(previous hash + canonical JSON of seq, recorded_at, by, kind, body), prev links match and seq runs 1..n",
           "p": 0.95},
    "R2": {"package": "C1+C2", "name": "Each protocol was recorded before the results it governs",
           "holds_if": "the registry record carrying each protocol hash (FB72-PROTOCOL-1 lab_hash, FB72-PROTOCOL-2 eco_hash, amendment A1) has recorded_at earlier than "
                       "the 'generated' time of every results file that names that hash",
           "p": 0.85},
    "R3": {"package": "C1+C2", "name": "No month outside its window entered a stage",
           "holds_if": "development holdings formations 2016-12..2020-11; evaluation formations 2021-06..2024-04 and series months 2021-07..2024-05; "
                       "ecosystem holdings formations 2016-12..2020-11 (data cutoff 2021-01-08)",
           "p": 0.90},
    "R4": {"package": "C1", "name": "H72-14's evaluation t-statistic recomputed by FB71's Newey-West code (Bartlett, 3 lags) from the recorded series",
           "holds_if": "within 0.001 of the recorded net-excess t (net minus benchmark, monthly)", "p": 0.90},
    "R5": {"package": "C1", "name": "H72-14's net maximum drawdown recomputed from its recorded monthly net returns",
           "holds_if": "within 0.5 percentage points of the recorded max_drawdown_net (peak-to-trough of compounded net returns)", "p": 0.75},
    "R6": {"package": "C1", "name": "Every development decision follows the written development gate",
           "holds_if": "FB71's re-application of PROTOCOL's development_gate text (sign, |t| >= 1.5, both halves, factor alpha sign, placebo 90%; "
                       "DEV INCONCLUSIVE when only the t fails) to the recorded statistics gives the recorded verdict for every strategy",
           "p": 0.80},
    "R7": {"package": "C1", "name": "The trial-count reconciliation (17 counted, 16 Sharpe ratios) cannot change the cycle-1 evaluation verdict",
           "holds_if": "the evaluated strategy fails a gate criterion that does not depend on the trial count (Newey-West |t| >= 2.0)",
           "p": 0.97},
    "R8": {"package": "C2", "name": "The elimination flags follow the written rules X1-X6 and X8",
           "holds_if": "FB71's reading of each rule applied to the recorded survival-period statistics reproduces every agent's eliminated_by set exactly (economic, "
                       "combination and random agents; X7 is a data rule and is not re-derived). FB71's readings: X1 net max drawdown < 1.25 x the universe's; "
                       "X2 chosen variant's selection net mean < 0 and survival net mean < 0; X3 beta > 1.3 or average largest sector share > 0.40 or the "
                       "two-worst-months excess < -0.08; X4 average cost per side > 0.0030 or unfilled share > 0.02 or days to exit > 1; X5 survival gross t < 1.0 "
                       "and (ranking agents) rank-correlation t < 1.0; X6 survival net mean < 0 with the selection-period adaptation t >= 1.5, or placebo percentile < 0.5; "
                       "X8 ranking: quintile order <= 0, events: survival gross mean < 0",
           "p": 0.50},
    "R9": {"package": "C2", "name": "Support follows the written rule and nothing was advanced",
           "holds_if": "FB71's Holm step-down (alpha 0.05) over the one-sided p of the survival-period statistic (rank-correlation t for ranking agents, gross excess t for "
                       "events) together with deflated Sharpe >= 0.95 reproduces every agent's 'supported' flag, and no agent is marked advanced",
           "p": 0.85},
    "R10": {"package": "C2", "name": "Random agents went through the same adaptation as economic agents",
            "holds_if": "every random agent has the same number of variants as the economic ranking agents and its chosen variant is the one with the highest "
                        "selection-period rank-correlation t, as the adaptation rule says for economic agents",
            "p": 0.75},
    "R11": {"package": "C2", "name": "BOT 3's H71-0005 test carries every control in FB71's handoff",
            "holds_if": "the protocol and result name: a point-in-time universe, non-financial companies, assets of at least $1bn, accruals from the latest 10-K "
                        "available at formation, returns after costs, sector-relative returns, and the fundamental check on next-year change in net income / assets",
            "p": 0.80},
    "R12": {"package": "C2", "name": "H71-0005's reported return statistics are internally consistent",
            "holds_if": "t = mean / se within 0.001 for both return series, n = 48 holding months (2017-01..2020-12), and the stated verdicts follow the stated rules",
            "p": 0.90},
    "R13": {"package": "C2", "name": "FB71's own panel reproduces the direction of BOT 3's fundamental result on the same formation years",
            "holds_if": "S&P 500 non-financial companies with assets of at least $1bn, fiscal years ending 2016-2019 (10-Ks first filed inside formations "
                        "2016-12..2020-11): low-accrual quintile median next-year change in net income / assets minus the high quintile's is at least +1 point",
            "p": 0.85},
    "R14": {"package": "C2", "name": "FB71's panel gives a fundamental spread close to BOT 3's",
            "holds_if": "R13's low-minus-high spread within 2 percentage points of BOT 3's (+3.07 - (-1.24) = +4.31 points), despite the different universe "
                        "(S&P 500 members against FB40's point-in-time universe)",
            "p": 0.55},
    "R15": {"package": "C2", "name": "BOT 3's escalation figure holds: every tested long-only agent's drawdown lies outside the 8% paper kill switch, in the 27-37% range",
            "holds_if": "every economic and combination agent's survival-period net max drawdown is between -37.5% and -26.5%",
            "p": 0.70},
}


def spec_hash(cid: str) -> str:
    return hashlib.sha256(json.dumps(CHECKS[cid], sort_keys=True).encode()).hexdigest()[:16]
