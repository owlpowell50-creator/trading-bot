"""
cohort.py - Financial Brain 63.1: many historical decisions under one frozen protocol. Research only: no order is ever
sent anywhere; each case is its own hypothetical $100,000 cash account.

This module holds the decision-critical parts (protocol, guard, case loading, the decision record); data collection,
outcome and simulation are in tools/fb631/collect.py, the command line in tools/fb631/__main__.py.

Stages (each is its own process; network stages run in GitHub Actions, see .github/workflows/fb631.yml):

  freeze     write data/fb631/protocol.json (rules, dates, strata, engines, code hashes, config hash). Refuses to run
             twice. Everything after this reads the protocol and refuses to run if the decision code changed.
  strategy   tools/fb631/backtest.py (the exact strategy over 2016-2025; its trades feed 63.1's quant line)
  snapshot   select every case by the protocol's hash order and freeze what was knowable at 16:30 New York on its
             decision day (prices, SEC facts and filings, a second source for large moves, news archive, shares by
             class, the 10-year yield, both quant records)
  decide     one guarded process per case (an audit hook refuses to open any repository file outside that case's
             snapshot and program code) runs cio-631 (the protocol's decision) and cio-630 (comparison) and writes an
             immutable decision record with its SHA-256
  outcome    refused unless every decision record exists and matches its hash; downloads what happened afterwards
  simulate   approved buys under 63.0's execution rule; the candidate order's counterfactual for every other decision;
             the SPY benchmark; a labelled synthetic execution fixture when no buy was approved
  audit      independent checks per case (tools/fb631/audit.py)
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
DATA = Path(os.environ.get("FB631_DATA") or ROOT / "data" / "fb631")    # tests point it at a temporary folder
PROTO = DATA / "protocol.json"
CASES = DATA / "cases"
STRAT = DATA / "strategy"
STAGE = DATA / "STAGE"
PRICE_COLS = ["date", "open", "high", "low", "close", "volume", "adjclose_pit"]
DECISION_CODE = ["tools/fb631/strategy.py", "tools/fb631/pitfund.py", "tools/fb631/continuity.py", "tools/fb631/pricecheck.py",
                 "tools/fb631/events.py", "tools/fb631/frozen/cio_630.py", "tools/fb631/cohort.py", "tools/fb46/cio.py", "tools/fb46/cro.py",
                 "tools/fb46/common.py", "tools/fb46/dataq.py", "bot/technical/agent.py", "bot/technical/signal.py", "bot/technical/analysis.py",
                 "bot/technical/weekly.py", "bot/opportunity/indicators.py", "bot/opportunity/agent.py", "bot/reality/pit.py",
                 "tools/factor_data.py", "tools/fb63/research.py", "tools/fb63/decide.py", "tools/fb63/quant.py", "tools/fb63/common.py"]
OTHER_CODE = ["tools/fb631/backtest.py", "tools/fb631/collect.py", "tools/fb631/__main__.py", "tools/fb631/shares.py",
              "tools/fb631/newsarchive.py", "tools/fb631/audit.py", "tools/fb63/fetch.py"]


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha_file(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def canon(x) -> str:
    return json.dumps(x, sort_keys=True, separators=(",", ":"), default=str)


def write_json(p: Path, x) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(x, indent=1, default=str) + "\n")


def read_json(p: Path):
    return json.loads(Path(p).read_text())


# ------------------------------------------------------------------------------------------------ protocol
def decision_dates() -> list:
    from tools.fb631.strategy import sessions
    S = sessions()
    return [max(x for x in S if x[:7] == f"{y}-{m}") for y in (2022, 2023, 2024, 2025) for m in ("03", "09")]


STRATA = {"S1": "FB40 universe rank 1-333 by 3-month dollar volume (large)",
          "S2": "rank 334-666 (mid)",
          "S3": "rank 667-1000 (small)",
          "S4": "SPAC-derived company (tools/fb631/continuity.py: an 8-K item 5.06 or a SPAC-like former name; combination before the "
                "decision), any rank, not already picked that day"}


def protocol_body() -> dict:
    return {
        "id": "FB631-PROTOCOL-1",
        "title": "Financial Brain 63.1: frozen protocol for the multi-case historical validation",
        "status": "FROZEN before any case is selected and before the strategy backtest runs",
        "author": "claude-3 (Trading bot 3), coordination and historical validation",
        "strategy_version": {"decision": "cio-631", "comparison": "cio-630",
                             "definition": "tools/fb631/strategy.py (module docstring); cio-630 reproduces the 63.0 NuScale decision exactly "
                                           "(tests/test_fb631.py: StrategyExact)"},
        "decision_dates": decision_dates(),
        "decision_time": "16:30 New York on each decision day (after the close)",
        "universe": "the Financial Brain 40.0 point-in-time universe at the end of the decision month (tools/factor_data.py rules, delisted stocks "
                    "included, no survivorship filter)",
        "strata": STRATA,
        "selection": {"order": "within a stratum, candidates sorted by SHA-256 of 'FB631|<decision day>|<stratum>|<ticker>' ascending: fixed by the "
                               "ticker list alone, blind to any price or filing after the decision",
                      "pick": "the first candidate passing every eligibility check, in order; failures are logged with the reason; a pick is never "
                              "replaced after selection, whatever happens next",
                      "cases": "one per stratum per decision day: 8 days x 4 strata = up to 32 cases (a stratum with no eligible candidate is "
                               "recorded as EMPTY, not filled from elsewhere)"},
        "eligibility": ["SEC filer with at least 3 annual (10-K) revenue values first filed before the decision day (tools/factor_data.extract, "
                        "as 63.0)", "not a financial company: SIC outside 6000-6799 (as 63.0: the fundamental engine has no bank metrics)",
                        "at least 300 daily bars on or before the decision day and a bar dated that day (Yahoo, as 63.0)",
                        "price sources agree on the share basis (Yahoo vs Alpaca later-split check, as 63.0)", "close >= $5 on the decision day",
                        "stratum S4 only: SPAC-derived with the combination before the decision"],
        "information_cutoffs": {"prices": "bars dated on or before the decision day, later splits undone, total return from dividends to that day",
                                "sec_values": "cio-630: filed before the decision day; cio-631: EDGAR acceptance before 16:30 New York (snapshot keeps "
                                              "values filed on or before the day; each engine applies its own rule)",
                                "filings": "accepted before 16:30 New York on the decision day",
                                "second_source": "Alpaca SIP one-day returns on days with a move of 25% or more in the last 261 sessions, saved "
                                                 "as a 1.0-based index (no Alpaca price is stored)",
                                "news": "SEC 8-K accepted before the cutoff (with exhibit 99.1 headlines), Alpaca stories created before it, FOMC calendar; no "
                                        "independent news index (not an approved service)",
                                "macro": "FRED DGS10 observations dated before the decision day",
                                "quant": "cio-630: 63.0's two-line monthly rule from 2016-12 to the month before the decision (halves 2017-2020 and "
                                         "2021-decision month, as pre-registered in 63.0); cio-631: strategy.validated_edge on the cio-631 backtest "
                                         "trades closed before the decision day"},
        "risk_limits": "tools/fb46/cro.py gate (fb46-cro-2) with 02 - Risk Limits.md as on the code commit; $500 risk per trade (0.5% of the "
                       "account), $10,000 maximum notional, 15% stop",
        "execution": "tools/fb631/strategy.trade = 63.0's rule: market buy at the next session's open + 10 bp (wait at most 5 sessions), at most "
                     "1% of that session's volume, stop at 85% of the decision close (gaps fill at the lower of open and stop, - 10 bp), "
                     "otherwise sell at the close of the last session on or before the same day a year later - 10 bp; dividends credited "
                     "by ex date on the decision day's share basis; a symbol that stops trading exits at its last close (flagged)",
        "horizons": {"primary": "12 months (strategy.horizon_end)", "secondary": "63 trading days: tools/fb46/cio.py's own evaluation "
                     "(NO TRADE / REJECTED 'costly' if the stock beats SPY by more than 10 points; APPROVED 'wrong' if it trails by more than 10)"},
        "benchmark": "SPY bought with the same notional, dates, costs and dividends (strategy.benchmark); the cash baseline",
        "failure_handling": ["a stage that cannot run for a case records BLOCKED with the reason; the case stays in the results",
                             "no case is replaced, re-selected or dropped after selection",
                             "missing outcome bars: exit at the last available close, flagged 'data ended'",
                             "an engine error in a decision is recorded as ERROR (never retried with other inputs)"],
        "decision_quality_rule": {"process": "GOOD when the case's audit finds no process defect (point-in-time, seal order, reproducibility, "
                                             "rules applied); otherwise BAD with the defect named",
                                  "outcome": "BUY: positive if the trade beat SPY over the same dates; any other decision: positive unless "
                                             "the candidate order would have beaten SPY by more than 10 points (63.0's 'costly' rule, on the "
                                             "12-month trade)"},
        "acceptance_criteria": ["every case snapshot has a manifest with SHA-256 per file and no value after its cutoff",
                                "every decision record was committed before any outcome file of that case (git commit order)",
                                "the decision process's guard was on and logged every refused read",
                                "the audit re-runs every decision from its snapshot in a fresh process with identical results",
                                "the audit recomputes every simulated trade and benchmark independently within $0.01",
                                "the adversarial tests (tests/test_fb631.py Adversarial, 20 tests) all pass",
                                "a profitable result is NOT a criterion; a forced buy is never made"],
        "synthetic_execution_fixture": "only if no case is approved: a clearly labelled synthetic bar series exercising entry, the volume cap, "
                                       "a split, a dividend, a gap through the stop and the horizon exit, checked against an independent "
                                       "implementation; it demonstrates the machinery, never skill",
        "not_allowed": ["tuning any parameter on NuScale or on any case outcome", "changing the protocol after selection (amendments only for "
                        "data-collection code, each with its reason, never for decision code)", "real orders, the paper bots, the owner's "
                        "30-day experiment", "paid data"],
    }


def code_hashes() -> dict:
    return {f: sha_file(ROOT / f) for f in DECISION_CODE + OTHER_CODE if (ROOT / f).exists()}


def git_head() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def freeze() -> int:
    if PROTO.exists():
        print("protocol already frozen: refusing to overwrite it")
        return 1
    body = protocol_body()
    body["frozen_at"] = now()
    body["code_commit_at_freeze"] = git_head()
    body["code_sha256"] = code_hashes()
    body["datasets"] = {"fb40_caches": "GitHub Actions caches factor-sec-* and factor-prices-* (tools/factor_data.py, FB40-PROTOCOL-A1)",
                        "sec": "EDGAR companyfacts / submissions fetched in each stage; the fetch time is recorded per file",
                        "prices": "Yahoo chart API (saved, as 63.0), Alpaca SIP (compared, never saved)",
                        "backtest": "data/fb631/strategy (SHA-256 recorded in each case's quant record)"}
    body["config_sha256"] = hashlib.sha256(canon({k: v for k, v in body.items() if k != "config_sha256"}).encode()).hexdigest()
    write_json(PROTO, body)
    print(f"protocol frozen: config {body['config_sha256']}, commit {body['code_commit_at_freeze']}")
    return 0


def check_protocol(strict_decision_code: bool = True) -> dict:
    P = read_json(PROTO)
    h = hashlib.sha256(canon({k: v for k, v in P.items() if k != "config_sha256"}).encode()).hexdigest()
    changed = [f for f in DECISION_CODE if P["code_sha256"].get(f) != (sha_file(ROOT / f) if (ROOT / f).exists() else None)]
    amended = [f for f in OTHER_CODE if P["code_sha256"].get(f) != (sha_file(ROOT / f) if (ROOT / f).exists() else None)]
    amend_log = read_json(DATA / "amendments.json") if (DATA / "amendments.json").exists() else []
    undocumented = [f for f in amended if not any(f in a.get("files", []) for a in amend_log)]
    ok = h == P["config_sha256"] and not (strict_decision_code and changed) and not undocumented
    return {"ok": ok, "config_sha256": P["config_sha256"], "config_intact": h == P["config_sha256"], "decision_code_changed": changed,
            "other_code_changed": amended, "undocumented_changes": undocumented}


def require_protocol():
    c = check_protocol()
    if not c["ok"]:
        raise SystemExit(f"protocol check failed: {json.dumps(c)}")
    return c


# ------------------------------------------------------------------------------------------------ decide (guarded)
_GUARD = {"on": False, "blocked": []}


def install_guard(case_dir: Path):
    root = os.path.realpath(ROOT)
    allow = [os.path.realpath(p) for p in (case_dir / "snapshot", case_dir / "decision", ROOT / "tools", ROOT / "bot", ROOT / "vendor",
                                           ROOT / "state" / "reality" / "calendar.json", PROTO)]

    def ok(path) -> bool:
        if isinstance(path, int):
            return True
        p = os.path.realpath(os.fsdecode(path))
        if not (p == root or p.startswith(root + os.sep)):
            return True
        return any(p == a or p.startswith(a + os.sep) for a in allow)

    def hook(event, args):
        if not _GUARD["on"]:
            return
        if event in ("open", "os.listdir", "os.scandir") and args and not ok(args[0]):
            p = os.fsdecode(args[0])
            _GUARD["blocked"].append(p)
            raise PermissionError(f"FB63.1 guard: {p} is outside this case's frozen snapshot")

    sys.addaudithook(hook)
    _GUARD["on"] = True


def read_csv(p: Path) -> list:
    from tools.fb63.common import read_csv as rc          # 63.0's own reader
    return rc(p)


def load_case(snap: Path) -> dict:
    ident = read_json(snap / "identity.json")
    sym = ident["symbol_at_decision"]
    with gzip.open(snap / "sec_companyfacts.json.gz", "rt") as fh:
        cf = json.load(fh)
    na = read_json(snap / "news_archive.json")
    second = read_json(snap / "second_source.json")["index"]
    etf = ident.get("sector_etf_for_context")
    d = read_json(snap / "MANIFEST.json")["decision_day"]
    return {"symbol": sym, "cik": ident["cik"], "name": ident["name_at_decision"], "sic": ident.get("sic"), "date": d,
            "rows": read_csv(snap / f"prices_{sym}.csv"), "spy_rows": read_csv(snap / "prices_SPY.csv"),
            "sector_rows": read_csv(snap / f"prices_{etf}.csv") if etf and etf != "SPY" and (snap / f"prices_{etf}.csv").exists() else None,
            "cf": cf, "filings": read_json(snap / "sec_filings.json")["filings"], "former_names": ident.get("former_names_until_decision") or [],
            "news": {"items": na["alpaca"]["items"]}, "macro": read_json(snap / "macro.json"),
            "second": second or None, "second_label": "Alpaca SIP one-day return (index)" if second else ""}


def slim(r: dict) -> dict:
    """The decision record of one version (large tables kept, bars never)."""
    v = {k: {kk: vv for kk, vv in x.items() if kk not in ("table", "fb45")} for k, x in r["views"].items()}
    v["technical"]["fb45_summary"] = {k: r["views"]["technical"]["fb45"].get(k) for k in ("stance", "rule_version", "assessment", "daily", "weekly")
                                      if k in r["views"]["technical"].get("fb45", {})}
    return {"version": r["version"], "final_engine_decision": r["final"], "spec_decision": r["spec_decision"],
            "cio_engine_decision": r["cio_engine_decision"], "why": r["why"], "stances": r["stances"], "contradictions": r["contradictions"],
            "dissent": r["dissent"], "risk_review": r["risk"], "challenges": r["challenges"], "challenge_veto": r["challenge_veto"],
            "next_report": r["next_report"], "identity_check": r["identity_check"], "valuation": r["valuation"], "views": v,
            "fundamental_table": r["fundamental_table"], "order": r["order"]}


def decide_one(cid: str, out_dir: Path = None) -> int:
    """Runs in its own process: the guard cannot be removed once installed."""
    from tools.fb631 import strategy as ST
    case = CASES / cid
    snap = case / "snapshot"
    dest = out_dir or (case / "decision")
    if out_dir is None:                                  # the real decision (out_dir: the audit's reproduction in a temp folder)
        if (dest / "decision.json").exists():
            print(f"{cid}: decision already frozen: refusing to overwrite it")
            return 1
        if (case / "outcome").exists():
            print(f"{cid}: outcome data exists before the decision: the seal is broken, refusing")
            return 1
    ST.env_dir()
    ST.sessions()
    eng = {f: sha_file(ROOT / f) for f in DECISION_CODE}
    install_guard(case)
    man = read_json(snap / "MANIFEST.json")
    bad = [f for f, x in man["files"].items() if sha_file(snap / f) != x["sha256"]]
    if bad:
        raise SystemExit(f"snapshot files changed after freezing: {bad}")
    C = load_case(snap)
    Q = read_json(snap / "quant.json")
    recs = {}
    for v in ("cio-631", "cio-630"):
        try:
            recs[v] = slim(ST.decide(v, C, quant=Q[v]))
        except Exception as e:  # noqa: BLE001
            recs[v] = {"version": v, "final_engine_decision": "ERROR", "spec_decision": "ERROR", "why": f"{type(e).__name__}: {str(e)[:300]}"}
    rec = {"case": cid, "kind": "investment_decision", "immutable": True, "decision_timestamp": ST.decision_time(date.fromisoformat(C["date"])).isoformat(),
           "computed_at": now(), "company": {"symbol": C["symbol"], "cik": C["cik"], "name": C["name"], "sic": C["sic"]},
           "protocol_decision": recs["cio-631"].get("spec_decision"), "protocol_version": "cio-631", "decision": recs["cio-631"],
           "comparison_cio_630": recs["cio-630"],
           "integrity": {"snapshot_manifest_sha256": sha_file(snap / "MANIFEST.json"), "protocol_config_sha256": read_json(PROTO)["config_sha256"],
                         "decision_code_sha256": eng, "guard": {"on": _GUARD["on"], "blocked_attempts": _GUARD["blocked"]}}}
    dest.mkdir(parents=True, exist_ok=True)
    write_json(dest / "decision.json", rec)
    h = sha_file(dest / "decision.json")
    (dest / "DECISION.sha256").write_text(f"{h}  decision.json\n")
    print(json.dumps({"case": cid, "symbol": C["symbol"], "cio-631": recs["cio-631"].get("spec_decision"), "cio-630": recs["cio-630"].get("spec_decision"),
                      "sha256": h, "guard_blocked": len(_GUARD["blocked"])}))
    return 0


def case_ids() -> list:
    return sorted(p.name for p in CASES.iterdir() if (p / "snapshot" / "MANIFEST.json").exists()) if CASES.exists() else []


def decide_all() -> int:
    require_protocol()
    rc = 0
    for cid in case_ids():
        if (CASES / cid / "decision" / "decision.json").exists():
            continue
        r = subprocess.run([sys.executable, "-m", "tools.fb631", "decide-one", cid], cwd=ROOT)
        rc |= r.returncode
    return rc


def verify_decisions() -> list:
    bad = []
    for cid in case_ids():
        p = CASES / cid / "decision" / "decision.json"
        if not p.exists():
            bad.append(f"{cid}: no decision")
            continue
        want = (CASES / cid / "decision" / "DECISION.sha256").read_text().split()[0]
        if sha_file(p) != want:
            bad.append(f"{cid}: decision hash mismatch")
    return bad
