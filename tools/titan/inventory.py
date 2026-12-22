"""
inventory.py - Financial Brain 54.0: what exists and what actually works (the production readiness registry).

Every component is declared once below (code, tests, schedule, outputs, owner, authorized scope, and the files that hold
its declared evidence). Its STATUS is then computed from evidence gathered now, never from a completion report:

  code present?             the declared paths exist
  tests                     its test module run now in a subprocess (pass / fail counts)
  schedule                  the GitHub Actions job registry of FB46 (last run, failures)
  outputs                   last commit time of its output files (freshness against its cadence)
  functional check          FB46 health components (HEALTHY / DEGRADED / FAILED / UNKNOWN ...)
  strategy evidence         FB46 lab gates and the hypothesis ledger (strategies only)
  release requirements      the ten requirements of release.py, each with its evidence or the reason it is missing

Status ladder (54.0): PROPOSED < IMPLEMENTED BUT UNTESTED < UNIT TESTED < INTEGRATION TESTED < HISTORICALLY VALIDATED
< PAPER VALIDATED < PRODUCTION READY FOR AUTHORIZED SCOPE < ACTIVE; and DEGRADED, BLOCKED, RETIRED.
A research tool is never PRODUCTION READY because its unit tests pass: all ten requirements must hold for its scope.
"""
from __future__ import annotations

import fnmatch
import re
import subprocess
import sys
from pathlib import Path

from .common import ROOT, age_days, git, jread, last_commit_time, now

LADDER = ["PROPOSED", "IMPLEMENTED BUT UNTESTED", "UNIT TESTED", "INTEGRATION TESTED", "HISTORICALLY VALIDATED", "PAPER VALIDATED",
          "PRODUCTION READY FOR AUTHORIZED SCOPE", "ACTIVE"]
OTHER = ["DEGRADED", "BLOCKED", "RETIRED"]

# kind: bot | strategy | agent | engine | dataset | integration ; scope: what it is authorized to do
C = [
    dict(id="bot.long-term", name="Long-term bot (momentum rotation, Alpaca paper)", kind="bot", owner="claude-1", scope="paper trading",
         code=["run.py", "bot/live.py", "bot/strategies.py", "bot/broker.py"], tests=["tests/test_bot.py", "tests/test_e2e.py"], workflow="daily.yml",
         outputs=["state/runs.json", "state/alpaca_snapshot.json"], cadence_days=4, health="Paper-trading infrastructure", bot="long-term",
         evidence={"numerical": "tests/test_bot.py", "failure_modes": "PLAYBOOK.md", "approval": "state/strategy_config.json"}),
    dict(id="bot.day-trader", name="Day trader (ORB pair + skill pack, Alpaca paper)", kind="bot", owner="claude-1", scope="paper trading",
         code=["bot/daytrade_live.py", "bot/skill_trader.py"], tests=["tests/test_bot.py", "tests/test_daytrade_eco.py"], workflow="daytrade.yml",
         outputs=["state/daytrade_live.json"], cadence_days=4, health="Paper accounting (ledger vs broker fills)", bot="day-trader",
         evidence={"numerical": "state/daytrade_reconcile.json", "failure_modes": "PLAYBOOK.md", "approval": "state/strategy_config.json"}),
    dict(id="safety.kill-switch", name="Kill switch, halt file and owner's off switch", kind="integration", owner="claude-1", scope="paper risk control",
         code=["bot/killswitch.py", "bot/offswitch.py"], tests=["tests/test_bot.py"], workflow=None, outputs=[], health="Kill switches (CRO, day-trader halt, owner off switch)",
         evidence={"numerical": "tests/test_bot.py", "failure_modes": "PLAYBOOK.md", "approval": "02 - Risk Limits.md"}),
    dict(id="fb39.learning", name="Learning journal (FB39)", kind="engine", owner="claude-1", scope="research records",
         code=["bot/learn"], tests=["tests/test_learn.py"], workflow="daily.yml", outputs=["state/learn/journal.jsonl"], cadence_days=4,
         health="Learning journal integrity (39.0)", evidence={"numerical": "tests/test_learn.py", "failure_modes": "PLAYBOOK.md", "approval": "Company/_registry/expansion_checkpoint_39.json"}),
    dict(id="fb40.competition", name="Strategy competition protocol (FB40)", kind="engine", owner="claude-1", scope="research",
         code=["tools/fb40_daytrade.py", "tools/fb40_longterm.py"], tests=[], workflow=None, outputs=["state/fb40_daytrade.json"], cadence_days=None,
         health="Strategy testing (FB40 protocol)", evidence={"performance": "state/fb40_daytrade.json", "approval": "Company/_registry/expansion_checkpoint_40.json"}),
    dict(id="fb41.opportunity", name="Trading opportunity agent (FB41)", kind="agent", owner="claude-2", scope="research (setups recorded, never orders)",
         code=["bot/opportunity"], tests=["tests/test_opportunity.py"], workflow="opportunity.yml", outputs=["state/learn/opportunities.jsonl"], cadence_days=4,
         evidence={"numerical": "tests/test_opportunity.py", "performance": "state/opportunity/base_rates.json", "failure_modes": "PLAYBOOK.md",
                   "approval": "Company/_registry/expansion_checkpoint_41.json"}),
    dict(id="fb42.risk", name="Portfolio risk agent (FB42)", kind="agent", owner="claude-3", scope="research",
         code=["tools/risk42"], tests=["tests/test_risk42.py"], workflow="risk42_data.yml", outputs=["state/risk42.json"], cadence_days=8,
         health="Portfolio risk agent (FB42)", evidence={"numerical": "tests/test_risk42.py", "failure_modes": "tools/risk42/review.py"}),
    dict(id="fb43.news", name="Market intelligence agent (FB43)", kind="agent", owner="claude-1", scope="research",
         code=["bot/news"], tests=["tests/test_news.py"], workflow="news.yml", outputs=["state/news/events.json", "state/news/catalysts.json"], cadence_days=2,
         health="News intelligence (FB43)", evidence={"numerical": "tests/test_news.py", "failure_modes": "PLAYBOOK.md",
                                                       "approval": "Company/_registry/expansion_checkpoint_43.json"}),
    dict(id="fb44.trade-review", name="Trade review agent (FB44)", kind="agent", owner="claude-3", scope="research",
         code=["tools/trade_review"], tests=["tests/test_trade_review.py"], workflow=None, outputs=["state/trade_review.json"], cadence_days=None,
         health="Trade review agent (FB44)", evidence={"numerical": "tests/test_trade_review.py", "failure_modes": "tools/trade_review/core.py"}),
    dict(id="fb45.technical", name="Technical market analyst (FB45)", kind="agent", owner="claude-2", scope="research (signals recorded, never orders)",
         code=["bot/technical"], tests=["tests/test_technical.py"], workflow="technical.yml", outputs=["state/learn/technical_signals.jsonl"], cadence_days=4,
         evidence={"numerical": "tests/test_technical.py", "performance": "state/technical/backtest.json", "failure_modes": "PLAYBOOK.md",
                   "approval": "Company/_registry/expansion_checkpoint_45.json"}),
    dict(id="fb46.cio", name="CIO research decision (FB46)", kind="agent", owner="claude-3", scope="research decisions (no orders)",
         code=["tools/fb46/cio.py"], tests=["tests/test_fb46.py"], workflow="fb46_cio.yml", outputs=["state/fb46/cio_decisions.jsonl"], cadence_days=None,
         evidence={"numerical": "tests/test_fb46.py", "failure_modes": "tools/fb46/cio.py"}),
    dict(id="fb46.cro-gate", name="CRO pre-trade gate and paper kill switch (FB46)", kind="integration", owner="claude-3", scope="paper risk control (called by both bots)",
         code=["tools/fb46/cro.py", "bot/cro_gate.py"], tests=["tests/test_cro_gate.py", "tests/test_fb46.py"], workflow=None, outputs=[],
         health="Kill switches (CRO, day-trader halt, owner off switch)", evidence={"numerical": "tests/test_cro_gate.py", "failure_modes": "tools/fb46/cro.py"}),
    dict(id="fb46.health", name="Daily health check and job registry (FB46)", kind="integration", owner="claude-3", scope="monitoring",
         code=["tools/fb46/health.py", "tools/fb46/daily.py"], tests=["tests/test_fb46.py"], workflow="fb46_health.yml", outputs=["state/fb46/daily_health.json"],
         cadence_days=2, evidence={"numerical": "tests/test_fb46.py", "failure_modes": "tools/fb46/health.py"}),
    dict(id="evolution", name="Survival ecosystem (evolution engine)", kind="engine", owner="claude-1", scope="research",
         code=["evolution"], tests=["tests/test_evolution.py"], workflow="evolution_data.yml", outputs=["state/evolution.json"], cadence_days=None, evidence={"numerical": "tests/test_evolution.py", "failure_modes": "PLAYBOOK.md"}),
    dict(id="daytrade.kernels", name="Day-trading research kernels", kind="engine", owner="claude-1", scope="research",
         code=["tools/daytrade_kernels.py"], tests=["tests/test_daytrade_kernels.py"], workflow="daytrade_kernels.yml", outputs=["state/daytrade_kernels.json"],
         cadence_days=None, evidence={"numerical": "tests/test_daytrade_kernels.py"}),
    dict(id="reality", name="PROJECT REALITY core (FB55-62, in progress by claude-1)", kind="engine", owner="claude-1", scope="research",
         code=["bot/reality"], tests=["tests/test_reality.py"], workflow=None, outputs=[], cadence_days=None, evidence={}),
    # datasets
    dict(id="data.prices", name="Price files (Yahoo daily: data/history.csv, universe.csv, indexes.csv, risk42_extra.csv)", kind="dataset", owner="claude-1",
         scope="research data", code=["data/history.csv", "data/universe.csv"], tests=[], workflow="daily.yml", outputs=["data/history.csv"], cadence_days=4,
         health="Market data (price files)", evidence={"numerical": "tools/fb46/dataq.py", "failure_modes": "tools/fb46/dataq.py"}),
    dict(id="data.macro", name="Macro series: Treasury, BLS (state/macro.json)", kind="dataset", owner="claude-1", scope="research data",
         code=["tools/macro.py"], tests=["tests/test_macro.py"], workflow="macro.yml", outputs=["state/macro.json"], cadence_days=4, health="Macro data (FRED)", evidence={"numerical": "tests/test_macro.py", "failure_modes": "tools/macro.py"}),
    dict(id="data.sec", name="SEC fundamentals warehouse (sec-data branch)", kind="dataset", owner="claude-1", scope="research data",
         code=["tools/sec_fundamentals.py"], tests=[], workflow="sec_data.yml", outputs=[], cadence_days=None, health="SEC data",
         evidence={"failure_modes": "tools/fb46/health.py", "limits": "F-004: restated values, not point in time"}),
    dict(id="data.alpaca", name="Alpaca market data and paper broker (GitHub secrets)", kind="dataset", owner="claude-1", scope="paper trading + research data",
         code=["bot/opportunity/marketdata.py"], tests=[], workflow="technical.yml", outputs=["state/technical/latest.json"], cadence_days=4,
         health="Paper-trading infrastructure", evidence={"numerical": "tests/test_opportunity.py", "failure_modes": "bot/opportunity/marketdata.py"}),
]

# Approvals on record, each with where it is recorded. Nothing is inferred: a component missing here has no approval record.
APPROVALS = {
    "bot.long-term": "state/strategy_config.json (owner's written instruction, FB40, 4 Dec 2026: cash paper policy)",
    "bot.day-trader": "state/strategy_config.json (owner's written instruction, FB40, 4 Dec 2026: no-trade paper policy)",
    "safety.kill-switch": "02 - Risk Limits.md (owner's limits)",
    "fb39.learning": "Company/_registry/expansion_checkpoint_39.json", "fb40.competition": "Company/_registry/expansion_checkpoint_40.json",
    "fb41.opportunity": "Company/_registry/expansion_checkpoint_41.json", "fb43.news": "Company/_registry/expansion_checkpoint_43.json",
    "fb45.technical": "Company/_registry/expansion_checkpoint_45.json",
    "fb42.risk": "coordination I-005 / M-0040: owner's FB42 request in claude-3's chat, merged by claude-1 (5 Dec 2026)",
    "fb44.trade-review": "coordination I-008 / M-0040: owner's FB44 request, merged 5 Dec 2026",
    "fb46.cio": "coordination I-009 / M-0040: owner's FB46 request, merged 5 Dec 2026",
    "fb46.cro-gate": "coordination M-0038 / M-0043: owner approved wiring the gate into both bots (5 Dec 2026)",
    "fb46.health": "coordination M-0043: owner approved the daily health schedule (5 Dec 2026)",
}

# Titan's own components are registered by the modules that implement them (see titan_components()).
TITAN = [
    ("titan.readiness", "Production readiness registry and release gate (54)", ["tools/titan/inventory.py", "tools/titan/release.py"]),
    ("titan.security", "Security and permission control (51)", ["tools/titan/security.py"]),
    ("titan.perf", "Independent performance verification (52)", ["tools/titan/perf.py"]),
    ("titan.adversarial", "Adversarial research review (47)", ["tools/titan/adversarial.py"]),
    ("titan.network", "Economic relationship network (48)", ["tools/titan/network.py"]),
    ("titan.regime", "Market regime analyst (50)", ["tools/titan/regime.py"]),
    ("titan.lab", "Experiment laboratory (49)", ["tools/titan/lab.py"]),
    ("titan.allocation", "Capital allocation analyst (53)", ["tools/titan/allocation.py"]),
    ("titan.workflow", "End-to-end research workflow (Phase 9)", ["tools/titan/pipeline.py"]),
]


def titan_components():
    return [dict(id=i, name=n, kind="agent", owner="claude-2", scope="research (no orders)", code=code, tests=["tests/test_titan.py"], workflow="titan.yml",
                 outputs=["state/titan/readiness.json"], cadence_days=None,
                 evidence={"numerical": "tests/test_titan.py", "approval": "owner's PROJECT TITAN request (chat, 5 Dec 2026)",
                           "failure_modes": "Company/00 - PROJECT TITAN Command Center.md"})
            for i, n, code in TITAN]


# ------------------------------------------------------------------------------------------------------------ evidence
_TEST_CACHE: dict = {}


def run_tests(paths, timeout=900):
    """Run test modules now; cached per process. Returns {path: {"ran", "failures", "errors", "skipped", "ok", "detail"}}."""
    out = {}
    for p in paths:
        if p in _TEST_CACHE:
            out[p] = _TEST_CACHE[p]
            continue
        if not (ROOT / p).exists():
            out[p] = {"ok": False, "missing": True, "detail": "test file missing"}
            continue
        mod = p[:-3].replace("/", ".")
        try:
            res = subprocess.run([sys.executable, "-m", "unittest", mod], cwd=ROOT, capture_output=True, text=True, timeout=timeout)
            txt = res.stderr + res.stdout
            ran = int((re.search(r"Ran (\d+) test", txt) or [0, 0])[1])
            fails = int((re.search(r"failures=(\d+)", txt) or [0, 0])[1])
            errs = int((re.search(r"errors=(\d+)", txt) or [0, 0])[1])
            skip = int((re.search(r"skipped=(\d+)", txt) or [0, 0])[1])
            out[p] = {"ran": ran, "failures": fails, "errors": errs, "skipped": skip, "ok": res.returncode == 0 and ran > 0,
                      "detail": txt.strip().splitlines()[-1][:120] if txt.strip() else ""}
        except subprocess.TimeoutExpired:
            out[p] = {"ok": False, "detail": f"timed out after {timeout}s"}
        _TEST_CACHE[p] = out[p]
    return out


def _jobs():
    try:
        from tools.fb46 import health as FH
        return FH.job_registry()
    except Exception as e:  # noqa: BLE001
        return {"jobs": [], "error": f"{type(e).__name__}: {e}", "actions_minutes_7d": None}


def _health():
    try:
        from tools.fb46 import health as FH
        return {c["component"]: c for c in FH.components()}
    except Exception as e:  # noqa: BLE001
        return {"_error": {"status": "UNKNOWN", "detail": f"{type(e).__name__}: {e}"}}


def _lab():
    try:
        from tools.fb46 import lab as FL
        return FL.registry()
    except Exception:  # noqa: BLE001
        return []


def reality_approvals():
    """The owner's approval registry (bot/reality/approvals.py, claude-1): read, never written here."""
    try:
        from bot.reality import approvals as RA
        sm = RA.summary()
        by_scope = {}
        for e in RA.log().load():
            d = e["data"]
            if e["kind"] == "grant" and (d.get("scope") or {}).get("component"):
                by_scope[d["scope"]["component"]] = e["id"]
        return {**sm, "grants_by_scope": by_scope}
    except Exception as e:  # noqa: BLE001
        return {"error": f"{type(e).__name__}: {e}", "grants": 0, "pending": []}


def evidence_levels():
    """Evidence levels A-E per strategy from bot/reality/forward.py (claude-1); Titan does not re-grade them."""
    try:
        from bot.reality import forward as RF
        return {k: v.get("highest") for k, v in RF.evidence()["strategies"].items()}
    except Exception:  # noqa: BLE001
        return {}


def strategies():
    """Strategy versions with their evidence: FB46 lab gates, the ledger, the bots' configuration, and the research rules of
    FB41 and FB45 (recorded, never traded)."""
    cfg = jread(ROOT / "state" / "strategy_config.json")
    led = {e["id"]: e for e in jread(ROOT / "state" / "hypotheses.json").get("entries", [])}
    out = []
    for g in _lab():
        gates = g["gates"]
        hv = gates.get("out-of-sample test", ("—",))[0] == "PASS" and gates.get("overfitting assessment", ("—",))[0] == "PASS"
        out.append({"id": g["version"], "bot": g["bot"], "role": g["role"], "lab_verdict": g["verdict"], "historically_validated": hv,
                    "paper": "shadow trial (decisions journaled, no orders)" if "shadow" in g["role"] else g["role"],
                    "gates_passed": g["passed"], "independent_risk_review": gates.get("independent risk review", ("—",))[0]})
    for hid, name in (("H-043", "trend_pullback@1 (FB41)"), ("H-044", "compression_breakout@1 (FB41)"), ("H-045", "oversold_uptrend@1 (FB41)"),
                      ("H-046", "ta-signal@1 (FB45)")):
        e = led.get(hid, {})
        out.append({"id": name, "bot": "none (research rule)", "role": f"ledger {hid}: {e.get('status', 'missing')}", "lab_verdict":
                    "pre-registered replay: " + ("NOT supported" if e.get("status") == "dead" else "see ledger"), "historically_validated": False,
                    "paper": "not traded", "gates_passed": None, "independent_risk_review": "—"})
    active = {s for v in cfg.get("bots", {}).values() for s in v.get("active", [])}
    lv = evidence_levels()
    for s in out:
        s["active_on_paper"] = s["id"] in active
        s["evidence_level"] = lv.get(s["id"], "A" if "replay" in s.get("lab_verdict", "") else "-")
    return out


# ------------------------------------------------------------------------------------------------------------ status
def requirements(c, ev):
    """The ten release requirements (54.0) for this component's authorized scope, each PASS / FAIL / N/A with evidence."""
    req = []

    def add(n, name, ok, detail):
        req.append({"n": n, "requirement": name, "result": "PASS" if ok is True else ("N/A" if ok is None else "FAIL"), "detail": detail})
    t = ev["tests"]
    if c["kind"] == "dataset":
        hs = (ev.get("health") or {}).get("status")
        add(1, "code quality checks pass", ev["code_present"], "ingestion code present" if ev["code_present"] else "missing")
        add(2, "independent tests pass (data-quality checks)", hs == "HEALTHY" if hs else False, f"FB46 data check: {hs or 'none'}: {(ev.get('health') or {}).get('detail', '')[:120]}")
        for n, name in ((3, "required data sources available"),):
            add(n, name, hs in ("HEALTHY", "DEGRADED") if hs else None, f"FB46: {hs}")
        num = c["evidence"].get("numerical")
        add(4, "numerical outputs verified", bool(num and (ROOT / num).exists()), f"evidence: {num}" if num else "none")
        sec = ev.get("security")
        add(5, "security permissions checked", None if sec is None else sec["ok"], sec["detail"] if sec else "run security")
        add(6, "relevant integrations tested", ev["integration"]["ok"], ev["integration"]["detail"])
        add(7, "performance measured", None, "a dataset: quality and freshness instead")
        fm = c["evidence"].get("failure_modes")
        add(8, "failure modes documented", bool(fm and (ROOT / fm).exists()), fm or "none declared")
        add(9, "rollback possible", True, "git history; price files are versioned in the repo")
        ap = APPROVALS.get(c["id"])
        add(10, "required approval recorded", None if not ap else True, ap or "no separate approval needed for a research dataset")
        return req
    add(1, "code quality checks pass", ev["code_present"] and ev.get("compiles", True), "code present and compiles" if ev["code_present"] else "code missing")
    add(2, "independent tests pass", bool(t) and all(x.get("ok") for x in t.values()) if c["tests"] else False,
        "; ".join(f"{k}: {v.get('ran', 0)} ran, {v.get('failures', 0)} failed, {v.get('errors', 0)} errors" for k, v in t.items()) or "no tests declared")
    hs = ev["health"]["status"] if ev.get("health") else None
    add(3, "required data sources available", None if hs is None else hs in ("HEALTHY",), f"FB46 functional check: {hs}" if hs else "no functional check declared")
    num = c["evidence"].get("numerical")
    add(4, "numerical outputs verified", bool(num and (ROOT / num).exists()) if num else False, f"evidence: {num}" if num else "no independent numerical check declared")
    sec = ev.get("security")
    add(5, "security permissions checked", None if sec is None else sec["ok"], sec["detail"] if sec else "run python -m tools.titan security")
    add(6, "relevant integrations tested", ev["integration"]["ok"], ev["integration"]["detail"])
    perf = c["evidence"].get("performance")
    needs_perf = c["kind"] in ("bot", "strategy") or "signal" in c["scope"] or "setups" in c["scope"]
    add(7, "performance measured", (bool(perf and (ROOT / perf).exists()) or bool(ev.get("perf_status"))) if needs_perf else None,
        (f"{perf}" if perf else "") + (f"; Titan audit: {ev['perf_status']}" if ev.get("perf_status") else "") if needs_perf else "not a forecasting or trading component")
    fm = c["evidence"].get("failure_modes")
    add(8, "failure modes documented", bool(fm and ((ROOT / fm).exists() or not fm.endswith((".md", ".json")))), fm or "none declared")
    add(9, "rollback possible", True, "git history on main (every change is a commit); append-only journals are never rewritten")
    ap = APPROVALS.get(c["id"]) or c["evidence"].get("approval")
    ap_ok = bool(ap) and (not ap.split(" ")[0].endswith((".json", ".md")) or (ROOT / ap.split(" (")[0]).exists())
    reg = reality_approvals()
    grant = reg.get("grants_by_scope", {}).get(c["id"])
    add(10, "required approval recorded", True if grant else ap_ok,
        (f"REALITY grant {grant}" if grant else (f"{ap} (recorded before the REALITY registry existed)" if ap else "no approval record found"))
        + f"; REALITY registry: {reg.get('grants', 0)} grants, {len(reg.get('pending', []))} pending")
    if c["kind"] in ("bot", "strategy"):
        rr = ev.get("risk_review")
        add(11, "independent risk review (trading)", rr == "PASS", f"FB46 lab gate: {rr or 'none'}")
    return req


def on_main(c) -> bool:
    """Released = the component's code is on origin/main (unknown -> treated as released, e.g. without a remote)."""
    ref = git("rev-parse", "--verify", "--quiet", "origin/main")
    if not ref:
        return True
    return all(subprocess.run(["git", "cat-file", "-e", f"origin/main:{p}"], cwd=ROOT, capture_output=True).returncode == 0 for p in c["code"])


def shallow() -> bool:
    """A shallow clone (CI default) hides history: git-based freshness and authorship evidence would be wrong."""
    return git("rev-parse", "--is-shallow-repository") == "true"


def evidence(c, jobs, health, security=None, perf=None, run=True):
    code_present = all((ROOT / p).exists() for p in c["code"])
    tests = run_tests(c["tests"]) if (run and c["tests"] and code_present) else {}
    job = next((j for j in jobs.get("jobs", []) if j.get("file") == c.get("workflow")), None)
    h = health.get(c.get("health")) if c.get("health") else None
    outs = {o: last_commit_time(o) for o in c["outputs"]} if not shallow() else {}
    ages = [age_days(t) for t in outs.values() if t]
    fresh = None if not c.get("cadence_days") or not ages else min(ages) <= c["cadence_days"]
    by_workflow = [o for o in c["outputs"] if git("log", "-1", "--format=%an", "--", o) == "trading-bot"]
    wf_fresh = bool(by_workflow) and bool(ages) and (c.get("cadence_days") is None or min(ages) <= c["cadence_days"])
    integ_ok = bool(job and job.get("status") == "HEALTHY" and (fresh is not False)) or bool(h and h["status"] == "HEALTHY") or wf_fresh
    integ = {"ok": integ_ok, "detail": "; ".join(x for x in (
        f"job {c['workflow']}: {job.get('status')} ({job.get('last_run')})" if job else (f"workflow {c['workflow']} not in the job registry" if c.get("workflow") else ""),
        f"FB46 check {h['status']}" if h else "", f"outputs newest {min(ages)} days old" if ages else "",
        f"written by a workflow run ({', '.join(by_workflow)})" if by_workflow else "") if x) or "no integration evidence"}
    ev = {"code_present": code_present, "tests": tests, "job": job, "health": h, "outputs": outs, "fresh": fresh, "integration": integ,
          "security": (security or {}).get(c["id"]), "perf_status": (perf or {}).get(c["id"])}
    return ev


def status(c, ev, strategies_=None):
    if c.get("retired"):
        return "RETIRED", "retired"
    if not ev["code_present"]:
        return "PROPOSED", "declared, code not on main"
    t = ev["tests"]
    if c["kind"] == "dataset":
        hs = (ev.get("health") or {}).get("status")
        if hs in ("FAILED", "DEGRADED"):
            return "DEGRADED", (ev.get("health") or {}).get("detail", "")[:160]
        base = "INTEGRATION TESTED" if hs == "HEALTHY" and ev["integration"]["ok"] else "IMPLEMENTED BUT UNTESTED"
    elif not c["tests"] or not t:
        base = "IMPLEMENTED BUT UNTESTED"
    elif not all(x.get("ok") for x in t.values()):
        return "DEGRADED", "tests failing: " + "; ".join(f"{k} {v.get('detail')}" for k, v in t.items() if not v.get("ok"))
    else:
        base = "UNIT TESTED"
    if ev["integration"]["ok"]:
        base = "INTEGRATION TESTED" if base == "UNIT TESTED" else base
    job, h = ev.get("job"), ev.get("health")
    if h and h["status"] in ("FAILED",) or (job and job.get("status") == "FAILED"):
        return "DEGRADED", f"failing: {(h or {}).get('detail', '')} {(job or {}).get('last_run', '')}".strip()
    if h and h["status"] == "BLOCKED":
        return "BLOCKED", h["detail"]
    if ev["fresh"] is False:
        return "DEGRADED", f"outputs stale (cadence {c['cadence_days']} days)"
    req = ev["requirements"]
    hard = [x for x in req if x["result"] == "FAIL"]
    if base == "INTEGRATION TESTED" and not hard and not on_main(c):
        return "INTEGRATION TESTED", "all ten requirements met, but the code is not on main yet: release (merge) pending"
    if base == "INTEGRATION TESTED" and not hard:
        sched = bool(job and job.get("crons"))
        return ("ACTIVE" if sched else "PRODUCTION READY FOR AUTHORIZED SCOPE"), f"all release requirements met for scope: {c['scope']}"
    if base == "INTEGRATION TESTED" and c["kind"] == "bot":
        # a bot whose strategies are not validated runs a no-trade / cash policy: say so
        return base, "unmet: " + "; ".join(f"{x['requirement']} ({x['detail'][:60]})" for x in hard)
    return base, ("unmet: " + "; ".join(f"{x['requirement']}" for x in hard)) if hard else "integration evidence missing"


def security_by_component(sec_result):
    """Map the security run (tools/titan/security.run) onto components for release requirement 5."""
    if not sec_result:
        return {}
    from . import security as SE
    per = SE.component_status(sec_result)
    out = {}
    for c in C + titan_components():
        pkg = next((p for p in SE.PACKAGE_ROLE if any(x == p or x.startswith(p + "/") for x in c["code"])), None)
        if pkg:
            out[c["id"]] = per[pkg]
        else:
            ok = sec_result["workflow_audit"]["ok"] and sec_result["secret_scan"]["ok"]
            out[c["id"]] = {"ok": ok, "detail": f"workflows {'clean' if sec_result['workflow_audit']['ok'] else 'issues'}, secrets "
                                                f"{'clean' if sec_result['secret_scan']['ok'] else 'FOUND'} (package not write-scanned)"}
    return out


def registry(run=True, security=None, perf=None):
    """The full registry: components (with Titan's own) and strategies, each with evidence and status.
    security: the result of security.run(); perf: {component id: verification status} from perf.py."""
    jobs, health = _jobs(), _health()
    security = security_by_component(security) if security and "write_scan" in security else security
    strats = strategies()
    risk_review = {s["bot"]: s["independent_risk_review"] for s in strats if s.get("active_on_paper")}
    rows = []
    for c in C + titan_components():
        ev = evidence(c, jobs, health, security, perf, run=run)
        if c["kind"] == "bot":
            ev["risk_review"] = risk_review.get(c.get("bot"), "no active strategy (no-trade / cash policy)")
        ev["requirements"] = requirements(c, ev)
        st, why = status(c, ev, strats)
        rows.append({**{k: c[k] for k in ("id", "name", "kind", "owner", "scope")}, "status": st, "why": why,
                     "tests": {k: {kk: v.get(kk) for kk in ("ran", "failures", "errors", "skipped", "ok")} for k, v in ev["tests"].items()},
                     "job": {k: (ev["job"] or {}).get(k) for k in ("file", "status", "last_run", "next_run_utc")} if ev["job"] else None,
                     "health": ev["health"], "outputs": ev["outputs"], "requirements": ev["requirements"]})
    for s in strats:
        s["status"] = ("PAPER VALIDATED" if False else "HISTORICALLY VALIDATED" if s["historically_validated"] else
                       ("RETIRED" if "retired" in s["role"] or "dead" in s["role"] else "INTEGRATION TESTED" if "shadow" in s["paper"] else "UNIT TESTED"))
        s["why"] = s["lab_verdict"] + ("; active on paper" if s["active_on_paper"] else "; not active on paper") + f"; evidence level {s['evidence_level']} (REALITY)"
    counts = {}
    for x in rows:
        counts[x["status"]] = counts.get(x["status"], 0) + 1
    return {"generated": now(), "components": rows, "strategies": strats, "counts": counts,
            "jobs_checked": jobs.get("checked"), "actions_minutes_7d": jobs.get("actions_minutes_7d"),
            "health_error": health.get("_error"), "ladder": LADDER + OTHER}


def match(path, patterns):
    return any(fnmatch.fnmatch(path, p) or path.startswith(p.rstrip("*").rstrip("/") + "/") or path == p for p in patterns)
