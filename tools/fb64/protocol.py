"""
FB64-PROTOCOL-1 and the experiment registry (Financial Brain 64.0, phases 3-5).

The protocol is written once (freeze), before any case is selected and before any outcome is revealed. It is stored in
data/fb64/protocol.json in the shape BOT 3's FB63.1 pipeline reads (config_sha256, code_sha256, decision_dates), so that
pipeline's own checks refuse to run if the protocol or the decision code changes. Everything else about the experiment
is recorded in the append-only, hash-chained registry state/fb64/registry.jsonl: registration, freeze, each stage,
amendments and results are new entries; nothing is edited.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "fb64"
PROTO = DATA / "protocol.json"
REGISTRY = ROOT / "state" / "fb64" / "registry.jsonl"
ID = "FB64-PROTOCOL-1"

# chronological cohorts, purged: each cohort's first decision is after the previous cohort's last one-year horizon ends
COHORTS = {
    "A": {"role": "ENGINEERING AND DEVELOPMENT: debugging, calculation checks, the FB65 search for recurring mistakes",
          "dates": ["2017-03-31", "2017-09-29"]},
    "B": {"role": "FROZEN HISTORICAL EVALUATION: selected by this protocol, never used to adjust the strategy being evaluated",
          "dates": ["2018-12-31", "2019-06-28", "2019-12-31", "2020-06-30", "2020-12-31", "2021-06-30", "2021-12-31"]},
    "C": {"role": "RESERVED FUTURE VALIDATION: dates and rules registered now; not selected, decided or revealed until a strategy "
                  "revision developed on cohort A needs an untouched test",
          "dates": ["2024-06-28", "2024-12-31"]},
}
# the 11 sectors as BOT 3's SIC map defines them (tools/fb63/fetch.SECTOR_ETF); Financials and Real Estate are SIC 6000-6799,
# which the frozen engine cannot analyse (no bank or REIT metrics) and its eligibility rule excludes
SECTORS = {"XLK": "Information Technology", "XLV": "Health Care", "XLF": "Financials", "XLE": "Energy", "XLI": "Industrials",
           "XLY": "Consumer Discretionary", "XLP": "Consumer Staples", "XLU": "Utilities", "XLRE": "Real Estate", "XLB": "Materials",
           "XLC": "Communication Services"}
INELIGIBLE = {"XLF": "SIC 6000-6799: the frozen engine has no bank metrics (FB63.1 eligibility rule)",
              "XLRE": "SIC 6500-6799 REITs and real estate: same rule"}
FB64_CODE = ["tools/fb64/protocol.py", "tools/fb64/select.py", "tools/fb64/pipeline.py"]


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def canon(x) -> str:
    return json.dumps(x, sort_keys=True, separators=(",", ":"), default=str)


def sha_file(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def cases_of(cohort: str) -> list:
    return [(d, s) for d in COHORTS[cohort]["dates"] for s in SECTORS if s not in INELIGIBLE]


def case_id(cohort: str, d: str, sector: str) -> str:
    return f"FB64-{cohort}-{d}-{sector}"


def body() -> dict:
    from tools.fb631 import cohort as CO
    return {
        "id": ID, "title": "Financial Brain 64.0: the historical decision challenge (up to 100 cases)",
        "status": "FROZEN before any FB64 case is selected and before any FB64 outcome is revealed",
        "author": "claude-2 (Trading bot 2), running FB64 because BOT 3 was not working on it (owner, 6 Dec 2026)",
        "strategy_version": {"decision": "cio-631", "comparison": "cio-630",
                             "definition": "tools/fb631/strategy.py as on main at the freeze commit; its decision code files and their SHA-256 are below. "
                                           "cio-631.1 (BOT 3's crash and stop-rounding fixes) is not on main at the freeze and is not used"},
        "pipeline": "BOT 3's FB63.1 stages (tools/fb631: snapshot, guarded decide, outcome, simulate, audit) pointed at data/fb64 through FB631_DATA; "
                    "the selection walk is tools/fb64/select.py (sector strata)",
        "cohorts": COHORTS,
        "decision_dates": [d for c in ("A", "B") for d in COHORTS[c]["dates"]],
        "reserved_dates": COHORTS["C"]["dates"],
        "decision_time": "16:30 New York on each decision day (tools/fb631/strategy.decision_time)",
        "purging": "A's last horizon ends 2018-09-28 < B's first decision 2018-12-31; B's last horizon ends 2022-12-30 < C's first decision 2024-06-28",
        "universe": "the Financial Brain 40.0 point-in-time universe at the end of the decision month (top 1,000 by 3-month dollar volume, price >= $5, "
                    "one symbol per filer, delisted stocks included: no survivorship filter)",
        "strata": {s: SECTORS[s] + (f": INELIGIBLE ({INELIGIBLE[s]})" if s in INELIGIBLE else " (SIC map tools/fb63/fetch.SECTOR_ETF)") for s in SECTORS},
        "selection": {"order": "within a (decision day, sector), universe members sorted by SHA-256 of 'FB64|<day>|<sector>|<ticker>' ascending: "
                               "fixed by the ticker list alone, blind to anything after the decision",
                      "pick": "the first member passing every eligibility check in that order; every skip is logged with its reason; a pick is never "
                              "replaced; a stratum with no eligible member is EMPTY, never filled from elsewhere; a ticker is picked at most once per day",
                      "cases": "9 eligible sectors x 2 dates (A) = 18; 9 x 7 (B) = 63; 9 x 2 (C) = 18 reserved: 99 in all (the spec's limit is 100)"},
        "eligibility": ["the member's SIC maps to the stratum's sector (tools/fb63/fetch.sector_etf)",
                        "SEC filer with at least 3 annual revenue values first filed before the decision day (as FB63.1)",
                        "not a financial company (SIC outside 6000-6799)",
                        "at least 300 daily bars on or before the decision day and a bar dated that day (Yahoo)",
                        "price sources agree on the share basis (Yahoo vs Alpaca later-split check)", "close >= $5 on the decision day"],
        "information_cutoffs": "as FB63.1 (tools/fb631 finalize_snapshot): prices to the decision day, SEC values and filings accepted before 16:30 New "
                               "York, a second source for 25% moves, 8-K news archive, FOMC calendar, the 10-year yield before the day; the quant "
                               "record uses only backtest trades closed before the day (strategy.validated_edge)",
        "quant_source": "data/fb64/strategy: a byte copy of BOT 3's FB63.1 backtest (trades.jsonl.gz, backtest.json); hashes below",
        "risk_limits": "hypothetical $100,000 cash account per case; $500 risk per trade, at most $10,000 notional, 15% stop (tools/fb631/strategy); "
                       "the FB46 risk officer reviews every candidate order",
        "execution": "tools/fb631/strategy.trade: market buy at the next open + 10 bp, at most 1% of that session's volume, stop at min(open, stop) - 10 bp, "
                     "else the horizon close - 10 bp; cash dividends by ex date; splits on the decision day's share basis",
        "horizons": {"primary": "one year (the last session on or before the same day a year later)", "checkpoint": "63 sessions"},
        "benchmark": "SPY with the same dates, notional, costs and dividends; the sector fund for context",
        "accounting": "every candidate order is re-simulated by BOT 2 (tools/fb66/crossbot.simulate) and its event ledger must reconcile; a case whose ledger "
                      "fails is FAILED, its return not reported",
        "audits": ["BOT 3's audit (tools/fb631/audit.py A1-A8)", "BOT 2's independent audit (tools/fb66/audit631.py S1-S6, code BOT 3 did not write)"],
        "failure_handling": "an engine ERROR, a stage failure or a failed audit keeps the case and marks it; nothing is re-run to get a better answer; a serious "
                            "bug found later is a versioned corrected evaluation next to the original",
        "pre_registered": {
            "reliability": "the phase 8 counts: selected, completed, blocked, invalid source data, look-ahead violations, audits passed and failed, accounting "
                           "failures, decisions by type, risk vetoes, rule violations, provenance failures, corporate-action errors, missing data, repeatability",
            "expected_decisions": "every FB64 decision date has NO VALIDATED EDGE in the quant record (checked before freezing: 0 formation months to 55 with "
                                  "closed trades, never passing the bar), so cio-631 is expected to approve no buy; this is stated before selection, not found after",
            "H-FB64-1": "In cohort B, the cases where the CIO's fundamental AND technical stances are both SUPPORTIVE (its research view without the quant gate) "
                        "have a higher mean one-year excess return over SPY for the candidate order (same execution rule) than the other completed cases. "
                        "Two-sided permutation test of the difference in means, 10,000 permutations, seed 6400, alpha 0.05; bootstrap 95% intervals per "
                        "group, seed 6401; fewer than 5 cases in a group = INCONCLUSIVE. Evidence about the research view, not a return anyone earned.",
            "decision_quality": "per case: process (audit) x outcome (FB63.1 rule: a NO TRADE is costly when the candidate beat SPY by more than 10 points)",
            "earnings_dates": "per case: the estimated next report date (tools/fb631/events) vs the first 10-Q, 10-K or 8-K item 2.02 accepted after the "
                              "decision (EDGAR), the out-of-sample check 63.1 lacked",
        },
        "not_allowed": ["real or paper orders", "starting the owner's 30-day experiment", "changing a strategy, a risk limit or the kill switch",
                        "selecting or revealing cohort C before a challenger needs it", "using cohort B to tune anything"],
        "licensed_data": "Yahoo and Alpaca prices stay inside the GitHub run (actions cache fb64-cases-*); each file's SHA-256 is in its case manifest; the "
                         "repo keeps derived records only (decisions, simulations, audits, manifests)",
        "decision_code": CO.DECISION_CODE, "other_code": CO.OTHER_CODE, "fb64_code": FB64_CODE,
    }


def code_hashes() -> dict:
    from tools.fb631 import cohort as CO
    out = {}
    for f in CO.DECISION_CODE + CO.OTHER_CODE + FB64_CODE:
        p = ROOT / f
        out[f] = sha_file(p) if p.exists() else None
    return out


def git_head() -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def freeze() -> dict:
    if PROTO.exists():
        raise SystemExit("protocol already frozen: refusing to overwrite it")
    src = ROOT / "data" / "fb631" / "strategy"
    dst = DATA / "strategy"
    dst.mkdir(parents=True, exist_ok=True)
    for f in ("trades.jsonl.gz", "backtest.json"):
        shutil.copyfile(src / f, dst / f)
    b = body()
    b["frozen_at"] = now()
    b["code_commit_at_freeze"] = git_head()
    b["code_sha256"] = code_hashes()
    b["quant_source_sha256"] = {f: sha_file(dst / f) for f in ("trades.jsonl.gz", "backtest.json")}
    b["config_sha256"] = hashlib.sha256(canon({k: v for k, v in b.items() if k != "config_sha256"}).encode()).hexdigest()
    PROTO.parent.mkdir(parents=True, exist_ok=True)
    PROTO.write_text(json.dumps(b, indent=1, default=str) + "\n")
    register("protocol_frozen", {"protocol": ID, "config_sha256": b["config_sha256"], "code_commit_at_freeze": b["code_commit_at_freeze"],
                                 "decision_code_sha256": {f: b["code_sha256"][f] for f in b["decision_code"]}, "cohorts": COHORTS,
                                 "cases_planned": {c: len(cases_of(c)) for c in COHORTS}, "evaluation_status": "FROZEN, NOT STARTED"})
    return b


def check() -> dict:
    """The protocol and every code file it pins, as BOT 3's check does, plus FB64's own files (changes need an amendment)."""
    P = json.loads(PROTO.read_text())
    h = hashlib.sha256(canon({k: v for k, v in P.items() if k != "config_sha256"}).encode()).hexdigest()
    amend = json.loads((DATA / "amendments.json").read_text()) if (DATA / "amendments.json").exists() else []
    changed = [f for f, x in P["code_sha256"].items() if x != (sha_file(ROOT / f) if (ROOT / f).exists() else None)]
    decision = [f for f in changed if f in P["decision_code"]]
    undocumented = [f for f in changed if f not in P["decision_code"] and not any(f in a.get("files", []) for a in amend)]
    q = {f: sha_file(DATA / "strategy" / f) == x for f, x in P["quant_source_sha256"].items()}
    ok = h == P["config_sha256"] and not decision and not undocumented and all(q.values())
    return {"ok": ok, "config_intact": h == P["config_sha256"], "decision_code_changed": decision, "undocumented_changes": undocumented,
            "quant_source_intact": q, "frozen_at": P["frozen_at"], "commit": P["code_commit_at_freeze"]}


def amend(files: list, kind: str, what: str, why: str) -> dict:
    """An engineering amendment (never decision code), recorded before the stage that uses it."""
    p = DATA / "amendments.json"
    a = json.loads(p.read_text()) if p.exists() else []
    if any(f in json.loads(PROTO.read_text())["decision_code"] for f in files):
        raise SystemExit("decision code cannot be amended: a corrected strategy is a new, separately versioned evaluation")
    rec = {"n": len(a) + 1, "made": now(), "files": files, "kind": kind, "what": what, "why": why,
           "new_sha256": {f: sha_file(ROOT / f) for f in files}}
    a.append(rec)
    p.write_text(json.dumps(a, indent=1) + "\n")
    register("amendment", rec)
    return rec


# ------------------------------------------------------------------------------------------------ registry
def register(kind: str, body_: dict, path: Path = None) -> dict:
    from tools.fb46.common import chain_append
    return chain_append(path or REGISTRY, {"kind": kind, "experiment": body_.get("experiment") or ID, **body_})


def registry(path: Path = None) -> list:
    from tools.fb46.common import chain_read
    return chain_read(path or REGISTRY)


def seed_registry():
    """The experiments the registry starts from (read-only references to earlier work) and FB64's own registration."""
    if registry():
        return
    register("experiment", {"experiment": "FB63-CASE-1", "owner": "claude-3", "status": "COMPLETE, IMMUTABLE", "strategy_version": "cio-630",
                            "cases": 1, "where": "data/fb63", "use_now": "defect investigation only (spec phase 2)"})
    register("experiment", {"experiment": "FB631-PROTOCOL-1", "owner": "claude-3", "status": "COMPLETE", "strategy_version": "cio-631 (cio-630 compared)",
                            "cases": 32, "where": "data/fb631", "config_sha256": json.loads((ROOT / "data/fb631/protocol.json").read_text())["config_sha256"],
                            "independent_audit": "state/fb66/audit_fb631.json"})
    b = body()
    register("experiment", {"experiment": ID, "owner": "claude-2", "status": "REGISTERED", "strategy_version": b["strategy_version"],
                            "selection_algorithm": b["selection"], "random_seeds": {"H-FB64-1 permutation": 6400, "H-FB64-1 bootstrap": 6401,
                                                                                    "selection": "none: SHA-256 order"},
                            "eligible_securities": b["universe"], "eligibility": b["eligibility"], "exclusions": INELIGIBLE,
                            "decision_timestamps": b["decision_time"], "dates": {c: COHORTS[c]["dates"] for c in COHORTS},
                            "information_rules": b["information_cutoffs"], "horizons": b["horizons"], "transaction_costs": "10 bp per side",
                            "risk_limits": b["risk_limits"], "benchmark": b["benchmark"], "data_versions": b["quant_source"],
                            "audit_requirements": b["audits"], "pre_registered": b["pre_registered"], "evaluation_status": "NOT FROZEN YET"})
