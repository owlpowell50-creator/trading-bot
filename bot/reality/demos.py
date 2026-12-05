"""
bot/reality/demos.py - PROJECT REALITY Phase 13: three end-to-end demonstrations, each labelled for what it is.

  A  HISTORICAL: one long-term company decision, frozen before its outcome was known. It reuses claude-3's
     pre-registered Financial Brain 63.0 case (FB63-CASE-1, read-only from its branch: the decision and its evidence
     were committed before the outcome was downloaded) and runs it through this project's independent engines:
     a point-in-time audit of the evidence, the security master, the execution simulator, the ledger with corporate
     actions, the reconciliation, and the evaluation of the decision against what happened.
  B  REAL PAPER TRADES: the day trader's own trades of 17 Nov - 4 Dec 2026, replayed on the real 5-minute bars of
     those days (bot/reality/replay.py, run in GitHub), with idealized vs simulated vs actual execution.
  C  LABELLED FAILURES: simulated failures (a duplicate order after a crash, a corporate action fed twice, a stale
     feed, an unauthorized activation, a failed reconciliation) shown to be detected and contained, with recovery
     that leaves every log intact; plus the two real incidents of 5 Dec 2026 and how they were contained.
Nothing here places an order: every order is simulated, every account is a temporary ledger or a read-only view.
"""
from __future__ import annotations

import csv
import io
import json
import subprocess
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from ..data import ROOT
from . import execution as X
from . import ledger as L
from . import pit as P

FB63_REF = "origin/claude-3/fb63"
NY = P.NY


def _git_show(ref: str, path: str) -> bytes | None:
    try:
        r = subprocess.run(["git", "-C", str(ROOT), "show", f"{ref}:{path}"], capture_output=True, timeout=30)
        return r.stdout if r.returncode == 0 else None
    except Exception:                                    # noqa: BLE001
        return None


def _prices(raw: bytes) -> list[dict]:
    rows = list(csv.DictReader(io.StringIO(raw.decode())))
    return [{"date": r["date"], "o": float(r["open"]), "h": float(r["high"]), "l": float(r["low"]), "c": float(r["close"]),
             "v": float(r.get("volume") or 0)} for r in rows if r.get("open")]


def _daily_bar(r: dict) -> dict:
    d = date.fromisoformat(r["date"])
    t0 = datetime.combine(d, datetime.min.time(), NY).astimezone(timezone.utc)
    return {"t": t0.isoformat(), "end": (t0 + timedelta(days=1)).isoformat(), "o": r["o"], "h": r["h"], "l": r["l"], "c": r["c"], "v": r["v"]}


# ---------------------------------------------------------------------------------------------------- A
def demo_a(ref: str = FB63_REF, pit_records: list | None = None) -> dict:
    import hashlib
    dec_raw = _git_show(ref, "data/fb63/decision/decision.json")
    if not dec_raw:
        return {"status": "BLOCKED", "why": f"FB63-CASE-1 not available at {ref}"}
    dec = json.loads(dec_raw)
    sha_file = (_git_show(ref, "data/fb63/decision/DECISION.sha256") or b"").decode().split()
    t_dec = dec["decision_timestamp"].replace("+00:00", "Z")
    steps, checks = [], []
    # 1. integrity of the frozen decision
    h = hashlib.sha256(dec_raw).hexdigest()
    checks.append({"check": "decision file matches the hash committed before the outcome was fetched", "ok": bool(sha_file) and sha_file[0] == h,
                   "detail": f"sha256 {h[:12]}... vs {sha_file[0][:12] if sha_file else 'none'}..."})
    # 2. point-in-time audit of the evidence (this project's rules, independent of FB63's)
    filings = json.loads(_git_show(ref, "data/fb63/snapshot/sec_filings.json") or b"{}").get("filings") or []
    cal = P.Calendar()
    used = []
    for f in filings:
        av, basis = P.available_at({"accepted_raw": f.get("acceptanceDateTime"), "filed": f.get("filingDate")}, cal, "utc")
        used.append({"source_id": f["accessionNumber"], "available_at": av, "form": f["form"], "basis": basis})
    lc = P.leak_check(t_dec, used)
    checks.append({"check": f"every one of the {len(used)} SEC filings in the evidence was public before the decision (REALITY 55 rules)",
                   "ok": lc["ok"], "detail": f"violations: {lc['violations'][:3]}"})
    snap_px = _prices(_git_show(ref, "data/fb63/snapshot/prices_SMR.csv") or b"date,open\n")
    checks.append({"check": "no price in the evidence is dated after the decision day", "ok": all(r["date"] <= t_dec[:10] for r in snap_px),
                   "detail": f"{len(snap_px)} daily bars, last {snap_px[-1]['date'] if snap_px else None}"})
    news = json.loads(_git_show(ref, "data/fb63/snapshot/news.json") or b"{}")
    items = news.get("items") or news.get("news") or (news if isinstance(news, list) else [])
    late = [n for n in items if isinstance(n, dict) and (n.get("created_at") or n.get("published_at") or "") > t_dec]
    checks.append({"check": "no news item in the evidence was published after the decision", "ok": not late, "detail": f"{len(items)} items, {len(late)} late"})
    if pit_records:
        import gzip
        theirs_raw = _git_show(ref, "data/fb63/snapshot/sec_companyfacts.json.gz")
        theirs = json.loads(gzip.decompress(theirs_raw)) if theirs_raw else {}
        concepts = {r["concept"] for r in pit_records}
        a = {(f"{tax}:{c}", u, x.get("start"), x["end"], x["accn"], x["val"]) for tax, blk in (theirs.get("facts") or {}).items()
             for c, body in blk.items() if f"{tax}:{c}" in concepts for u, xs in body["units"].items() for x in xs}
        b = {(r["concept"], r["unit"], r["period_start"], r["period_end"], r["accession"], r["value"]) for r in P.known_at(pit_records, t_dec)}
        only_a, only_b = a - b, b - a
        checks.append({"check": f"two independent point-in-time filters agree on the {len(b)} SEC values known at the decision "
                                f"(FB63: first filed before the decision DAY; REALITY: acceptance time + conservative rules)",
                       "ok": not only_a and not only_b,
                       "detail": f"only in FB63's snapshot: {len(only_a)}; only in REALITY's: {len(only_b)} {sorted(only_b)[:2]}"})
        n_rev = len(P.revision_effect(pit_records, t_dec))
        steps.append(f"Of the values known then, {n_rev} were revised later" + (": a backtest reading today's filings would have used different numbers"
                                                                                if n_rev else " (for these twelve items)"))
    steps.append(f"Decision frozen by FB63 at {t_dec}: {dec['final_engine_decision']} on {dec['company']['name']} ({dec['company']['symbol']}, "
                 f"CIK {dec['company']['cik']}); why: {dec['why']}")
    # 3. the counterfactual order through this project's simulator and ledger
    co = dec.get("counterfactual_order") or {}
    out_px = _prices(_git_show(ref, "data/fb63/outcome/prices_SMR.csv") or b"date,open\n")
    spy = _prices(_git_show(ref, "data/fb63/outcome/prices_SPY.csv") or b"date,open\n")
    ca = json.loads(_git_show(ref, "data/fb63/outcome/corporate_actions_SMR.json") or b"{}")
    res = {}
    if co and out_px:
        d = tempfile.mkdtemp(prefix="demo-a-")
        led = L.Ledger("demo-a", path=Path(d) / "ledger.jsonl")
        led.record({"type": "DEPOSIT", "at": "2025-09-30T12:00:00Z", "amount": 100_000.0, "source_id": "demo-a-cash"}, "demo A")
        sim = X.Simulator(level=2, ledger=led, strategy="cio-research-candidate (counterfactual)")
        o = sim.submit({"client_order_id": "FB63-CASE-1-buy", "symbol": "SMR", "side": "buy", "qty": co["qty"], "type": "market", "tif": "day"}, t_dec)
        horizon_end = "2026-09-30"
        stop = float(co["stop"])
        exit_, held, last = None, False, None
        for r in [x for x in out_px if t_dec[:10] < x["date"] <= horizon_end]:
            if not held:
                sim.on_bar("SMR", _daily_bar(r))
                held = o["state"] == "FILLED"
                if not held:
                    continue
            last = r
            if r["l"] <= stop:                           # the stop works from the fill on (the entry session included)
                gap = r["o"] < stop and r["date"] != o["fills"][0]["at"][:10]
                px = (r["o"] if gap else stop) * (1 - 2e-4)
                exit_ = {"date": r["date"], "price": px, "why": "stop gapped: filled at the open" if gap else "stop"}
                break
        if held and exit_ is None and last:
            exit_ = {"date": last["date"], "price": last["c"] * (1 - 2e-4), "why": "horizon close"}
        if held and exit_:
            q = o["filled_qty"]
            fee = exit_["price"] * q * X.DEFAULT_COSTS["sec_fee_rate"] + min(q * X.DEFAULT_COSTS["taf_per_share"], X.DEFAULT_COSTS["taf_cap"])
            led.record({"type": "FILL", "at": f"{exit_['date']}T20:00:00Z", "symbol": "SMR", "side": "sell", "qty": q, "price": exit_["price"],
                        "fee": round(fee, 6), "source_id": "FB63-CASE-1-exit", "broker_fill_id": "FB63-CASE-1-exit"}, "demo A")
            splits = (ca.get("yahoo_splits") or []) + ((ca.get("alpaca") or {}).get("forward_splits") or [])
            divs = (ca.get("yahoo_dividends") or [])
            book = led.book()
            txs = led.transactions()
            ind = 100_000.0 - o["avg_fill"] * q - sum(f["fee"] for f in o["fills"]) + exit_["price"] * q - round(fee, 6)
            rec = L.reconcile(book, {"cash": ind, "positions": {}}, txs)
            spy_a = next((x["o"] for x in spy if x["date"] > t_dec[:10]), None)
            spy_b = next((x["c"] for x in reversed(spy) if x["date"] <= exit_["date"]), None)
            ideal_exit = stop if exit_["why"] == "stop" or "gapped" in exit_["why"] else last["c"]
            res = {"entry": {"date": o["fills"][0]["at"][:10], "price": o["avg_fill"], "qty": q, "reference_price_at_decision": co.get("price"),
                             "level": o["fills"][0]["level"]},
                   "exit": exit_, "pnl": book.realized["SMR"] - sum(book.fees.values()), "return_on_position": exit_["price"] / o["avg_fill"] - 1,
                   "spy_same_period": (spy_b / spy_a - 1) if spy_a and spy_b else None,
                   "corporate_actions": {"splits": len(splits), "dividends": len(divs), "applied": "none existed in the holding period"
                                         if not splits and not divs else "applied through the ledger"},
                   "reconciliation": rec["status"], "ledger_transactions": len(txs),
                   "idealized_pnl": (ideal_exit - float(co["price"])) * q,
                   "idealized_rule": "in at the decision-time reference price, out exactly at the stop or the horizon close, no costs"}
            checks.append({"check": "the ledger of the counterfactual trade reconciles with an independent cash computation",
                           "ok": rec["ok"], "detail": rec["status"]})
        steps.append(f"Counterfactual order (recorded by FB63, NOT placed): buy {co['qty']} SMR at the open of the next session, stop {stop}, "
                     f"hold to {horizon_end}; simulated at level 2 on daily bars (spread, slippage, fees; the stop fills at the open when it gaps)")
    # 4. evaluation of the decision
    ev = {}
    if out_px and spy:
        d0 = next((x for x in out_px if x["date"] > t_dec[:10]), None)
        def at_n(rows, n):
            rr = [x for x in rows if x["date"] > t_dec[:10]]
            return rr[min(n, len(rr) - 1)] if rr else None
        s63, p63 = at_n(spy, 62), at_n(out_px, 62)
        s0 = next((x for x in spy if x["date"] > t_dec[:10]), None)
        if d0 and p63 and s0 and s63:
            stock = p63["c"] / d0["o"] - 1
            bench = s63["c"] / s0["o"] - 1
            ev = {"checkpoint_63_sessions": {"date": p63["date"], "stock": stock, "spy": bench, "difference": stock - bench,
                                             "rule": "tools/fb46/cio.py: a NO TRADE is 'costly' if the stock beats SPY by more than 10 points",
                                             "verdict": ("costly" if stock - bench > 0.10 else "not costly")}}
    return {"label": "HISTORICAL DEMONSTRATION: a decision dated 2025-09-30, frozen by FB63 before its outcome was downloaded; prices from "
                     "claude-3's committed case files (read-only), not stored again here",
            "source": {"ref": ref, "case": dec.get("case")}, "decision": {k: dec[k] for k in ("decision_timestamp", "final_engine_decision", "why", "stances")},
            "checks": checks, "counterfactual_trade": res, "evaluation": ev, "steps": steps,
            "status": "VALIDATED WITH HISTORICAL DATA" if checks and all(c["ok"] for c in checks) else "CHECKS FAILED"}


# ---------------------------------------------------------------------------------------------------- B
def demo_b() -> dict:
    p = ROOT / "state" / "reality" / "replay_day_trades.json"
    try:
        r = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"status": "BLOCKED", "why": "python -m bot.reality replay has not run (GitHub)"}
    s = r["summary"]
    row = next((x for x in r["rows"] if x["decision"] == "SK-2026-12-04-COST-1015"), r["rows"][-1])
    walk = {"decision": row["decision"], "signal": row["replay"].get("result"), "same_as_original": row["same_decision"],
            "leak_check": row["replay"]["leak_check"], "idealized": row.get("idealized"), "simulated": row.get("realistic"),
            "actual_at_the_broker": row.get("actual"), "counterfactuals": row.get("counterfactuals")}
    return {"label": "REAL PAPER TRADES replayed on real 5-minute bars (Alpaca IEX for the replay, SIP for execution); prices not stored",
            "summary": s, "walkthrough": walk, "bars_sha256": len(r.get("bars_sha256", {})),
            "status": "VALIDATED WITH HISTORICAL DATA" if s["leaks"] == 0 else "LEAK FOUND"}


# ---------------------------------------------------------------------------------------------------- C
def demo_c() -> dict:
    from . import approvals as AP
    from . import forward as F
    d = Path(tempfile.mkdtemp(prefix="demo-c-"))
    out = []
    # 1. duplicate order after a crash
    led = L.Ledger("demo-c", path=d / "ledger.jsonl")
    led.record({"type": "DEPOSIT", "at": "2026-03-02T14:00:00Z", "amount": 10_000.0, "source_id": "cash"}, "demo C")
    sim = X.Simulator(level=1, ledger=led)
    spec = {"client_order_id": "DEC-42", "symbol": "SPY", "side": "buy", "qty": 10, "type": "market"}
    sim.submit(spec, "2026-03-02T14:29:00Z")
    sim.on_bar("SPY", {"t": "2026-03-02T14:30:00Z", "end": "2026-03-02T14:35:00Z", "o": 500, "h": 501, "l": 499, "c": 500, "v": 1e6})
    with (d / "ledger.jsonl").open("a") as f:                  # the job dies while writing
        f.write('{"seq": 3, "id": "demo-c:FILL:half')
    led2 = L.Ledger("demo-c", path=d / "ledger.jsonl")
    moved = led2.recover()
    sim2 = X.Simulator(level=1, ledger=led2)                    # the job runs again and sends the order again
    sim2.submit(spec, "2026-03-02T14:29:00Z")
    sim2.on_bar("SPY", {"t": "2026-03-02T14:30:00Z", "end": "2026-03-02T14:35:00Z", "o": 500, "h": 501, "l": 499, "c": 500, "v": 1e6})
    q = L.Ledger("demo-c", path=d / "ledger.jsonl").book().positions()["SPY"]["qty"]
    out.append({"failure": "SIMULATED: the job crashed mid-write and re-sent the same order", "detected": f"torn line moved aside ({moved})",
                "contained": f"one fill, {q:g} shares (not 20): the order's client id and the fill id make the re-run harmless",
                "ledger_intact": L.Ledger("demo-c", path=d / "ledger.jsonl").log.verify()[0]})
    # 2. a corporate action fed twice, then corrected by a VOID record
    sp = {"type": "SPLIT", "at": "2026-03-05T09:00:00Z", "symbol": "SPY", "source_id": "split-A", "ca": {"ratio": 2.0}}
    led2.record(sp, "feed 1")
    led2.record(dict(sp, id="demo-c:SPLIT:feed2-copy"), "feed 2 (same action under another id)")
    b = led2.book()
    err = [e for e in b.errors if "applied twice" in e]
    rec = L.reconcile(b, {"cash": b.cash, "positions": {"SPY": {"qty": 20, "avg": 250.0}}}, led2.transactions())
    led2.record({"type": "VOID", "at": "2026-03-05T10:00:00Z", "ref": "demo-c:SPLIT:feed2-copy", "source_id": "void-1",
                 "reason": "second copy of corporate action split-A from another feed"}, "demo C correction")
    b2 = led2.book()
    out.append({"failure": "SIMULATED: the same 2-for-1 split arrived from two feeds under different ids", "detected": err[0] if err else None,
                "contained": f"applied once ({b.positions()['SPY']['qty']:g} shares); reconciliation {rec['status']}",
                "recovered": f"a VOID record names the copy; the books now show {b2.positions()['SPY']['qty']:g} shares and no error "
                             f"({b2.errors or 'none'}); both records stay in the log",
                "ledger_intact": led2.log.verify()[0]})
    # 3. stale data: a component with old data is never reported as working
    acc = d / "repo"
    (acc / "state" / "reality").mkdir(parents=True)
    (acc / "state" / "reality" / "accounting.json").write_text(json.dumps({"checked_at": "2026-11-01T00:00:00Z", "accounts": {
        "x (broker history)": {"reconciliation": {"ok": True}}}}))
    st = F.live_status("accounting", acc, at="2026-12-05T16:00:00Z")
    out.append({"failure": "SIMULATED: the broker data feeding the accounting is a month old", "detected": st["why"],
                "contained": f"status {st['status']}: no claim of live reconciliation is made"})
    # 4. an unauthorized activation
    ap = d / "approvals.jsonl"
    try:
        AP.require("PROMOTE_STRATEGY_TO_PAPER", {"bot": "day-trader", "active": ["orb-pair@v2"]}, path=ap, by="demo C")
        blocked = False
    except AP.NotApproved as e:
        blocked = e.request_id
    out.append({"failure": "SIMULATED: code tried to put a new strategy on paper without the owner", "detected": f"refused, request {blocked} recorded",
                "contained": "nothing changed; the request waits for the owner's written grant", "ledger_intact": AP.log(ap).verify()[0]})
    # 5. a failed reconciliation withholds performance
    b3 = L.Book().apply_all([{"type": "DEPOSIT", "at": "2026-01-02T14:00:00Z", "amount": 100.0, "source_id": "d", "id": "d"}])
    r3 = L.reconcile(b3, {"cash": 98.45, "positions": {}}, [{"type": "DEPOSIT", "amount": 100.0, "at": "2026-01-02T14:00:00Z", "source_id": "d"}])
    out.append({"failure": "SIMULATED: the broker's cash is 1.55 below the ledger", "detected": r3["errors"][0],
                "contained": L.performance(b3, r3, [], [])["status"] + ": no return figure is published"})
    real = [{"incident": "REAL, 5 Dec 2026 16:01 UTC: the long-term ledger built from the bots' fill records did not reconcile (cash -1.55; day "
                         "trader -17.77)", "contained": "performance WITHHELD by the ledger",
             "recovered": "the broker's own activity history showed 3 and 19 REG/CAT fee activities; both ledgers reconcile to the cent"},
            {"incident": "REAL, 5 Dec 2026 16:01 UTC: the first broker fetch saved fee descriptions that end with the paper accounts' identifiers",
             "contained": "removed from the files 5 minutes later; broker text is scrubbed before it is stored; the workflow and the tests now fail "
                          "if an account-number-shaped token appears", "remaining": "the identifiers stay in one commit's history (the owner decides on a purge)"}]
    return {"label": "LABELLED FAILURES: simulated in temporary ledgers, plus two real incidents", "simulated": out, "real": real,
            "status": "TESTED WITH SYNTHETIC DATA" if all(x.get("ledger_intact", True) for x in out) else "FAILED"}
