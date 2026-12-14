"""One cycle of the research loop, and its report. Scheduled in GitHub Actions (workflow research_loop.yml).

  0. the locked risk limits are checked first (bot.risk_lock.verify); any drift stops the cycle (fail closed)
  1. the experiment memory is rebuilt from every registry
  2. the next untested ideas (library by priority, then the owner's confirmed rules) go through the pipeline,
     MAX_NEW per cycle; each loser gets the critic's post-mortem and at most MAX_VERSION - 1 patches
  3. survivors are combined into a portfolio (portfolio.py) if there are enough of them
  4. the memory is rebuilt again; the cycle note, the loop's home note and the dashboard file are written

The loop PROPOSES only: a survivor is a candidate for Claude 3's and the Auditor's review and the owner's grant
(PLAYBOOK sections 13 and 17). It never changes a bot, a limit, a switch or a ledger status to alive.
"""
from __future__ import annotations

import json
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from bot import risk_lock as RL
from tools import evidence as EV

from . import critic, data as D, library, memory as M, pipeline as P, portfolio as PF
from .strategies import all_ids

ROOT = Path(__file__).resolve().parents[2]
NOTES = ROOT / "Research Loop"
STATUS = ROOT / "state" / "loop" / "status.json"
MAX_NEW = 2
AGENTS = ("library", "coder", "backtester", "critic", "memory", "risk")


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def queue(con) -> List[str]:
    tested = {r[0] for r in con.execute("SELECT DISTINCT family FROM experiments WHERE source='loop'")}
    from . import hunt
    fz = hunt.frozen() or {}
    first = [r["module"] for r in fz.get("shortlist", []) if r.get("module")]     # the hunt's frozen shortlist first
    impl = [e["module"] for e in library.implemented()]
    lib = [m for m in first if m in impl] + [m for m in impl if m not in first]
    lib = [m for m in lib if f"loop:{m}" not in tested]
    own = [s for s in all_ids() if s.startswith("user_") and f"loop:{s}" not in tested]
    return lib + own


def latest_versions(log: Path = M.LOG) -> Dict[str, dict]:
    out: Dict[str, dict] = {}
    for r in M.records(log, "experiment"):
        f = r["family"]
        if f not in out or r["version"] >= out[f]["version"]:
            out[f] = r
    return out


def run(max_new: int = MAX_NEW, log: Path = M.LOG, write: bool = True, overrides: Optional[Dict[str, str]] = None,
        only: Optional[List[str]] = None, **kw) -> dict:
    """`overrides`: {strategy id: why it is genuinely different from the dead idea the memory matched}. Those ideas
    run first, past the memory's word-overlap check; the reason is written to the experiment log before the test,
    so the override is on the record whatever the result (the owner's rule: say what the new source adds)."""
    started = _now()
    rep = {"started": started, "tested": [], "killed": [], "patched": [], "survivors": [], "skipped": [], "errors": [],
           "postmortems": [], "risk_problems": RL.verify()}
    if rep["risk_problems"]:
        rep["stopped"] = "the locked risk limits drifted: the cycle stops (fail closed) and tests nothing"
        _finish(rep, log, write)
        return rep
    M.build()
    con = M.connect()
    overrides = overrides or {}
    for sid, why in overrides.items():
        M.append("memory_override", {"strategy": sid, "why": why}, path=log)
    q = [x for x in queue(con) if x not in overrides and (only is None or x in only)]   # `only`: the queue's own
    todo = list(overrides) + q[:max(0, max_new - len(overrides))]                     # checks still apply
    for sid in todo:
        try:
            rec = P.run_idea(sid, memory_con=con, log_path=log, skip_check=sid in overrides, **kw)
            if rec["status"] == "skipped":
                rep["skipped"].append({"idea": rec["idea"], "why": rec["reason"]})
                continue
            rep["tested"].append(_brief(rec))
            pms = P.critique(rec, log_path=log, **kw)
            for pm in pms:
                rep["postmortems"].append({k: pm[k] for k in ("postmortem_id", "family", "version", "text", "patch", "patched")})
                if pm.get("patched"):
                    rep["patched"].append({"family": pm["family"], "patch": pm["patch"]["name"], **pm["patched"]})
        except Exception as e:  # noqa: BLE001 - a failed idea is reported loudly, the cycle goes on with the next
            rep["errors"].append({"idea": sid, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1500:]})
    con.close()
    c2 = M.connect()
    rep["queue_after"] = queue(c2)
    c2.close()
    _finish(rep, log, write)
    return rep


def _brief(rec: dict) -> dict:
    s = rec["results"]
    return {"idea": rec["idea"], "family": rec["family"], "version": rec["version"], "verdict": rec["verdict"],
            "protocol_id": rec["protocol_id"], "params": rec["params"], "cagr": s["strategy"]["cagr"],
            "sharpe": s["strategy"]["sharpe"], "worst_fall": s["strategy"]["worst_fall"],
            "bench_sharpe": s["benchmark"]["sharpe"], "dsr_family": s["deflated_sharpe"]["family"],
            "dsr_global": s["deflated_sharpe"]["global"], "surface": s["surface"]["shape"], "reason": rec["reason"]}


def _finish(rep: dict, log: Path, write: bool):
    mem = M.build()
    lat = latest_versions(log)
    this_cycle = {t["family"] for t in rep["tested"]}
    for f, r in lat.items():
        if r.get("status") == "dead" and f in this_cycle:
            rep["killed"].append(f)
        if r.get("status") == "survivor":
            rep["survivors"].append(f)
    tracks, weights, sharpe = {}, {}, {}
    mods = set(all_ids())
    for f, r in lat.items():
        sid = f.split(":", 1)[1] if ":" in f else f
        if not f.startswith("loop:") or sid not in mods:
            rep.setdefault("not_tracked", []).append(f)   # written to the log by another tool (pairs, stat arb,
            continue                                       # merger arb...): no loop module to replay, not an error
        try:
            t = P.track_for(f.split(":", 1)[1], r.get("patches", []), r["params"])
        except Exception as e:  # noqa: BLE001
            rep["errors"].append({"idea": f, "error": f"track: {e}"})
            continue
        tracks[f], weights[f], sharpe[f] = t["returns"], t["weights"], t["stats"]["sharpe"]
    surv = {f: tracks[f] for f in rep["survivors"] if f in tracks}
    rep["portfolio"] = {k: v for k, v in PF.build(surv, weights, sharpe).items() if k != "returns"}
    rep["correlations_all_tested"] = PF.matrix(tracks) if len(tracks) >= 2 else None
    rep["benchmarks"] = PF.benchmarks(D.START, D.LAST_USABLE)
    rep["memory"] = {k: v for k, v in mem.items() if k != "sources"}
    rep["memory_sources"] = mem.get("sources")
    rep["patterns"] = M.patterns()
    rep["trials"] = EV.global_trial_count()
    rep["finished"] = _now()
    if write:
        from . import report
        report.write(rep, lat, tracks)
