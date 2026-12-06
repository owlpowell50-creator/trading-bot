"""
The cross-bot integration test (Financial Brain 66.0, phase 14), on a DEVELOPMENT case only.

    BOT 1 verified financial records      state/reality/pit (point-in-time SEC records), identity sources
        -> BOT 2 research and retrieval    tools/fb66/research.dossier at the decision cutoff
        -> BOT 3 decision pipeline         tools/fb631/strategy.decide (cio-631, the current engine) on the case snapshot
        -> independent risk validation     the decision's FB46 risk review checked (RO-1) and recomputed in a fresh environment
        -> historical execution            BOT 3's trade rule (strategy.trade) AND BOT 2's own implementation of its written
                                           rule, on the bars after the decision; the two must agree
        -> portfolio accounting            an event ledger (cash, shares, dividends, costs) that must reconcile
        -> independent audit               one AR-1 audit over every stage
        -> research memory update          a hash-chained record in state/fb66/research_memory.jsonl, which the BOT 2
                                           retrieval then finds (and does not find before it was written)

The case is the original Financial Brain 63.0 NuScale snapshot (data/fb63/snapshot), which the FB64-67 specification
reserves for investigating defects. It is read, never written; this run is an engineering test, not evidence of
investment performance, and it is not the preserved 63.0 decision (that one used cio-630 and stays as it was).
"""
from __future__ import annotations

import csv
import gzip
import json
import math
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Optional

from . import contracts as K
from . import research as R

ROOT = K.ROOT
STATE = ROOT / "state" / "fb66"
MEMORY = STATE / "research_memory.jsonl"
CASE63 = ROOT / "data" / "fb63"
QUANT_FROM = ROOT / "data" / "fb631" / "cases" / "FB631-2025-09-30-S1" / "snapshot" / "quant.json"   # same decision date


def _csv(p: Path) -> list:
    out = []
    with p.open() as f:
        for r in csv.DictReader(f):
            out.append({k: (float(v) if k != "date" and v not in ("", None) else (v if k == "date" else None)) for k, v in r.items()})
    return out


def load_case63() -> dict:
    """Adapter: the 63.0 snapshot -> the case shape BOT 3's strategy.decide documents (symbol, cik, name, sic, date, rows,
    spy_rows, cf, filings, former_names, news, macro, sector_rows, second)."""
    s = CASE63 / "snapshot"
    ident = json.loads((s / "identity.json").read_text())
    man = json.loads((s / "MANIFEST.json").read_text())
    with gzip.open(s / "sec_companyfacts.json.gz", "rt") as f:
        cf = json.load(f)
    news = json.loads((s / "news.json").read_text())
    etf = ident.get("sector_etf_for_context")
    return {"symbol": ident["symbol_at_decision"], "cik": ident["cik"], "name": ident["name_at_decision"], "sic": ident.get("sic"),
            "date": man["decision_timestamp"][:10], "rows": _csv(s / f"prices_{ident['symbol_at_decision']}.csv"), "spy_rows": _csv(s / "prices_SPY.csv"),
            "sector_rows": _csv(s / f"prices_{etf}.csv") if etf and (s / f"prices_{etf}.csv").exists() else None,
            "cf": cf, "filings": json.loads((s / "sec_filings.json").read_text())["filings"],
            "former_names": ident.get("former_names_until_decision") or [], "news": {"items": news.get("items") or []},
            "macro": json.loads((s / "macro.json").read_text()), "second": None, "second_label": "",
            "_decision_timestamp": man["decision_timestamp"], "_manifest_sha": __import__("hashlib").sha256((s / "MANIFEST.json").read_bytes()).hexdigest()}


# ------------------------------------------------------------------------------------------------ BOT 2's independent execution
def simulate(rows_after: list, order: dict, horizon_end: str, divs: dict, cost: float = 0.0010) -> dict:
    """BOT 2's own implementation of BOT 3's WRITTEN execution rule (tools/fb631/strategy.trade docstring), as an event
    ledger. Market buy at the first session with an open (wait up to 5), + cost; at most 1% of that session's volume;
    stop when a session's low reaches it, filled at min(open, stop) - cost; else sold at the close of the last session on
    or before the horizon, - cost. Cash dividends by ex date on shares held (an ex date on the entry day is not earned)."""
    ev, cash, shares = [], float(order["equity"]), 0
    ev.append({"date": None, "event": "opening cash", "cash_change": cash, "shares_change": 0, "cash_after": cash, "shares_after": 0})
    k = next((i for i, b in enumerate(rows_after[:5]) if b.get("open")), None)
    if k is None or order["qty"] <= 0:
        return {"filled": False, "ledger": ev, "why": "no session with an open in the first five"}
    b0 = rows_after[k]
    qty = int(order["qty"])
    if b0.get("volume"):
        qty = min(qty, math.floor(0.01 * b0["volume"]))
    if qty <= 0:
        return {"filled": False, "ledger": ev, "why": "1% volume cap leaves no shares"}
    fill = b0["open"] * (1 + cost)

    def post(d, what, dc, ds):
        nonlocal cash, shares
        cash += dc
        shares += ds
        ev.append({"date": d, "event": what, "cash_change": dc, "shares_change": ds, "cash_after": cash, "shares_after": shares})
    post(b0["date"], f"buy {qty} at {fill:.4f} (open {b0['open']} + {cost:.2%})", -qty * fill, qty)
    last, exit_ = b0, None
    for b in rows_after[k:]:
        if b["date"] > horizon_end:
            break
        if b["date"] > b0["date"] and divs.get(b["date"]):
            post(b["date"], f"dividend {divs[b['date']]} x {shares}", divs[b["date"]] * shares, 0)
        if b["low"] is not None and b["low"] <= order["stop"]:
            exit_ = (b["date"], min(b["open"], order["stop"]) * (1 - cost), "stop")
            break
        last = b
    if exit_ is None:
        exit_ = (last["date"], last["close"] * (1 - cost), "horizon" if rows_after[-1]["date"] >= horizon_end else "data ended")
    post(exit_[0], f"sell {qty} at {exit_[1]:.4f} ({exit_[2]})", qty * exit_[1], -qty)
    return {"filled": True, "entry": b0["date"], "fill": fill, "qty": qty, "exit": exit_[0], "exit_price": exit_[1], "reason": exit_[2],
            "dividends": sum(e["cash_change"] for e in ev if e["event"].startswith("dividend")), "ledger": ev,
            "pnl": cash - float(order["equity"]), "return": (exit_[1] * qty + sum(e["cash_change"] for e in ev if e["event"].startswith("dividend"))) / (fill * qty) - 1}


def reconcile(sim: dict, opening: float) -> dict:
    ev = sim["ledger"]
    cash = sum(e["cash_change"] for e in ev)
    shares = sum(e["shares_change"] for e in ev)
    chained = all(abs(ev[i]["cash_after"] - (ev[i - 1]["cash_after"] + ev[i]["cash_change"])) < 1e-6 for i in range(1, len(ev)))
    pnl = cash - opening
    expect = (sim["exit_price"] * sim["qty"] - sim["fill"] * sim["qty"] + sim["dividends"]) if sim.get("filled") else 0.0
    ok = chained and abs(cash - ev[-1]["cash_after"]) < 1e-6 and shares == 0 and abs(pnl - expect) < 1e-6
    return {"ok": ok, "cash_end": cash, "shares_end": shares, "pnl": pnl, "pnl_from_fills": expect, "running_balances_consistent": chained}


# ------------------------------------------------------------------------------------------------ the run
def run(save: bool = False) -> dict:
    from tools.fb631 import strategy as ST
    from tools.fb631 import pitfund as PF
    stages, blockers = [], []

    def stage(name, owner, ok, detail, data=None, interface=""):
        stages.append({"stage": name, "owner": owner, "interface": interface, "result": "PASS" if ok is True else "FAIL" if ok is False else str(ok),
                       "detail": detail, **({"data": data} if data is not None else {})})

    C = load_case63()
    cut = C["_decision_timestamp"]
    # 1. BOT 1 records
    pitp = ROOT / "state" / "reality" / "pit" / f"CIK{C['cik']:010d}.json"
    recs = json.loads(pitp.read_text())["records"] if pitp.exists() else []
    bad = [m for r in recs[:400] for m in K.check_financial(r)]
    known = [r for r in recs if K.known_by(r["available_at"], cut)]
    stage("BOT 1 verified financial records", "claude-1", bool(recs) and not bad,
          f"{len(recs)} PIT records for CIK {C['cik']} ({pitp.name}); FS-1 errors on the first 400: {len(bad)}; {len(known)} public by the cutoff {cut}",
          interface="state/reality/pit/*.json (FS-1)")
    # 2. BOT 2 dossier
    dz = R.dossier(str(C["cik"]), cut)
    leaks = [x for x in dz["items"] if K.parse_time(x["available_at"]) > K.parse_time(cut)]
    stage("BOT 2 research and retrieval", "claude-2", dz["identity"].get("status", "").startswith("RESOLVED") and not leaks and dz["sec"]["available"],
          f"dossier {dz['id']}: identity {dz['identity'].get('ticker')} ({dz['identity'].get('status')}), SEC values for FY {dz['sec'].get('fiscal_year_end')}, "
          f"{len(dz['items'])} items, excluded after the cutoff {dz['excluded_after_cutoff']}, leaks {len(leaks)}",
          {"id": dz["id"], "sha256": dz["sha256"], "sec": dz["sec"].get("values")}, "tools/fb66/research.dossier (BOT2-DOSSIER-1)")
    # 3. BOT 3 decision on the same cutoff
    sin = K.check_strategy_input(C, cut)
    quant = json.loads(QUANT_FROM.read_text())
    ST.env_dir()
    ST.sessions()
    dec = ST.decide("cio-631", {k: v for k, v in C.items() if not k.startswith("_")}, quant=quant["cio-631"])
    ft = dec.get("fundamental_table") or {}
    stage("BOT 3 decision pipeline", "claude-3", not sin and dec.get("spec_decision") not in (None, "ERROR"),
          f"cio-631 on the NuScale development snapshot: {dec.get('spec_decision')} (engine {dec.get('final')}); strategy-input contract SIN-1 errors: {sin or 'none'}; "
          f"quant record from {QUANT_FROM.parent.parent.name} (same decision date)",
          {"decision": dec.get("spec_decision"), "stances": dec.get("stances"), "why": dec.get("why")}, "tools/fb631/strategy.decide (SIN-1 in, decision out)")
    # 3b. BOT 1 vs BOT 3 data agreement through BOT 2
    agree = []
    if ft.get("years"):
        last = ft["years"][-1]
        for mine, theirs in (("revenue", "revenue"), ("net_income", "net_income"), ("operating_cash_flow", "ocf")):
            a = (dz["sec"].get("values") or {}).get(mine) or {}
            b = last.get(theirs)
            if b is None and not a:
                continue
            agree.append({"field": mine, "bot1_store_via_bot2": a.get("value"), "bot2_period": a.get("period_end"), "bot3_snapshot": b,
                          "bot3_period": last["fiscal_year_end"], "same": a.get("period_end") == last["fiscal_year_end"] and b is not None and a.get("value") is not None and abs(a["value"] - b) <= 0.5})
    stage("data agreement: BOT 1 store (via BOT 2) vs BOT 3 snapshot", "claude-1 / claude-3", bool(agree) and all(x["same"] for x in agree),
          "; ".join(f"{x['field']} {x['bot1_store_via_bot2']} ({x['bot2_period']}) vs {x['bot3_snapshot']} ({x['bot3_period']})" for x in agree) or "BOT 3 table empty",
          agree, "FS-1 values at the same cutoff")
    # 4. independent risk validation
    rr = dec.get("risk")
    order = dec.get("order")
    ro = K.check_risk(rr) if rr else ["no risk review"]
    recomputed = None
    if order:
        from tools.fb46 import cro
        e = Path(tempfile.mkdtemp(prefix="fb66risk"))
        (e / "strategy_config.json").write_text(json.dumps({"paper_only": True, "bots": {"research-account": {"mode": "paper", "active": ["cio-research-candidate"], "shadow": []}}}))
        (e / "02 - Risk Limits.md").write_text((ROOT / "02 - Risk Limits.md").read_text())
        g = cro.gate(order, state=e, root=e, data_report=dec.get("data_report") or rr.get("data_report"), open_positions=[], clock_open=None,
                     paths={"config": e / "strategy_config.json", "halt": e / "halt.json", "off": e / "off_switch.json", "kill": e / "kill.json"})
        recomputed = g["payload"]
    same_risk = bool(recomputed) and recomputed["decision"] == rr.get("decision") and sorted(recomputed.get("failed") or []) == sorted(rr.get("failed") or [])
    stage("independent risk validation (FB46 risk officer)", "FB46 / claude-2 check", not ro and (same_risk or not order),
          f"risk review {rr.get('decision') if rr else None}, failed {rr.get('failed') if rr else None}; RO-1 errors {ro or 'none'}; "
          f"recomputed in a fresh environment: {recomputed['decision'] if recomputed else 'no order'} failed {recomputed.get('failed') if recomputed else None}",
          {"recorded": rr and {k: rr.get(k) for k in ("decision", "failed")}, "recomputed": recomputed and {k: recomputed.get(k) for k in ("decision", "failed")}},
          "tools/fb46/cro.gate (RO-1)")
    findings = []
    moves = [x for x in ((rr or {}).get("data_report") or {}).get("price_moves") or [] if x.get("classification") == "UNRESOLVED"]
    if moves:
        cc = json.loads((CASE63 / "snapshot" / "crosscheck.json").read_text()).get(C["symbol"], {}).get("yahoo_vs_alpaca_raw", {})
        findings.append({"kind": "INTERFACE GAP (63.0 snapshot -> 63.1 engine)", "owner": "claude-3",
                         "detail": f"{len(moves)} one-day moves of 25%+ ({', '.join(m['date'] for m in moves)}) are UNRESOLVED because the 63.0 snapshot has no "
                                   f"per-move second-source returns (63.1's second_source.json format); its crosscheck.json only summarises: "
                                   f"{cc.get('days_compared')} days compared, {cc.get('days_over_0_5pct')} over 0.5%, max difference {cc.get('max_abs_diff')}. "
                                   "The risk officer therefore rejects on data quality. BOT 2 does not reconstruct Alpaca values it does not have.",
                         "effect": "the engineering run's REJECT is caused by the adapter's missing input, not by evidence that the prices are wrong"})
    # 5. execution: BOT 3's rule vs BOT 2's implementation
    d = date.fromisoformat(C["date"])
    hz = ST.horizon_end(d)
    out = CASE63 / "outcome"
    rows = [r for r in _csv(out / f"prices_{C['symbol']}.csv") if r["date"] > C["date"]]
    ca = json.loads((out / f"corporate_actions_{C['symbol']}.json").read_text())
    divs = {x["date"]: x["amount"] for x in (ca.get("yahoo_dividends") or [])}
    splits = ca.get("yahoo_splits") or []
    pb = K.check_bars([K.bar(r["date"], r["close"], r["open"], r["high"], r["low"], r["volume"]) for r in rows])
    t3 = ST.trade(rows, order, hz, divs) if order else None
    t2 = simulate(rows, order, hz, divs) if order else None
    agree_exec = bool(t3 and t2 and t2["filled"]) and t3["entry"] == t2["entry"] and t3["exit"] == t2["exit"] and t3["qty"] == t2["qty"] \
        and abs(t3["fill"] - t2["fill"]) < 1e-9 and abs(t3["exit_price"] - t2["exit_price"]) < 1e-9 and abs(t3["return"] - t2["return"]) < 1e-12
    kind = "approved trade" if dec.get("spec_decision", "").startswith("BUY") else "counterfactual candidate order (not approved: simulated only as a check)"
    stage("historical execution simulation", "claude-3 rule / claude-2 re-implementation", (agree_exec and not pb and not splits) if order else "NOT APPLICABLE",
          (f"{kind}: BOT 3 {t3['entry']} -> {t3['exit']} ({t3['reason']}) return {t3['return']:.4%}; BOT 2 {t2['entry']} -> {t2['exit']} ({t2['reason']}) return {t2['return']:.4%}; "
           f"horizon {hz}; PB-1 errors on the outcome bars: {len(pb)}; splits after the decision: {len(splits)}") if t3 and t2 and t2.get("filled") else f"no fill: {t2 and t2.get('why')}",
          {"bot3": t3, "bot2": t2 and {k: v for k, v in t2.items() if k != "ledger"}}, "tools/fb631/strategy.trade vs tools/fb66/crossbot.simulate")
    # 6. accounting
    rec = reconcile(t2, float(order["equity"])) if t2 and t2.get("filled") else None
    stage("portfolio accounting", "claude-2", rec["ok"] if rec else "NOT APPLICABLE",
          f"{len(t2['ledger'])} ledger events; cash {rec['cash_end']:.2f}, shares {rec['shares_end']}, P&L {rec['pnl']:.2f} = fills and dividends {rec['pnl_from_fills']:.2f}; "
          f"running balances consistent: {rec['running_balances_consistent']}" if rec else "no fill",
          {"ledger": t2["ledger"] if t2 else None, "reconciliation": rec}, "event ledger (cash, shares, dividends, costs)")
    # 7. independent audit
    au = K.audit("cross-bot integration on the NuScale development case", [{"check": s["stage"], "result": s["result"], "detail": s["detail"][:300]} for s in stages],
                 "BOT 2 tools/fb66/crossbot.py", "state/fb66/crossbot.json")
    stage("independent audit", "claude-2", not K.check_audit(au) and au["verdict"] != "FAIL", f"AR-1 verdict {au['verdict']} over {len(au['checks'])} checks", au, "AR-1")
    # 8. research memory, then retrieval must see it only after it was written
    mem = None
    if save:
        from tools.fb46.common import chain_append
        body = {"kind": "integration_result", "company": {"cik": C["cik"], "ticker": C["symbol"]}, "case": "FB63-CASE-1 (development)",
                "decision_cutoff": cut, "engine": "cio-631", "decision": dec.get("spec_decision"), "audit_verdict": au["verdict"],
                "dossier": dz["id"], "execution_check": stages[5]["result"], "validation": "VALIDATED CALCULATION (engineering)",
                "note": "engineering result, not evidence of investment performance"}
        mem = chain_append(MEMORY, body)
        after = R.dossier(str(C["cik"]), datetime.now(timezone.utc).isoformat())
        seen_after = any(x["category"] == "research memory (FB66)" and x["ref"] == f"MEM-{mem['seq']}" for x in after["items"])
        before = R.dossier(str(C["cik"]), cut)
        seen_before = any(x["category"] == "research memory (FB66)" for x in before["items"])
        stage("research memory update", "claude-2", seen_after and not seen_before,
              f"record MEM-{mem['seq']} appended to state/fb66/research_memory.jsonl (hash {mem['hash'][:12]}); found by retrieval now: {seen_after}; "
              f"found in the dossier at the decision cutoff: {seen_before} (must be False)", None, "state/fb66/research_memory.jsonl -> research.dossier")
    else:
        stage("research memory update", "claude-2", "NOT RUN", "run with --save to append the memory record", None, "state/fb66/research_memory.jsonl")
    blockers += ["live cross-session run: the three chats share files, not processes; this test exercises the bots' code interfaces in one process "
                 "(BOT 1's records and functions, BOT 3's engine and trade rule, FB46's risk officer) rather than a live hand-off between sessions"]
    results = [s["result"] for s in stages]
    res = "FAIL" if "FAIL" in results else "PASS WITH BLOCKERS" if (blockers or "NOT RUN" in results) else "PASS"
    out_ = {"version": "fb66-crossbot-1", "ran_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "case": "FB63-CASE-1 NuScale (development case, read only)",
            "decision_cutoff": cut, "stages": stages, "audit": au, "blockers": blockers, "findings": findings,
            "summary": {"result": res, "stages": {s["stage"]: s["result"] for s in stages}, "decision": dec.get("spec_decision")}}
    if save:
        from tools.fb46.common import write_json
        write_json(STATE / "crossbot.json", out_)
    return out_
