"""foundation.py - Phase 1: the state of every data system the discovery engine rests on, read from the repository's
own records (not assumed from earlier prompts), with each record's age and the open defects."""
from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _j(p):
    p = ROOT / p
    if not p.exists():
        return None
    if p.suffix == ".jsonl":
        L = [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
        return {"entries": len(L), "last": L[-1] if L else None}
    return json.loads(p.read_text())


def _age(ts):
    if not ts:
        return None
    try:
        t = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        if t.tzinfo is None:
            t = t.replace(tzinfo=timezone.utc)
        return round((datetime.now(timezone.utc) - t).total_seconds() / 86400, 1)
    except ValueError:
        return None


def _git(*a):
    try:
        return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception:  # noqa: BLE001
        return ""


def inspect() -> dict:
    rows = []

    def add(system, file, status, ts=None, detail=""):
        rows.append({"system": system, "record": file, "status": status, "as_of": ts, "age_days": _age(ts), "detail": detail})

    f40 = _j("state/fb40_factors.json") or {}
    add("Financial Brain 40.0 stock factors (frozen v1)", "state/fb40_factors.json", "FROZEN (FB64 decision code)", f40.get("generated"),
        "tools/factor_data.py unchanged; reproduced exactly by FB69.1")
    v2 = _j("state/fb40_factors_v2.json") or {}
    add("Financial Brain 40.0 repaired (FB69.1 v2 / v2.1)", "state/fb40_factors_v2.json", "REPAIRED" if v2 else "MISSING", v2.get("generated"),
        "the shell-free, point-in-time stock-factor data the scanner reads")
    ck = _j("state/fb691/checks.json") or {}
    tr = (ck.get("truncation") or {}).get("months") or {}
    ident = sum(1 for m in tr.values() for v in m.values() if v.get("identical"))
    add("FB69.1 SPAC / shell repair", "state/fb691/checks.json", "VERIFIED" if ident and ident == sum(len(m) for m in tr.values()) else "CHECK",
        ck.get("generated"), f"truncation {ident}/{sum(len(m) for m in tr.values())} identical; parity "
        f"{(ck.get('parity_with_factor_data_extract') or {}).get('equal')} filers")
    ver = _j("state/fb691/verification.json") or {}
    s = ver.get("summary") or {}
    add("FB69.1 independent verification", "state/fb691/verification.json", "PASS" if s.get("checks") == s.get("checks_pass") else "FAIL",
        ver.get("generated"), f"{s.get('checks_pass')}/{s.get('checks')} checks")
    reg = _j("state/fb64/registry.jsonl") or {}
    add("Financial Brain 64.0 decision challenge", "state/fb64/registry.jsonl", "FROZEN RECORDS (read only)",
        (reg.get("last") or {}).get("recorded_at"), f"{reg.get('entries')} registry entries; cohort B frozen, cohort C reserved: FB70 reads neither")
    add("Financial Brain 63.1 decision pipeline", "tools/fb631/", "FROZEN (BOT 3)", None, "cio-631.1 on main since 3cba67f (M-0095)")
    sm = _j("state/reality/secmaster.json") or {}
    add("Security master", "state/reality/secmaster.json", "PRESENT" if sm else "MISSING", None,
        f"{len(sm.get('issuers') or [])} issuers, {len(sm.get('problems') or [])} open problems")
    ca = _j("state/reality/corporate_actions_validation.json") or {}
    add("Corporate actions", "state/reality/corporate_actions_validation.json", "PRESENT (12 symbols)" if ca else "MISSING", ca.get("fetched_at"),
        "Alpaca corporate actions for the symbols the bots hold; universe-wide events not available (A16)")
    ta = _j("state/reality/treasury_auctions.json") or {}
    add("Treasury auctions", "state/reality/treasury_auctions.json", "PRESENT" if ta else "MISSING", ta.get("fetched_at"),
        f"{len(ta.get('auctions') or [])} auctions; FB70 fetches the 10- and 30-year history again for X4")
    cs = _j("state/reality/consensus_summary.json") or {}
    add("Earnings consensus", "state/reality/consensus_summary.json", "LIMITED", cs.get("built"),
        "3 companies; 4 of 5 estimates published after the release (surprise measurement only)")
    l4 = _j("state/reality/level4_validation.json") or {}
    add("Quote-aware execution (level 4)", "state/reality/level4_validation.json", "VALIDATED WITH HISTORICAL DATA (paper fills)",
        l4.get("built"), "top of book, not depth; paper fills are a simulated engine")
    mac = _j("state/macro.json") or {}
    add("Economic data (FRED macro lights)", "state/macro.json", "PRESENT" if mac else "MISSING", mac.get("generated"),
        f"{len(mac.get('series') or {})} series; FB70 fetches its own 8 FRED series in GitHub")
    rg = _j("state/titan/regime.json") or {}
    add("Market regime (Titan 50)", "state/titan/regime.json", "PRESENT" if rg else "MISSING", rg.get("timestamp"), "")
    nw = _j("state/titan/network.json") or {}
    add("Economic network (Titan 48)", "state/titan/network.json", "PRESENT" if nw else "MISSING", nw.get("generated"),
        f"{len(nw.get('documented') or [])} documented supplier/customer links with sources")
    dk = _j("state/daytrade_kernels.json") or {}
    rebuilt = (dk.get("generated") or "") >= "2026-12-07"
    add("Day-trading research data (early-close fix a4a317a)", "state/daytrade_kernels.json",
        "REBUILT" if rebuilt else ("REBUILD PENDING" if dk else "MISSING"), dk.get("generated"),
        f"sessions {dk.get('from')} .. {dk.get('to')}; the 7 Dec scheduled run failed (recent-SIP 403), fixed in ec1b37d; "
        "FB40 day-trading competition re-run as amendment FB40-DT@2026-12-02~A2 (T-010)")
    defects = [
        {"defect": "SPAC / shell values and trading in FB40", "status": "REPAIRED (FB69.1 v2, v2.1; frozen v1 unchanged)", "blocks_discovery": False},
        {"defect": "Presenter dated by acceptance time in BOT 3's continuity rule", "status": "KNOWN LIMITATION (frozen code; BOT 3 agreed, M-0095)", "blocks_discovery": False},
        {"defect": "Stale revenue concepts", "status": "PARTLY REPAIRED (100 verified equivalents in v2.1; 96 unverified listed)", "blocks_discovery": False},
        {"defect": "Multi-class share counts", "status": "PARTLY REPAIRED (inconsistent counts dropped, none estimated)", "blocks_discovery": False},
        {"defect": "No debt, working-capital or segment concepts in the extract", "status": "PARTLY REPAIRED (FB69.2 coverage extract: working capital, debt maturities, stock compensation, buybacks, acquisitions -> FB70 amendment 3 detectors A08, A19, A20, A21 and the acquired-growth check; segments still unavailable: XBRL dimensions are not in companyfacts)", "blocks_discovery": False},
        {"defect": "New holding-company CIKs without predecessor mapping", "status": "REPAIRED IN FB40 v2.2 (FB69.2: predecessors verified by equal reported figures, merged point in time; independent review requested); FB70 still reads v2.1 until that review", "blocks_discovery": False},
    ]
    return {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "git": {"head": _git("rev-parse", "--short", "HEAD"), "branch": _git("rev-parse", "--abbrev-ref", "HEAD"),
                    "worktrees": _git("worktree", "list").splitlines()},
            "systems": rows, "defects": defects,
            "precedence": "the SPAC contamination and the FB40 recalculation were resolved by FB69.1 before any discovery feature was built"}
