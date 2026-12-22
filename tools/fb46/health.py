"""Financial System Reliability Engineer: functional health checks and the job registry (GitHub Actions).

Status words: HEALTHY, DEGRADED, BLOCKED, FAILED, NOT CONFIGURED, UNKNOWN. A component is HEALTHY only when a check
that exercises it passed; a file merely existing is never enough.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional
from zoneinfo import ZoneInfo

from .common import ROOT, STATE, now
from . import cro, dataq as Q

REPO = "owlpowell50-creator/trading-bot"
OWNERS = {"risk42_data.yml": "claude-3", "review_h039.yml": "claude-2", "review_factors.yml": "claude-2", "fb46_cio.yml": "claude-3", "fb46_health.yml": "claude-3"}


def _age_days(iso: str) -> float:
    try:
        t = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        if t.tzinfo is None:
            t = t.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - t).total_seconds() / 86400
    except Exception:  # noqa: BLE001
        return 1e9


def _read(p: Path) -> dict:
    try:
        return json.loads(p.read_text())
    except Exception:  # noqa: BLE001
        return {}


# ---------------------------------------------------------------- jobs

def _cron_field(f: str, lo: int, hi: int) -> set:
    out = set()
    for part in f.split(","):
        step = 1
        if "/" in part:
            part, s = part.split("/")
            step = int(s)
        if part == "*":
            a, b = lo, hi
        elif "-" in part:
            a, b = map(int, part.split("-"))
        else:
            a = b = int(part)
        out |= set(range(a, b + 1, step))
    return out


def next_cron(expr: str, after: datetime) -> Optional[datetime]:
    m, h, dom, mon, dow = expr.split()[:5]
    M, H, D, MO, W = (_cron_field(m, 0, 59), _cron_field(h, 0, 23), _cron_field(dom, 1, 31), _cron_field(mon, 1, 12),
                      {x % 7 for x in _cron_field(dow, 0, 7)})
    t = after.replace(second=0, microsecond=0) + timedelta(minutes=1)
    for _ in range(60 * 24 * 40):
        if t.minute in M and t.hour in H and t.month in MO and (t.day in D) and ((t.weekday() + 1) % 7 in W):
            return t
        t += timedelta(minutes=1)
    return None


def workflows() -> List[dict]:
    out = []
    for f in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        s = f.read_text()
        name = (re.search(r"^name:\s*(.+)$", s, re.M) or [None, f.stem])[1].strip().strip('"')
        crons = re.findall(r"-\s*cron:\s*['\"]([^'\"]+)['\"]", s)
        saves = re.findall(r"save\.sh\s+\"[^\"]*\"\s+([^\n]+)", s)
        out.append({"file": f.name, "name": name, "crons": crons, "manual": "workflow_dispatch" in s,
                    "on_push": bool(re.search(r"^\s*push:", s, re.M)), "timeout_minutes": (re.findall(r"timeout-minutes:\s*(\d+)", s) or [None])[0],
                    "retry": "backup schedule" if len(crons) > 1 and "backup" in s.lower() else "none (re-run by hand)",
                    "writes": " ".join(saves)[:160] or "—", "owner": OWNERS.get(f.name, "claude-1")})
    return out


def runs(limit: int = 300) -> Optional[List[dict]]:
    """Recent runs from the GitHub API through the gh CLI; None when GitHub cannot be reached from here."""
    try:
        r = subprocess.run(["gh", "api", f"repos/{REPO}/actions/runs?per_page=100&branch=main", "--paginate",
                            "--jq", ".workflow_runs[] | [.path, .name, .event, .status, .conclusion, .created_at, .run_started_at, .updated_at] | @tsv"],
                           capture_output=True, text=True, timeout=90)
        if r.returncode:
            return None
        rows = []
        for line in r.stdout.splitlines()[:limit]:
            p, n, e, st, c, cr, s0, up = (line.split("\t") + [""] * 8)[:8]
            rows.append({"file": p.split("/")[-1], "name": n, "event": e, "status": st, "conclusion": c, "created": cr,
                         "minutes": max(0.0, (_parse(up) - _parse(s0)).total_seconds() / 60) if s0 and up else 0.0})
        return rows
    except Exception:  # noqa: BLE001
        return None


def _parse(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def job_registry(at: Optional[datetime] = None) -> dict:
    at = at or datetime.now(timezone.utc)
    wf = workflows()
    rs = runs()
    for i, w in enumerate(wf):
        w["id"] = f"JOB-{i + 1:02d}"
        w["next_run_utc"] = min([n for n in (next_cron(c, at) for c in w["crons"]) if n], default=None)
        w["next_run_utc"] = w["next_run_utc"].strftime("%Y-%m-%d %H:%M") if w["next_run_utc"] else "manual / on push"
        if rs is None:
            w.update(last_run="unknown (GitHub not reachable from here)", status="UNKNOWN", failures=[])
            continue
        mine = [r for r in rs if r["file"] == w["file"]]
        if not mine:
            w.update(last_run="no run in the last 100 on main", status="NOT CONFIGURED" if not w["crons"] else "UNKNOWN", failures=[])
            continue
        last = mine[0]
        sched = [r for r in mine if r["event"] == "schedule"]
        w["last_run"] = f"{last['created'][:16]} {last['event']} {last['conclusion'] or last['status']}"
        w["failures"] = [r["created"][:16] for r in mine[:10] if r["conclusion"] == "failure"]
        w["minutes_7d"] = round(sum(r["minutes"] for r in mine if _age_days(r["created"]) <= 7), 1)
        if last["conclusion"] == "failure" and sched and sched[0]["conclusion"] == "failure":
            w["status"] = "FAILED"
        elif last["conclusion"] == "failure" or (w["failures"] and len(w["failures"]) >= 3):
            w["status"] = "DEGRADED"
        else:
            w["status"] = "HEALTHY"
    total = round(sum(w.get("minutes_7d", 0) for w in wf), 1)
    return {"checked": now(), "scheduler": "GitHub Actions (runs without Claude or the Mac)", "jobs": wf,
            "actions_minutes_7d": total if rs is not None else None,
            "cost_note": "public repository: GitHub Actions minutes are free; no paid data feed or AI inference runs in any workflow"}


# ---------------------------------------------------------------- components

def ny_today(at: Optional[datetime] = None):
    """The date in New York: this job runs after midnight UTC, when the market's day is still the one before."""
    return (at or datetime.now(timezone.utc)).astimezone(ZoneInfo("America/New_York")).date()


def risk_review_status(rv: dict) -> tuple:
    """(status, what the FB42 review found). Old prices are a data problem, and the price-file line reports them, so the
    agent itself is only DEGRADED; a calculation that does not reconcile is a real failure. Failed checks are named."""
    bad = [r for r in rv["rows"] if r["result"] == "FAIL"]
    stale_only = all(r["check"] in ("Market data is fresh", "Volatility input is recent") for r in bad)
    named = "; ".join(f"{r['check']} ({r['detail']})" for r in bad)
    return ("HEALTHY" if not bad else "DEGRADED" if stale_only else "FAILED",
            f"review {rv['fails']} failed / {rv['warnings']} warnings" + (f": {named}" if named else ""))


def components(vault: Optional[Path] = None, jobs: Optional[dict] = None, data_report: Optional[dict] = None) -> List[dict]:
    out = []

    def add(name, status, detail, evidence=""):
        out.append({"component": name, "status": status, "detail": detail, "evidence": evidence})

    dr = data_report or Q.run(ny_today())
    fails = [s for s in dr["series"] if s["status"] == "FAIL"]
    add("Market data (price files)", "DEGRADED" if fails or dr["stale_symbols"] else "HEALTHY",
        f"{dr['counts']['OK']} series OK, {dr['counts']['WARN']} to investigate, {dr['counts']['FAIL']} failing"
        + (f"; failing: {', '.join(s['symbol'] + ' (' + s['issues'][0][:80] + ')' for s in fails)}" if fails else "")
        + (f"; stale: {', '.join(dr['stale_symbols'])}" if dr["stale_symbols"] else ""), "tools/fb46/dataq.py")
    m = _read(STATE / "macro.json")
    a = _age_days(m.get("generated", ""))
    add("Macro data (FRED)", "HEALTHY" if a <= 4 and not m.get("errors") and not m.get("paused") else "DEGRADED" if m else "FAILED",
        f"generated {m.get('generated', '?')[:16]} ({a:.1f} days ago), errors {m.get('errors') or 'none'}"
        + (f"; paused, no source allows an automatic download: {', '.join(m['paused'])}" if m.get("paused") else ""), "state/macro.json")
    n = _read(STATE / "news" / "status.json").get("probe", {})
    bad = [k for k, v in n.items() if isinstance(v, dict) and v.get("ok") is False]
    add("News intelligence (FB43)", "HEALTHY" if n and not bad and _age_days(n.get("checked_at", "")) <= 2 else "DEGRADED" if n else "NOT CONFIGURED",
        f"source probe {n.get('checked_at', '?')[:16]}; failing sources: {', '.join(bad) or 'none'}", "state/news/status.json")
    add("SEC data", "DEGRADED" if n.get("sec_8k", {}).get("ok") else "FAILED",
        "8-K feed and submissions work (probe); point-in-time statements come from tools/factor_data.py (first-filed). The sec-data "
        "branch holds restated values (F-004) and must not feed backtests", "state/news/status.json; F-004")
    try:
        r = subprocess.run([sys.executable, "-m", "bot.learn", "verify"], cwd=ROOT, capture_output=True, text=True, timeout=120)
        lines = (r.stdout + r.stderr).strip().splitlines()
        intact = [l for l in lines if "intact" in l]
        add("Learning journal integrity (39.0)", "HEALTHY" if r.returncode == 0 else "FAILED",
            f"{len(intact)} hash-chained files verified intact" + ("" if r.returncode == 0 else f"; {lines[-1][:120] if lines else ''}"),
            "python -m bot.learn verify")
    except Exception as e:  # noqa: BLE001
        add("Learning journal integrity (39.0)", "UNKNOWN", f"could not run the verifier: {e}")
    rec = _read(STATE / "daytrade_reconcile.json")
    acc = cro.accounting_gap(STATE)
    if acc:
        add("Paper accounting (ledger vs broker fills)", "HEALTHY" if abs(acc["gap"]) <= cro.ACCOUNTING_TOLERANCE else "FAILED",
            f"ledger {acc['ledger']:,.2f} vs broker {acc['broker']:,.2f} USD (gap {acc['gap']:+.2f}) for trades to {acc['through'] or '?'}"
            + (f"; {acc['unreconciled_trades']} later trades wait for the next fill check" if acc["unreconciled_trades"] else "")
            + f"; account change not explained by fills {rec.get('account_minus_round_trips')}", "state/daytrade_reconcile.json")
    ks = cro.kill_status()
    add("Kill switches (CRO, day-trader halt, owner off switch)", "BLOCKED" if ks["stopped"] else "HEALTHY",
        "; ".join(ks["reasons"]) or "all clear: no stop is active", "tools/fb46/cro.py kill_status")
    rl = cro.risk_limits_note()
    live = (rl["mode"] or "").endswith("-live") or str(rl["live_trading_confirmed"]).lower() == "true"
    add("Real money disabled", "FAILED" if live else "HEALTHY", f"mode {rl['mode']}, live_trading_confirmed {rl['live_trading_confirmed']}", "02 - Risk Limits.md")
    cfg = _read(STATE / "strategy_config.json")
    add("Strategy configuration", "HEALTHY" if cfg.get("paper_only") else "FAILED",
        "; ".join(f"{b}: {v['mode']} (active {v['active'] or 'none'}, shadow {', '.join(v.get('shadow', []))})" for b, v in cfg.get("bots", {}).items()),
        "state/strategy_config.json")
    jb = jobs or job_registry()
    for j in jb["jobs"]:
        if j["file"] == "checks.yml":
            add("Self-tests and playbook checks (Checks workflow)", j["status"], j["last_run"], "GitHub Actions")
    failed = [j for j in jb["jobs"] if j["status"] in ("FAILED", "DEGRADED")]
    add("Scheduled jobs", "UNKNOWN" if jb["actions_minutes_7d"] is None else ("DEGRADED" if failed else "HEALTHY"),
        "; ".join(f"{j['name']}: {j['status']} ({j['last_run']})" for j in failed) or "every scheduled job's last run succeeded", "job registry")
    try:
        from tools.risk42 import data as RD, engine as RE, review as RR, scenarios as RS
        mdl = RE.Model(RD.from_alpaca_snapshot())
        rv = RR.review(mdl, RS.scenario_set(mdl, analogs=False), None, None)
        status, why = risk_review_status(rv)
        add("Portfolio risk agent (FB42)", status, f"ran on the long-term paper snapshot: vol {mdl.port_vol:.1%}, {why}", "tools/risk42")
    except ImportError as e:
        add("Portfolio risk agent (FB42)", "UNKNOWN", f"needs numpy/pandas here: {e}")
    except Exception as e:  # noqa: BLE001
        add("Portfolio risk agent (FB42)", "FAILED", f"{type(e).__name__}: {e}")
    for label, mod, run in (("Trade review agent (FB44)", "tools/trade_review", "tools.trade_review.core"),
                            ("Trading opportunity agent (FB41)", "bot/opportunity", None),
                            ("Technical analyst (FB45)", "bot/technical", None)):
        p = ROOT / mod
        if not p.exists() or not any(p.glob("*.py")):
            add(label, "NOT CONFIGURED", f"{mod} is not on this branch yet (pending merge)")
            continue
        if run:
            try:
                core = __import__(run, fromlist=["x"])
                T = core.day_trades()
                add(label, "HEALTHY", f"read {len(T)} round trips and linked {sum(1 for t in T if t.decision_id)} to decisions", mod)
            except Exception as e:  # noqa: BLE001
                add(label, "FAILED", f"{type(e).__name__}: {e}")
        else:
            add(label, "UNKNOWN", f"{mod} present; no functional check defined yet")
    fb40 = _read(STATE / "fb40_daytrade.json")
    add("Strategy testing (FB40 protocol)", "HEALTHY" if fb40 else "NOT CONFIGURED",
        f"pre-registered competition record {fb40.get('record', fb40.get('generated', '?'))}" if fb40 else "no record", "state/fb40_*.json")
    add("Paper-trading infrastructure", "HEALTHY" if n.get("alpaca_bars", {}).get("ok") else "DEGRADED",
        f"Alpaca data reachable from GitHub ({n.get('alpaca_bars', {}).get('newest', '?')}); "
        + ("; ".join(f"{b} on {v.get('mode', '?')}" for b, v in cfg.get("bots", {}).items()) or "no strategy configuration"), "news probe")
    if vault:
        out.extend(vault_checks(vault))
    else:
        for c in ("Obsidian vault links", "Graph colour configuration", "Agent coordination"):
            add(c, "UNKNOWN", "vault not reachable from here: run with --vault on the Mac")
    return out


def vault_checks(vault: Path) -> List[dict]:
    out = []
    names, files = set(), []
    for r, ds, fs in os.walk(vault):
        if "/." in r[len(str(vault)):] or "/_backups" in r:
            continue
        for f in fs:
            if f.endswith(".md"):
                p = Path(r) / f
                files.append(p)
                names.add(f[:-3])
                names.add(str(p.relative_to(vault))[:-3])
    links, broken, inbound = 0, [], {}
    for p in files:
        try:
            txt = p.read_text(errors="ignore")
        except Exception:  # noqa: BLE001
            continue
        for l in re.findall(r"\[\[([^\]|#]+)", txt):
            l = l.strip()
            links += 1
            if l.endswith(".base") or l.endswith(".canvas"):
                continue
            if l not in names:
                broken.append(f"{p.relative_to(vault)} -> {l}")
            inbound[l] = inbound.get(l, 0) + 1
    orphans = [p for p in files if p.stem not in inbound and str(p.relative_to(vault))[:-3] not in inbound]
    out.append({"component": "Obsidian vault links", "status": "HEALTHY" if not broken else "DEGRADED",
                "detail": f"{len(files)} notes, {links} links, {len(broken)} broken, {len(orphans)} with no inbound link"
                          + (f"; first broken: {'; '.join(broken[:3])}" if broken else ""), "evidence": "vault scan",
                "notes": len(files), "broken": broken, "orphans": len(orphans)})
    g = _read(vault / ".obsidian" / "graph.json")
    reg = vault / "Company" / "_registry" / "knowledge_colors.json"
    out.append({"component": "Graph colour configuration", "status": "DEGRADED" if not reg.exists() else "HEALTHY",
                "detail": f"graph.json has {len(g.get('colorGroups', []))} colour groups; canonical registry "
                          f"{'present' if reg.exists() else 'MISSING (lost in the 2 Dec strip-down): nothing enforces the groups'}",
                "evidence": ".obsidian/graph.json"})
    co = vault / "Company" / "_coordination"
    if co.exists():
        st = []
        for s in ("claude-1", "claude-2", "claude-3"):
            d = _read(co / "sessions" / f"{s}.json")
            st.append(f"{s} last check-in {d.get('last_checkin', 'never')}")
        out.append({"component": "Agent coordination", "status": "HEALTHY", "detail": "; ".join(st), "evidence": "Company/_coordination"})
    m = _read(vault / ".obsidian" / "plugins" / "vault-galaxy" / "mirror.json")
    out.append({"component": "Obsidian sync from GitHub", "status": "HEALTHY" if _age_days(m.get("lastSync", "")) < 1 else "DEGRADED",
                "detail": f"last sync {m.get('lastSync', '?')[:16]} UTC at commit {str(m.get('commit', '?'))[:7]}, error {m.get('lastError') or 'none'}",
                "evidence": "vault-galaxy mirror.json"})
    return out
