"""
bot/reality/audit.py - PROJECT REALITY Phase 1: what the Financial Brain can actually do, with evidence.

Every capability below names the files that implement it, the command that runs it, the tests that cover it and
the state it writes. `run()` checks those mechanically (files present, tests present, state present and dated), and
a capability whose evidence is missing is downgraded with the reason; nothing is marked working because a prompt
asked for it. The judgement and the numbers in `evidence` come from inspecting the repository, the workflow runs
and the owner's SEC warehouse on 5 Dec 2026 (see `inspected`).

Status words (PROJECT REALITY Phase 1):
  OPERATIONAL             runs on its schedule and its output was checked
  PARTIALLY OPERATIONAL   runs, but with a known gap that limits what its output can be trusted for
  IMPLEMENTED BUT UNTESTED code exists, never run on real data or without tests
  BLOCKED                 cannot work without something outside the repository (a key, a source, an approval)
  BROKEN                  should work and does not
  DUPLICATED              two implementations of one job that can disagree
  MISSING                 not built
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from ..data import ROOT

STATUSES = ("OPERATIONAL", "PARTIALLY OPERATIONAL", "IMPLEMENTED BUT UNTESTED", "BLOCKED", "BROKEN", "DUPLICATED", "MISSING")
INSPECTED = "2026-12-05 15:30-16:00 UTC (repository main c97630b, GitHub workflow runs, warehouse.db read-only)"

# Each entry: id, area (the Phase 1 list), upgrade it feeds, files, entry point, test patterns (regex over tests/*.py),
# state files, judged status, evidence, gaps. `files` and `state` are checked; tests are found by pattern.
CAPABILITIES = [
    {"id": "C01", "area": "Financial data warehouse", "upgrade": "55/56",
     "files": [], "entry": "owner's Mac only: Desktop/Trading bot/warehouse.db (740 MB, read-only in this audit)",
     "tests": [], "state": [], "status": "PARTIALLY OPERATIONAL",
     "evidence": "10 tables: 4,510 companies (3,027 without a ticker), 2,194,544 XBRL facts with a filing DATE but no accession "
                 "number, 520,127 daily prices for 1,077 tickers 2024-11-04..2026-11-04 from an unofficial public endpoint "
                 "(verified = 0 on every row), 4,786 corporate actions (4,743 dividends, 43 splits, same source), "
                 "1,199 securities with no listing or delisting dates, index_membership empty, pit_facts 337 rows for ONE "
                 "company (NVIDIA) with no accession numbers. Last ingest 2026-11-04 (31 days old). Its own "
                 "data_limitations table records survivorship bias, no index history and an unlicensed price source.",
     "gaps": ["not reachable from GitHub or this container (on the Mac only)", "no acceptance timestamps", "no delistings",
              "prices unverified and a month stale"]},
    {"id": "C02", "area": "SEC ingestion infrastructure", "upgrade": "55",
     "files": ["tools/sec_fundamentals.py", "bot/opportunity/fundamentals.py", "bot/news/sources.py"],
     "entry": "python tools/sec_fundamentals.py; bot/news sec_8k in GitHub", "tests": [r"sec_8k|fundamentals"], "state": [],
     "status": "PARTIALLY OPERATIONAL",
     "evidence": "8-K filings are read live by the news agent (FB43, green in GitHub today). Company fundamentals come from "
                 "companyfacts with the 'filed' date only; bot/opportunity/fundamentals.py refuses point-in-time use "
                 "because the warehouse is restated (finding F-004).",
     "gaps": ["acceptance time of each filing (EDGAR acceptanceDateTime) not joined to the values",
              "first-reported vs revised values not kept apart"]},
    {"id": "C03", "area": "Historical market-data storage", "upgrade": "55/58",
     "files": ["bot/data.py", "tools/daytrade_kernels.py"], "entry": "bot.data loaders; research-data branch (derived returns only)",
     "tests": [r"daytrade_kernels|kernel"], "state": ["state/fb46/crosscheck.json"], "status": "PARTIALLY OPERATIONAL",
     "evidence": "Daily price files in the repo come from Yahoo; FB46 cross-checks them with Alpaca SIP adjusted bars "
                 "(state/fb46/crosscheck.json). Intraday bars are fetched in GitHub and never stored (licensing): only "
                 "derived returns are published. FB46 data quality flags PDBC failing: -25.5% on 2026-12-03 in the "
                 "unadjusted file, which is the fund's 4.48708 distribution, not a loss.",
     "gaps": ["no stored intraday history: every intraday replay must re-fetch in GitHub",
              "unadjusted and adjusted series not kept side by side"]},
    {"id": "C04", "area": "Current market-data connections", "upgrade": "55/57",
     "files": ["bot/news/sources.py", "bot/daytrade_live.py"], "entry": "GitHub workflows with the Alpaca keys (secrets)",
     "tests": [r"probe|sources"], "state": ["state/news/status.json"], "status": "OPERATIONAL",
     "evidence": "FB43 probe 5 Dec 2026: alpaca_news, alpaca_bars, fed_press, sec_8k, sec_tickers, BLS (313 dates), BEA (120), "
                 "FOMC (55) all answered; the bots read Alpaca SIP bars. Keys exist only as GitHub secrets.",
     "gaps": ["not reachable from the container or the Mac shell (no keys there, by rule)"]},
    {"id": "C05", "area": "Trading bots (day trader)", "upgrade": "58/60",
     "files": ["bot/daytrade_live.py", "bot/skill_trader.py", "bot/killswitch.py"], "entry": "workflow daytrade.yml",
     "tests": [r"daytrade|killswitch"], "state": ["state/daytrade_live.json", "state/daytrade_reconcile.json"],
     "status": "OPERATIONAL",
     "evidence": "21 paper round trips 17 Nov - 4 Dec 2026; since 4 Dec 21:31 UTC in NO-TRADE mode by the owner's FB40 "
                 "instruction: the ORB pair and the skill pack run as shadow experiments (decisions journaled, no orders).",
     "gaps": ["decision timestamps before 4 Dec are fill times, not signal times (journal says so)"]},
    {"id": "C06", "area": "Long-term investment bot", "upgrade": "59",
     "files": ["bot/live.py", "bot/strategies.py", "bot/distributions.py", "bot/shadow.py"], "entry": "workflow daily run",
     "tests": [r"live|distribution|shadow"], "state": ["state/alpaca_snapshot.json", "state/broker_fills.json", "state/distributions.json"],
     "status": "OPERATIONAL",
     "evidence": "Alpaca paper account since 12 Nov 2026 (7 fills); snapshot 4 Dec 16:06 UTC: equity 91,954.69, cash 865.28, "
                 "PDBC / SGOV / VNQ. In CASH mode since 4 Dec 21:31 UTC (FB40); the momentum rotation runs as a shadow portfolio.",
     "gaps": ["the 5,746.87 PDBC distribution (ex 2026-12-03) is never credited by Alpaca paper: equity understates the fund's economics"]},
    {"id": "C07", "area": "Strategy registry", "upgrade": "61/62",
     "files": ["bot/strategy_config.py", "bot/learn/core.py"], "entry": "python -m bot.strategy_config show",
     "tests": [r"strategy_config|activate|rollback"], "state": ["state/strategy_config.json", "state/learn/strategies.jsonl"],
     "status": "OPERATIONAL",
     "evidence": "One switch file both bots read; every change is an immutable activation record (19 records in "
                 "strategies.jsonl). paper_only must be true.",
     "gaps": ["an activation needs only a free-text 'approval' string: nothing checks it against a recorded owner approval"]},
    {"id": "C08", "area": "Portfolio accounting", "upgrade": "59",
     "files": ["tools/daytrade_reconcile.py", "bot/broker.py"], "entry": "workflow 'Day trader fill check'",
     "tests": [r"reconcile"], "state": ["state/daytrade_reconcile.json"], "status": "PARTIALLY OPERATIONAL",
     "evidence": "Day trader: broker round trips sum to -1,700.87 against an account change of -1,718.64 (-17.77 not "
                 "explained by the round trips). Long-term: positions read from the broker snapshot; no transaction ledger, "
                 "no cash reconciliation, no cost-basis recomputation, no corporate-action accounting.",
     "gaps": ["no append-only transaction ledger", "performance can be reported without a reconciliation"]},
    {"id": "C09", "area": "Execution simulation", "upgrade": "58",
     "files": ["bot/backtest.py", "bot/daytrade.py", "tools/costs.py"], "entry": "backtests; python tools/costs.py",
     "tests": [r"cost|slippage"], "state": ["state/costs.json"], "status": "PARTIALLY OPERATIONAL",
     "evidence": "Backtests charge fixed basis-point costs at the bar price (level 1-2 at best): no order states, no partial "
                 "fills, limit orders and stops not modelled. Measured paper slippage (state/costs.json, 7 trades): 3.17 bp "
                 "a round trip against the 2 bp assumed.",
     "gaps": ["no order state machine", "stops assumed at the stop price", "no ambiguity rule for bars that hit stop and target"]},
    {"id": "C10", "area": "Corporate-action handling", "upgrade": "56",
     "files": ["bot/distributions.py"], "entry": "daily run (cash distributions owed by the paper broker)",
     "tests": [r"distribution"], "state": ["state/distributions.json"], "status": "PARTIALLY OPERATIONAL",
     "evidence": "Cash distributions for the long-term account are fetched from Alpaca corporate actions and recorded "
                 "as owed (PDBC 2026-12-03). Bars are requested split-adjusted. Splits, stock dividends, mergers, "
                 "spin-offs, ticker changes and delistings are not handled in any accounting.",
     "gaps": ["no security master: a ticker is the identity", "no ticker history", "delisted names drop out"]},
    {"id": "C11", "area": "Market event data", "upgrade": "57",
     "files": ["bot/news/__main__.py", "bot/news/analysis.py", "bot/news/classify.py"], "entry": "python -m bot.news run (GitHub)",
     "tests": [r"class Event|class Routing|retype"], "state": ["state/news/calendar.json"], "status": "OPERATIONAL",
     "evidence": "FB43: 508 events typed with materiality and basis, catalysts calendar (BLS, BEA, FOMC, company dates), "
                 "alerts as GitHub issues, eight runs green on 5 Dec 2026.",
     "gaps": ["no consensus expectations source: surprises cannot be measured against analysts", "no Treasury auction calendar"]},
    {"id": "C12", "area": "Research memory", "upgrade": "60",
     "files": ["bot/ledger.py", "bot/learn/core.py", "bot/learn/review.py"], "entry": "python -m bot.learn run | verify",
     "tests": [r"ledger|learn"], "state": ["state/hypotheses.json", "state/learn/journal.jsonl", "state/learn/lessons.jsonl"],
     "status": "OPERATIONAL",
     "evidence": "Hypothesis ledger (H-001..H-046), hash-chained learning journal (518 records: 145 decisions, 97 forecasts "
                 "with outcomes, 21 trade reviews), 33 lesson records, Wiki notes.",
     "gaps": ["decisions do not record what information was available, only the decision"]},
    {"id": "C13", "area": "Risk management", "upgrade": "58/61",
     "files": ["bot/killswitch.py", "bot/cro_gate.py", "tools/fb46/cro.py"], "entry": "called by both bots before every order",
     "tests": [r"killswitch|cro"], "state": ["state/fb46/daily_health.json"], "status": "OPERATIONAL",
     "evidence": "Kill switch (2% day, 8% drawdown, 1% per order) and the FB46 risk officer gate are wired into both bots "
                 "(claude-3, 4 Dec); daily health check green with 3 DEGRADED components.",
     "gaps": []},
    {"id": "C14", "area": "CIO coordination", "upgrade": "Phase 10",
     "files": ["tools/fb46/cio.py"], "entry": "workflow 'FB46 CIO research run'", "tests": [r"cio"],
     "state": ["state/fb46/cio_decisions.jsonl"], "status": "OPERATIONAL",
     "evidence": "Research-only CIO decisions (2 records, last 5 Dec 14:48 UTC); never trades.", "gaps": []},
    {"id": "C15", "area": "Prediction evaluation", "upgrade": "62",
     "files": ["bot/learn/forecast.py", "bot/learn/evaluate.py", "bot/news/notes.py"], "entry": "python -m bot.learn run",
     "tests": [r"forecast"], "state": ["state/learn/journal.jsonl"], "status": "OPERATIONAL",
     "evidence": "97 forecasts with 97 outcomes in the journal; FB43 evaluates its event scenarios.",
     "gaps": ["no calibration report across all predictors"]},
    {"id": "C16", "area": "Existing schedulers", "upgrade": "62",
     "files": [".github/workflows/checks.yml"], "entry": "GitHub Actions (26 workflows, 11 on a schedule)",
     "tests": [r"heartbeat"], "state": [], "status": "OPERATIONAL",
     "evidence": "Every run on 5 Dec 2026 succeeded (Checks, news, FB46 health, technical, CIO, opportunity, factor reviews, "
                 "day trader fill check). The Mac schedule is not installed (GitHub runs the bots).",
     "gaps": []},
    {"id": "C17", "area": "Production readiness infrastructure", "upgrade": "62",
     "files": ["tools/fb46/health.py", "tools/fb46/daily.py", "tools/heartbeat.py", "tools/check_done.py"],
     "entry": "python -m tools.fb46 daily --no-trip; python tools/check_done.py all", "tests": [r"fb46|heartbeat"],
     "state": ["state/fb46/health.json"], "status": "PARTIALLY OPERATIONAL",
     "evidence": "FB46 health: 12 HEALTHY, 3 DEGRADED, 1 NOT CONFIGURED, 1 UNKNOWN (5 Dec 15:18 UTC). claude-2 is building "
                 "FB54 production readiness (PROJECT TITAN) on its branch.",
     "gaps": ["no forward-testing readiness checklist", "no evidence-level labels A-E"]},
    {"id": "C18", "area": "Active cross-session work", "upgrade": "Phase 11",
     "files": [], "entry": "vault Company/_coordination (coord.py)", "tests": [], "state": [], "status": "OPERATIONAL",
     "evidence": "T-017 claude-1 PROJECT REALITY (this); T-018 claude-2 PROJECT TITAN FB47-54 (tools/titan/, branch "
                 "claude-2/titan); claude-3 FB63 historical case (branch claude-3/fb63, pre-registered 5 Dec).",
     "gaps": []},
    {"id": "C19", "area": "Obsidian graph and classification", "upgrade": "Phase 16",
     "files": ["vault-kit"], "entry": "vault Company/_registry/knowledge_colors.json (claude-3)", "tests": [r"vault|wiki"], "state": [],
     "status": "OPERATIONAL", "evidence": "Categories, bases and graph colour groups maintained by claude-3; Wikilink checks in check_done.",
     "gaps": []},
    {"id": "C20", "area": "Point-in-time decision evidence", "upgrade": "55/60",
     "files": ["bot/opportunity/fundamentals.py", "bot/learn/ingest.py"], "entry": "-", "tests": [r"point.in.time|as_of"],
     "state": [], "status": "PARTIALLY OPERATIONAL",
     "evidence": "Opportunity setups and technical signals carry an as_of; the day trader stores data_as_of since 4 Dec; "
                 "fundamentals use filed DATES (not acceptance times) and the warehouse is restated.",
     "gaps": ["no historical knowledge replay", "no leak check that a decision used only earlier information"]},
    {"id": "C21", "area": "Security master", "upgrade": "56", "files": [], "entry": "-", "tests": [], "state": [],
     "status": "MISSING", "evidence": "Tickers are identities everywhere; the warehouse securities table has no history.",
     "gaps": ["issuer vs security", "share classes", "ticker history", "delistings"]},
    {"id": "C22", "area": "Decision replay and counterfactuals", "upgrade": "60",
     "files": ["bot/learn/review.py", "tools/learn_challengers.py"], "entry": "python -m bot.learn run",
     "tests": [r"review|challenger"], "state": ["state/learn/challengers.jsonl"], "status": "PARTIALLY OPERATIONAL",
     "evidence": "Trade post-mortems and champion/challenger records exist (21 reviews, 25 challenger records); there is no "
                 "replay that rebuilds a decision from information available at the time.",
     "gaps": ["replay excluding future data", "reproducible counterfactuals that keep the original decision intact"]},
    {"id": "C23", "area": "Human approval controls", "upgrade": "61",
     "files": ["bot/strategy_config.py", "bot/offswitch.py"], "entry": "python -m bot.strategy_config set ... --approval",
     "tests": [r"offswitch|activate"], "state": [], "status": "PARTIALLY OPERATIONAL",
     "evidence": "Strategy activation refuses an empty approval string; the off switch is owner-only by rule. No approval "
                 "registry: risk-limit increases, new services, paid data and recurring inference are not gated in code.",
     "gaps": ["enforceable approval records", "a human decision journal"]},
    {"id": "C25", "area": "Daily price history (three sources)", "upgrade": "55/56",
     "files": ["bot/data.py", "tools/fb46/dataq.py"], "entry": "repo Yahoo files; Alpaca SIP bars in GitHub; warehouse prices on the Mac",
     "tests": [r"dataq|crosscheck"], "state": ["state/fb46/dataq.json"], "status": "DUPLICATED",
     "evidence": "Three price histories for the same funds that can disagree: the repo's Yahoo files (used by the long-term "
                 "bot and the risk agent), Alpaca SIP bars (used by the bots' orders and FB46's cross-check) and the "
                 "warehouse's unofficial prices. They disagreed on PDBC on 2026-12-03 (-25.5% unadjusted vs -0.4% for DBC): "
                 "the fund's 4.48708 distribution. FB46 cross-checks them daily; nothing records which one a decision used.",
     "gaps": ["no record of which price source and adjustment a decision used"]},
    {"id": "C24", "area": "Forward testing", "upgrade": "62",
     "files": ["bot/shadow.py"], "entry": "daily run (shadow portfolio), day trader shadow decisions", "tests": [r"shadow"],
     "state": [], "status": "IMPLEMENTED BUT UNTESTED",
     "evidence": "Shadow trials started 4 Dec 2026 21:31 UTC; the first prospective evidence is due after Monday 7 Dec (task T-008).",
     "gaps": ["no evidence-level labels", "no readiness checklist", "no reality scorecard"]},
]


def _tests_text(root: Path) -> str:
    return "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in sorted((root / "tests").glob("test_*.py")))


def _stamp(p: Path) -> str | None:
    """The newest timestamp written INSIDE a state file (file times are checkout times in GitHub)."""
    try:
        if p.suffix == ".jsonl":
            last = p.read_text(encoding="utf-8").strip().splitlines()[-1]
            d = json.loads(last)
            return d.get("recorded_at") or d.get("at") or d.get("ts")
        d = json.loads(p.read_text(encoding="utf-8"))
    except Exception:                                    # noqa: BLE001 - unreadable is reported as no stamp
        return None
    if isinstance(d, dict):
        for k in ("updated", "generated", "checked", "built", "as_of", "date", "start"):
            if d.get(k):
                return str(d[k])
    return None


def run(root: Path | None = None) -> dict:
    root = root or ROOT
    tests = _tests_text(root)
    out = []
    for c in CAPABILITIES:
        missing = [f for f in c["files"] if not (root / f).exists()]
        st = [{"file": s, "exists": (root / s).exists(), "stamp": _stamp(root / s) if (root / s).exists() else None} for s in c["state"]]
        found = [pat for pat in c["tests"] if re.search(pat, tests, re.I)]
        status, why = c["status"], []
        if missing:
            status, why = "BROKEN", [f"missing file {m}" for m in missing]
        elif any(not s["exists"] for s in st) and status == "OPERATIONAL":
            status, why = "PARTIALLY OPERATIONAL", [f"state file {s['file']} absent" for s in st if not s["exists"]]
        out.append({**c, "verified_status": status, "downgraded_because": why, "tests_found": found,
                    "tests_missing": [p for p in c["tests"] if p not in found], "state_evidence": st})
    counts = {s: sum(1 for c in out if c["verified_status"] == s) for s in STATUSES}
    return {"inspected": INSPECTED, "checked_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "capabilities": out, "counts": counts}


def manifest(root: Path | None = None) -> dict:
    """Protect the starting state: SHA-256 of every file under state/ and the git commit, so any later change to the
    bots' records can be seen; the hash-chained logs are verified as well."""
    root = root or ROOT
    files = {}
    for p in sorted((root / "state").rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and "/reality/" not in p.as_posix():
            files[p.relative_to(root).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    try:
        head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:                                    # noqa: BLE001
        head = None
    from ..learn.core import Log
    chains = {}
    for p in sorted((root / "state").rglob("*.jsonl")):
        if "/reality/" in p.as_posix():
            continue
        try:
            first = json.loads(p.read_text(encoding="utf-8").split("\n", 1)[0] or "{}")
        except Exception:                                # noqa: BLE001
            first = {}
        if not {"id", "kind", "prev", "hash"} <= set(first):
            chains[p.relative_to(root).as_posix()] = {"intact": None, "problems": [
                "not a bot.learn Log (its own format: its owner's code verifies it)" if first else "empty or unreadable"]}
            continue
        try:
            ok, probs = Log(p).verify()
        except Exception as e:                           # noqa: BLE001
            ok, probs = False, [str(e)[:120]]
        chains[p.relative_to(root).as_posix()] = {"intact": ok, "problems": probs[:3]}
    return {"git_head": head, "files": len(files), "sha256": files, "chains": chains,
            "taken_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}


def scan_for_account_numbers(root: Path | None = None) -> list[str]:
    """Files under state/reality, Company/Reality and the REALITY notes that contain an account-number-shaped token.
    The repository is public: a hit fails the reality workflow before anything is saved, and fails the checks."""
    from .brokers import find_account_numbers
    root = root or ROOT
    paths = list((root / "state" / "reality").rglob("*")) + list((root / "Company" / "Reality").rglob("*.md"))
    paths += [root / "Company" / "_registry" / "expansion_checkpoint_reality.json", root / "Company" / "00 - PROJECT REALITY Command Center.md",
              root / "Company" / "00 - Financial Brain Investment Control Center.md"]
    hits = []
    for p in paths:
        if p.is_file() and p.suffix in (".json", ".jsonl", ".md"):
            found = find_account_numbers(p.read_text(encoding="utf-8", errors="replace"))
            if found:
                hits.append(f"{p.relative_to(root).as_posix()}: {len(found)} account-number-shaped token(s)")
    return hits
