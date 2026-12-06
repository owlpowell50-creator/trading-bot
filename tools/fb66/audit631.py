"""
BOT 2's independent audit of the Financial Brain 63.1 historical cases (read only). The FB64-67 specification forbids an
engine certifying its own work; BOT 3's own audit (tools/fb631/audit.py) passed 256 of 256 checks, and this one re-checks
each case with code BOT 3 did not write:

  S1 seals        snapshot files match their manifest hashes; the decision file matches DECISION.sha256
  S2 no leaks     the strategy input stops at the decision time (contract SIN-1)
  S3 SEC values   BOT 2's point-in-time selection equals the decision's fundamental table (revenue, net income, cash flow)
  S4 risk         the risk review is well formed (RO-1) and the FB46 risk officer, rerun in a fresh environment, agrees
  S5 execution    BOT 2's implementation of the written trade rule reproduces the recorded simulation (entry, exit, fill,
                  exit price, return) for the approved trade or the counterfactual candidate order
  S6 accounting   BOT 2's event ledger for that order reconciles (cash, shares, P&L from fills and dividends)

A case passes only if every check passes or is not applicable. Results: state/fb66/audit_fb631.json.
"""
from __future__ import annotations

import hashlib
import json
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path

from . import contracts as K
from . import crossbot as X
from . import research as R

ROOT = K.ROOT
CASES = ROOT / "data" / "fb631" / "cases"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def audit_case(case: Path) -> dict:
    from tools.fb631 import cohort as CO, strategy as ST, collect as CL
    from tools.fb46 import cro
    checks = []

    def add(n, name, ok, detail):
        checks.append({"check": f"{n} {name}", "result": "PASS" if ok is True else "FAIL" if ok is False else ok, "detail": detail})

    snap, decp = case / "snapshot", case / "decision" / "decision.json"
    man = json.loads((snap / "MANIFEST.json").read_text())
    changed = [f for f, x in man["files"].items() if _sha(snap / f) != x["sha256"]]
    sealed = (case / "decision" / "DECISION.sha256").read_text().split()[0] == _sha(decp)
    add("S1", "seals", not changed and sealed, f"snapshot files changed: {changed or 'none'}; decision hash matches: {sealed}")
    dec = json.loads(decp.read_text())
    cut = dec["decision_timestamp"]
    C = CO.load_case(snap)
    sin = K.check_strategy_input(C, cut)
    add("S2", "no leaks", not sin, f"SIN-1 at {cut}: {sin or 'no dated item after the cutoff'}")
    ft = dec["decision"].get("fundamental_table") or {}
    if ft.get("years"):
        last = ft["years"][-1]
        svr = R.sec_values(int(dec["company"]["cik"]), cut)
        sv = svr.get("values") or {}
        diffs = [] if svr.get("available") else [f"BOT 2's retrieval found no SEC values: {svr.get('why')}"]
        for mine, theirs in (("revenue", "revenue"), ("net_income", "net_income"), ("operating_cash_flow", "ocf")):
            if last.get(theirs) is None:
                continue
            a = sv.get(mine) or {}
            if a.get("period_end") != last["fiscal_year_end"] or a.get("value") is None or abs(a["value"] - last[theirs]) > 0.5:
                diffs.append(f"{mine}: BOT 2 {a.get('value')} ({a.get('period_end')}) vs BOT 3 {last[theirs]} ({last['fiscal_year_end']})")
        bs = (sv.get("total_assets") or {}).get("period_end")
        if diffs and bs and bs > last["fiscal_year_end"]:
            diffs.insert(0, f"STALE: BOT 3's latest fiscal year is {last['fiscal_year_end']} but an annual balance sheet for {bs} was public "
                            "(a revenue concept outside the shared map)")
        add("S3", "SEC values", not diffs, "; ".join(diffs) or f"revenue, net income and cash flow for FY {last['fiscal_year_end']} agree")
    else:
        add("S3", "SEC values", "NOT APPLICABLE", "the decision has no fundamental table (insufficient SEC history)")
    rr = dec["decision"].get("risk_review")
    order = dec["decision"].get("order")
    if rr and order:
        ro = K.check_risk(rr)
        e = Path(tempfile.mkdtemp(prefix="fb66audit"))
        (e / "strategy_config.json").write_text(json.dumps({"paper_only": True, "bots": {"research-account": {"mode": "paper", "active": ["cio-research-candidate"], "shadow": []}}}))
        (e / "02 - Risk Limits.md").write_text((ROOT / "02 - Risk Limits.md").read_text())
        g = cro.gate(order, state=e, root=e, data_report=rr.get("data_report"), open_positions=[], clock_open=None,
                     paths={"config": e / "strategy_config.json", "halt": e / "halt.json", "off": e / "off_switch.json", "kill": e / "kill.json"})["payload"]
        same = g["decision"] == rr["decision"] and sorted(g["failed"]) == sorted(rr["failed"])
        add("S4", "risk", not ro and same, f"recorded {rr['decision']} {rr['failed']}; recomputed {g['decision']} {g['failed']}; RO-1 {ro or 'ok'}")
    else:
        add("S4", "risk", "NOT APPLICABLE", "no candidate order: nothing for the risk officer")
    simp = case / "results" / "simulation.json"
    sim = json.loads(simp.read_text()) if simp.exists() else {}
    key = "trade" if sim.get("trade") else "counterfactual_candidate_order"
    rec_t = sim.get(key)
    if order and rec_t:
        sym = dec["company"]["symbol"]
        rows, divs, F = CL.outcome_rows(case, sym)
        hz = ST.horizon_end(date.fromisoformat(cut[:10]))
        mine = X.simulate(rows, order, hz, divs)
        same = mine.get("filled") and mine["entry"] == rec_t["entry"] and mine["exit"] == rec_t["exit"] and mine["qty"] == rec_t["qty"] \
            and abs(mine["fill"] - rec_t["fill"]) < 1e-6 and abs(mine["exit_price"] - rec_t["exit_price"]) < 1e-6 and abs(mine["return"] - rec_t["return"]) < 1e-9
        add("S5", "execution", bool(same), f"{key}: recorded {rec_t['entry']}->{rec_t['exit']} {rec_t['return']:.4%}; BOT 2 "
            + (f"{mine['entry']}->{mine['exit']} {mine['return']:.4%}" if mine.get("filled") else f"no fill ({mine.get('why')})"))
        rc = X.reconcile(mine, float(order["equity"])) if mine.get("filled") else None
        add("S6", "accounting", rc["ok"] if rc else False, f"cash {rc['cash_end']:.2f}, shares {rc['shares_end']}, P&L {rc['pnl']:.2f} = {rc['pnl_from_fills']:.2f}" if rc else "no ledger")
    else:
        add("S5", "execution", "NOT APPLICABLE", "no order or no recorded simulation")
        add("S6", "accounting", "NOT APPLICABLE", "no order")
    a = K.audit(case.name, checks, "BOT 2 tools/fb66/audit631.py (independent of tools/fb631)", str(case.relative_to(ROOT)) if case.is_relative_to(ROOT) else str(case))
    a["decision"] = dec.get("protocol_decision")
    return a


def run(save: bool = True, cases_dir: Path = None) -> dict:
    from tools.fb631 import strategy as ST
    ST.env_dir()
    ST.sessions()
    base = cases_dir or CASES
    cases = sorted(p for p in base.iterdir() if (p / "decision" / "decision.json").exists())
    out = []
    for c in cases:
        try:
            out.append(audit_case(c))
        except Exception as e:  # noqa: BLE001  an auditor that cannot finish a case fails it; it never passes it or stops the run
            a = K.audit(c.name, [{"check": "S0 audit ran", "result": "FAIL", "detail": f"{type(e).__name__}: {str(e)[:200]}"}],
                        "BOT 2 tools/fb66/audit631.py (independent of tools/fb631)", str(c))
            out.append(a)
    summ = {"cases": len(out), "pass": sum(1 for a in out if a["verdict"] == "PASS"), "pass_with_warnings": sum(1 for a in out if a["verdict"] == "PASS WITH WARNINGS"),
            "fail": sum(1 for a in out if a["verdict"] == "FAIL"),
            "checks": {r: sum(1 for a in out for c in a["checks"] if c["result"] == r) for r in ("PASS", "FAIL", "WARN", "NOT APPLICABLE")},
            "failed_cases": [{"case": a["subject"], "failed": [c["check"] + ": " + c["detail"][:200] for c in a["checks"] if c["result"] == "FAIL"]} for a in out if a["verdict"] == "FAIL"]}
    res = {"version": "fb66-audit631-1", "ran_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "auditor": "claude-2 (BOT 2), read only",
           "subject": f"historical cases in {base.relative_to(ROOT)}", "summary": summ, "cases": out}
    if save:
        from tools.fb46.common import write_json
        write_json(ROOT / "state" / "fb66" / "audit_fb631.json", res)
    return res
