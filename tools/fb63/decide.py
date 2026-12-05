"""
decide.py - Financial Brain 63.0 decision stage. Runs the existing engines on the frozen snapshot ONLY and writes the
immutable decision record before any outcome data exists.

Boundary enforcement (not just instructions): main() installs a Python audit hook before reading anything. From then
on, opening or listing any file inside the repository is refused unless it is the snapshot, the pre-registration, the
decision folder or program code (tools/, bot/, vendor/). Today's state files (the live ledger, paper accounts, price
files with data after 2025-09-30), the outcome folder and the FB40 caches cannot be read by this process. The hook cannot
be removed once installed, so the decision runs as its own process (python -m tools.fb63 decide).
"""
from __future__ import annotations

import json
import math
import os
import shutil
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .common import (ACCOUNT, CASE, COST_BPS, D, DEC, DIR, MAX_NOTIONAL, PREREG, ROOT, SNAP, STOP_FRACTION, TRADE_RISK_USD, TS,
                     now, read_json, sha256_file, sha256_text, write_json)

ENV = DEC / "env"
ENGINE_FILES = ["tools/fb46/cio.py", "tools/fb46/cro.py", "tools/fb46/common.py", "tools/fb46/dataq.py", "bot/technical/agent.py",
                "bot/technical/signal.py", "bot/technical/analysis.py", "bot/technical/weekly.py", "bot/opportunity/indicators.py",
                "tools/factor_data.py", "tools/fb63/common.py", "tools/fb63/research.py", "tools/fb63/decide.py", "tools/fb63/quant.py",
                "tools/fb63/fetch.py"]
SPEC_DECISION = {"RESEARCH CANDIDATE APPROVED": "BUY CANDIDATE APPROVED FOR HISTORICAL SIMULATION", "NO TRADE": "NO TRADE",
                 "INSUFFICIENT EVIDENCE": "INSUFFICIENT EVIDENCE", "ADDITIONAL EVIDENCE REQUIRED": "ADDITIONAL RESEARCH REQUIRED",
                 "REJECTED": "NO TRADE"}
_GUARD = {"on": False, "blocked": []}


def install_guard():
    root = os.path.realpath(ROOT)
    allow = [os.path.realpath(p) for p in (SNAP, DEC, PREREG, ROOT / "tools", ROOT / "bot", ROOT / "vendor")]

    def ok(path) -> bool:
        if isinstance(path, int):
            return True
        p = os.path.realpath(os.fsdecode(path))
        if not (p == root or p.startswith(root + os.sep)):
            return True                                      # outside the repository: Python itself, the standard library
        return any(p == a or p.startswith(a + os.sep) for a in allow)

    def hook(event, args):
        if not _GUARD["on"]:
            return
        if event in ("open", "os.listdir", "os.scandir") and args and not ok(args[0]):
            p = os.fsdecode(args[0])
            _GUARD["blocked"].append(p)
            raise PermissionError(f"FB63 guard: {p} is outside the frozen snapshot (decision timestamp {TS.isoformat()})")

    sys.addaudithook(hook)
    _GUARD["on"] = True


def prepare_env():
    """The hypothetical research account the risk gate sees (written before the guard is on)."""
    ENV.mkdir(parents=True, exist_ok=True)
    write_json(ENV / "strategy_config.json", {"paper_only": True, "bots": {"research-account": {
        "mode": "paper", "active": ["cio-research-candidate"], "shadow": [],
        "why": "FB63 hypothetical $100,000 historical research account (pre-registration amendment 2)"}}})
    shutil.copyfile(ROOT / "02 - Risk Limits.md", ENV / "02 - Risk Limits.md")


def check_snapshot() -> dict:
    m = read_json(SNAP / "MANIFEST.json")
    bad = [f for f, x in m["files"].items() if sha256_file(SNAP / f) != x["sha256"]]
    return {"manifest_sha256": sha256_file(SNAP / "MANIFEST.json"), "files": len(m["files"]), "mismatched": bad,
            "no_future_data_assertion": m.get("no_future_data"), "frozen": m.get("frozen")}


def snapshot_data_report(sym: str, rows: list) -> dict:
    from bot.opportunity import indicators as I
    from bot.opportunity import agent as OA
    from .research import bars_fb45
    b = bars_fb45(rows)
    issues = I.check_bars(b[-260:]) + OA._gaps(b)
    jumps = [f"{y['date']} {y['close'] / x['close'] - 1:+.1%}" for x, y in zip(rows[-260:], rows[-259:]) if abs(y["close"] / x["close"] - 1) > 0.25]
    issues += [f"one-day move above 25%: {j}" for j in jumps]
    return {"series": [{"symbol": sym, "status": "FAIL" if issues else "PASS", "issues": issues}],
            "source": "FB63 snapshot (bar validation of FB41 indicators.check_bars, gaps, 25% one-day jumps over the last 260 sessions)"}


def run_views(S: dict) -> dict:
    from tools.fb46 import cio
    from . import research as R
    sym, ident = S["symbol"], S["identity"]
    rows = S["prices"][sym]
    body = json.dumps(S["cf"]).encode()
    fd = cio.fundamentals(ident["cik"], D - timedelta(days=1), fetch=lambda url: (200, body))   # filed <= 2025-09-29 == before the cutoff
    fund = cio.fundamental_view(fd)
    fund["table"] = fd
    from bot.technical import agent as TA, history as HI
    HI.record_summary = lambda path=None: {"replay": None, "note": "not used: FB45's replay is dated December 2026, after the decision"}
    t45 = TA.stance(sym, R.bars_fb45(rows), now=TS)
    tech = {"stance": t45["stance"], "evidence": t45.get("evidence", []), "fb45": {k: v for k, v in t45.items() if k != "rule_history"},
            "cio_minimal_technical_view": cio.technical_view([(r["date"], r["adjclose_pit"]) for r in rows])}
    ind = R.indicators(rows)
    tech["indicators"] = ind
    bc = R.beta_corr(rows, S["prices"]["SPY"])
    tech["beta"] = bc.get("beta")
    news = R.news_view(S["news"], S["filings"], D)
    q = S["quant"]
    quant = {"stance": "SUPPORTIVE" if q.get("validated_edge") else "NEGATIVE", "validated_edge": bool(q.get("validated_edge")),
             "evidence": [f"{q.get('verdict')}: the CIO's two-line rule, {q.get('first_return_month')}..{q.get('last_return_month')} "
                          f"({q.get('months')} months, data before the decision only)",
                          "excess over the equal-weight universe: " + ", ".join(
                              f"{k} {v.get('annualised', 0):+.1%}/yr t={v.get('t') if v.get('t') is None else round(v['t'], 2)}"
                              for k, v in [("full", q["excess_vs_equal_weight_universe"]["full"])] + list(q["excess_vs_equal_weight_universe"]["halves"].items())),
                          "the Brain's hypothesis ledger and FB40 records date from Nov-Dec 2026 and are NOT used (after the decision)"]}
    expo = {"stance": "NEUTRAL", "evidence": [f"one-year daily beta to SPY {bc['beta']:.2f}, correlation {bc['corr']:.2f} ({bc['from']}..{bc['to']})"
                                               if bc.get("available") else "not enough overlapping days",
                                               "the research account holds only cash: concentration is a sizing question"], "metrics": bc}
    return {"fundamental": fund, "technical": tech, "news": news, "quant": quant, "exposure": expo}


def candidate_order(px: float) -> dict:
    notional = min(MAX_NOTIONAL, TRADE_RISK_USD / (1 - STOP_FRACTION))
    qty = math.floor(notional / px)
    return {"bot": "research-account", "symbol": None, "side": "buy", "qty": qty, "price": px, "stop": round(px * STOP_FRACTION, 2),
            "strategy": "cio-research-candidate", "equity": ACCOUNT, "mode": "paper",
            "time": "2025-10-01T13:30:00+00:00", "data_as_of": D.isoformat(), "notional": qty * px,
            "sizing_rule": f"tools/fb46/cio.py: min(${MAX_NOTIONAL:,.0f}, ${TRADE_RISK_USD:,.0f} / 15%) = ${notional:,.2f}, whole shares"}


def allocation(order: dict, ind: dict, beta, decision: str) -> dict:
    n = order["qty"] * order["price"]
    vol = ind["vol252_annual"]
    stop_loss = (order["price"] - order["stop"]) * order["qty"]
    gap = abs(min(ind["worst_day_5y"], 0)) * n
    return {"qualifies": decision == "BUY CANDIDATE APPROVED FOR HISTORICAL SIMULATION",
            "candidate_position": {"shares": order["qty"], "notional": n, "share_of_account": n / ACCOUNT,
                                   "cash_remaining_if_bought": ACCOUNT - n * (1 + COST_BPS / 1e4)},
            "volatility": {"one_year_one_sigma_usd": n * vol, "stock_vol_252d": vol, "beta": beta,
                           "account_vol_contribution": n / ACCOUNT * vol},
            "liquidity": {"order_vs_60d_dollar_volume": n / ind["dollar_volume_60d_avg"] if ind.get("dollar_volume_60d_avg") else None},
            "downside": {"at_stop_usd": -stop_loss, "stop_plus_worst_5y_day_gap_usd": -(stop_loss + gap),
                         "worst_5y_drawdown_without_stop_usd": ind["max_drawdown_5y"] * n,
                         "max_loss_under_assumptions": f"about {stop_loss + gap:,.0f} USD ({(stop_loss + gap) / ACCOUNT:.2%} of the account): the 15% stop plus "
                                                       "a gap as large as the worst day of the last 5 years; a halt or delisting could lose the whole "
                                                       f"{n:,.0f} USD"},
            "account": f"${ACCOUNT:,.0f} cash, no margin, no other positions"}


def main() -> int:
    if (DEC / "decision.json").exists():
        print("decision already frozen: refusing to overwrite it (python -m tools.fb63 verify)")
        return 1
    if not (SNAP / "MANIFEST.json").exists():
        print("no snapshot")
        return 1
    if (DIR / "outcome").exists():
        print("outcome data exists before the decision: the seal is broken, refusing")
        return 1
    prepare_env()
    install_guard()
    from tools.fb46 import cro
    from . import research as R
    snap = check_snapshot()
    if snap["mismatched"]:
        raise SystemExit(f"snapshot files changed after freezing: {snap['mismatched']}")
    S = R.load()
    sym, ident = S["symbol"], S["identity"]
    views = run_views(S)
    fs = R.fact_sheet(S["cf"])
    rf = (S["macro"].get("DGS10", {}).get("observations") or [[None, 4.0]])[-1][1]
    price = S["prices"][sym][-1]["close"]
    val = R.valuation(fs, price, rf)
    mac = R.macro_view(S["macro"])
    nxt = R.next_report_estimate(views["news"]["periodic"])
    idc = R.identity_check(ident, S["news"], S["prices"])
    chal = R.challenges(fs, val, views["technical"]["indicators"], views["news"], idc, S["quant"], nxt)
    order = candidate_order(price)
    order["symbol"] = sym
    dq = snapshot_data_report(sym, S["prices"][sym])
    paths = {"config": ENV / "strategy_config.json", "halt": ENV / "halt.json", "off": ENV / "off_switch.json", "kill": ENV / "kill.json"}
    risk = cro.gate(order, state=ENV, root=ENV, data_report=dq, open_positions=[], paths=paths, clock_open=None,
                    log_path=DEC / "gate_log.jsonl")
    from tools.fb46.cio import decide as cio_decide
    cio_views = {k: views[k] for k in ("fundamental", "technical", "news", "quant", "exposure")}
    dec = cio_decide(cio_views, risk)
    high = [c for c in chal if c["result"] == "FLAG" and c["severity"] == "HIGH"]
    final = dec["decision"]
    veto = None
    if final == "RESEARCH CANDIDATE APPROVED" and high:
        final, veto = "ADDITIONAL EVIDENCE REQUIRED", "open HIGH-severity challenge: " + "; ".join(c["check"] for c in high)
    spec = SPEC_DECISION.get(final, final)
    if final == "NO TRADE" and dec["risk_veto"] and dec["why"].startswith("the CRO vetoed"):
        spec = "REJECTED BY RISK"
    th = R.thesis(sym, ident["name_at_decision"], fs, val, views["technical"]["indicators"], views["technical"], views["fundamental"],
                  views["news"], mac, chal, S["quant"])
    alloc = allocation(order, views["technical"]["indicators"], views["technical"]["beta"], spec)
    engines = {f: sha256_file(ROOT / f) for f in ENGINE_FILES if (ROOT / f).exists()}
    record = {
        "case": CASE, "kind": "investment_decision", "immutable": True,
        "decision_timestamp": TS.isoformat(), "computed_at": now(),
        "company": {"name": ident["name_at_decision"], "symbol": sym, "cik": ident["cik"], "sic": ident["sic"], "sic_description": ident["sic_description"]},
        "spec_decision": spec, "cio_engine_decision": dec["decision"], "final_engine_decision": final, "why": veto or dec["why"],
        "stances": dec["stances"], "contradictions": dec["contradictions"], "dissent": dec["dissent"],
        "risk_review": {"decision": risk["payload"]["decision"], "failed": risk["payload"]["failed"], "checks": risk["payload"]["checks"],
                        "record_id": risk["id"], "data_report": dq},
        "challenges": chal, "challenge_veto": veto, "identity_check": idc,
        "views": {k: {kk: vv for kk, vv in v.items() if kk not in ("table",)} for k, v in views.items()},
        "fundamental_table_cio": views["fundamental"]["table"], "fact_sheet": fs, "valuation": val, "macro": mac,
        "next_report_estimate": nxt, "thesis": th, "allocation": alloc,
        "order": {**order, "execution_rule": read_json(PREREG)["execution"]} if spec.startswith("BUY") else None,
        "counterfactual_order": {**order, "status": "NOT PLACED: recorded so the opportunity cost of the decision can be measured"} if not spec.startswith("BUY") else None,
        "horizon": read_json(PREREG)["horizon"],
        "integrity": {"snapshot": snap, "preregistration_sha256": sha256_file(PREREG), "engine_source_sha256": engines,
                      "fb45_rule_version": views["technical"]["fb45"].get("rule_version"), "cio_version": "fb46-cio-1", "cro_version": risk.get("version"),
                      "guard": {"on": _GUARD["on"], "blocked_attempts": _GUARD["blocked"]}},
        "assumptions": ["hypothetical $100,000 cash research account", "engines as on main c97630b plus tools/fb63 (hashes above)",
                        "headlines are counted, not classified", "monthly macro values are today's vintage"],
    }
    DEC.mkdir(parents=True, exist_ok=True)
    write_json(DEC / "decision.json", record)
    h = sha256_file(DEC / "decision.json")
    (DEC / "DECISION.sha256").write_text(f"{h}  decision.json\n")
    from tools.fb46.common import chain_append
    chain_append(DEC / "decision_log.jsonl", {"event": "decision frozen", "case": CASE, "decision_sha256": h, "spec_decision": spec,
                                             "snapshot_manifest_sha256": snap["manifest_sha256"]})
    print(json.dumps({"company": record["company"], "decision": spec, "why": record["why"], "stances": dec["stances"],
                      "risk": risk["payload"]["decision"], "risk_failed": risk["payload"]["failed"],
                      "high_challenges": [c["check"] for c in high], "decision_sha256": h,
                      "guard_blocked": _GUARD["blocked"]}, indent=1))
    return 0


def verify_decision() -> tuple:
    p = DEC / "decision.json"
    if not p.exists():
        return False, "no decision record"
    want = (DEC / "DECISION.sha256").read_text().split()[0] if (DEC / "DECISION.sha256").exists() else None
    got = sha256_file(p)
    if want != got:
        return False, f"decision.json changed after it was frozen ({got[:12]} vs {want and want[:12]})"
    rec = read_json(p)
    if rec["integrity"]["snapshot"]["manifest_sha256"] != sha256_file(SNAP / "MANIFEST.json"):
        return False, "snapshot manifest changed after the decision"
    m = read_json(SNAP / "MANIFEST.json")
    bad = [f for f, x in m["files"].items() if sha256_file(SNAP / f) != x["sha256"]]
    if bad:
        return False, f"snapshot files changed: {bad}"
    from tools.fb46.common import chain_verify
    okc, why = chain_verify(DEC / "decision_log.jsonl")
    if not okc:
        return False, f"decision log: {why}"
    import subprocess
    try:
        tracked = subprocess.run(["git", "ls-files", "--error-unmatch", "data/fb63/decision/decision.json", "data/fb63/decision/DECISION.sha256"],
                                 cwd=ROOT, capture_output=True, text=True)
        clean = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", "data/fb63/decision"], cwd=ROOT)
        if tracked.returncode != 0 or clean.returncode != 0:
            return False, "the decision record is not committed (or differs from the commit): commit it before any outcome data"
    except FileNotFoundError:
        pass
    return True, f"decision {got[:12]} intact, committed, snapshot unchanged ({len(m['files'])} files)"
