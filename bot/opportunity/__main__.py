"""
python -m bot.opportunity <command>   - Financial Brain 41.0, the Trading Opportunity Analyst (research only; never trades)

  scan       --universe SPEC --horizon swing|long|day [--max 5] [--min-rr 2] [--min-dollar-volume USD] [--rules a,b]
             [--risk-budget USD] [--allow-short] [--no-record]
             SPEC: index:sp500 (SCAN MARKET) | sector:technology (SCAN SECTOR) | ticker:NVDA (SCAN TICKER)
                   | watchlist:skill-pack (SCAN WATCHLIST) | industry:semiconductors | file:path | ticker:A,B,C
  review     OPP-...                 REVIEW SETUP: the record as proposed, its gate checks and its latest outcome
  evaluate   [--days 90]             EVALUATE PREVIOUS SETUPS from later bars (appends outcome records; never edits a setup)
  universe   refresh | show          the S&P 500 list (refresh runs on GitHub: Wikipedia + SEC cross-check)
  dashboard                          rebuild Company/00 - Trading Opportunity Agent.md from the records
  status                             provider, records, chain, last scan
  demo                               a labelled SYNTHETIC demonstration (demo log, demo notes; never Company/)
  verify                             the record's hash chain
  scheduled                          what the GitHub schedule runs now (pre-open swing + long scans of the S&P 500,
                                     a 10:00-10:45 day scan, an after-close evaluation), from the New York clock
  batch FILE / run "ARGS"            several commands from a JSON file / one command line from the GitHub button

Live data needs the Alpaca data keys, which exist only as GitHub secrets: run scans with Actions -> "Opportunity scan".
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta, timezone

from . import agent as AG
from . import ledger as LG
from . import report as RP


def _provider():
    from .marketdata import AlpacaData, Unavailable
    try:
        return AlpacaData()
    except Unavailable as e:
        print(f"MARKET DATA UNAVAILABLE: {e}. No scan was run and nothing was invented.", file=sys.stderr)
        sys.exit(3)


def cmd_scan(a):
    cfg = {"max_candidates": max(1, min(5, a.max)), "min_rr": a.min_rr, "allow_short": a.allow_short,
           "rules": a.rules.split(",") if a.rules else None}
    if a.min_dollar_volume:
        cfg["min_dollar_volume"] = {h: a.min_dollar_volume for h in ("swing", "long", "day")}
    if a.risk_budget:
        cfg["risk_budget_usd"] = a.risk_budget
    res = AG.scan(a.universe, a.horizon, _provider(), cfg=cfg, record=not a.no_record)
    c = res["counts"]
    print(f"{res['scan_id']}  {res['universe']['spec']} ({c['screened']}) {res['horizon']}: setups {c['setups_found']}, rejected {c['rejected']}, "
          f"candidates {c['candidates']}, qualified {c['qualified']}  ->  {res['decision']}")
    for f in res["reported"]:
        s, g = f["setup"], f["gate"]
        print(f"  {s['symbol']:6s} {s['setup_type']:22s} {s['direction']:5s} entry {s['entry']['price']:.2f} stop {s['stop']['price']:.2f} "
              f"T1 {s['target1']['price']:.2f} R:R {g['reward_risk_after_costs']:.2f}  {g['status']}  score {f['score']:.0f}")
    print("note:", res.get("note"))
    return 0


def cmd_review(a):
    L = LG.log(a.demo)
    r = L.get(a.id)
    if not r or r["kind"] != "setup":
        print(f"no setup {a.id}"); return 1
    print(json.dumps({"setup": r["data"]["setup"], "decision": r["data"]["decision"], "recorded_at": r["recorded_at"], "hash": r["hash"],
                      "gate": [f"{c['status']:4s} {c['check']}: {c['detail']}" for c in r["data"]["gate"]["checks"]],
                      "outcomes": [o["data"] for o in L.by_ref(a.id) if o["kind"] == "outcome"],
                      "amendments": [o["data"] for o in L.by_ref(a.id) if o["kind"] == "amendment"]}, indent=1, default=str))
    return 0


def evaluate_all(provider, L, now=None, days=90, log=print):
    now = now or datetime.now(timezone.utc)
    sets = LG.setups(L)
    last = LG.outcomes(L)
    todo = [r for r in sets.values() if r["id"] not in last or last[r["id"]]["data"]["status"] in ("PENDING", "OPEN")]
    todo = [r for r in todo if r["data"]["setup"]["as_of"][:10] >= (now.date() - timedelta(days=days)).isoformat()]
    if not todo:
        log("nothing to evaluate"); return []
    syms = sorted({r["data"]["setup"]["symbol"] for r in todo})
    first = min(r["data"]["setup"]["as_of"][:10] for r in todo)
    daily = provider.daily_bars(syms, first, now)
    out = []
    for r in todo:
        s = r["data"]["setup"]
        cb = r["data"]["gate"]["cost_bp_round_trip"]
        if s["horizon"] == "day":
            day = date.fromisoformat(s["as_of"][:10])
            if day >= now.date() and now.astimezone(AG.NY).strftime("%H:%M") < "16:00":
                continue
            ib = provider.intraday_bars([s["symbol"]], day, now).get(s["symbol"], [])
            o = LG.evaluate_day(s, ib, cb)
        else:
            later = [b for b in daily.get(s["symbol"], []) if b["d"] > s["as_of"]]
            o = LG.evaluate(s, later, cb)
        prev = last.get(r["id"])
        if prev and prev["data"]["status"] == o["status"] and prev["data"].get("net_r") == o.get("net_r"):
            continue
        n = len([x for x in L.by_ref(r["id"]) if x["kind"] == "outcome"]) + 1
        rec, _ = L.append("outcome", f"{r['id']}~O{n}", o, f"bot/opportunity evaluate ({provider.label})", ref=r["id"])
        out.append(rec)
        log(f"{r['id']}: {o['status']}" + (f" {o['net_r']:+.2f}R" if o.get("net_r") is not None else ""))
    return out


def cmd_evaluate(a):
    L = LG.log(a.demo)
    evaluate_all(_provider(), L, days=a.days)
    RP.write_dashboard(demo=a.demo)
    return 0


def cmd_universe(a):
    from . import universe as UV
    if a.action == "refresh":
        from . import fundamentals as FU
        sec = FU.load()
        if not sec:
            print("SEC warehouse file missing (data/sec_fundamentals.jsonl.gz): fetch the sec-data branch first"); return 2
        doc = UV.refresh_sp500(sec)
        print(f"S&P 500: {doc['count']} members, {doc['sec_matches']} matched to the SEC ticker->CIK map, from {doc['source']} at {doc['retrieved']}")
        bad = [m for m in doc["members"] if m["sec_check"] != "match"]
        for m in bad[:20]:
            print("  check:", m["symbol"], m["name"], m["sec_check"])
        return 0
    doc = json.loads(UV.SP500.read_text()) if UV.SP500.exists() else None
    print(json.dumps({k: doc[k] for k in ("source", "retrieved", "count", "sec_matches", "limitations")} if doc else {"sp500": "not built"}, indent=1))
    print("watchlists:", {k: len(v) for k, v in UV.watchlists().items()})
    return 0


def cmd_status(a):
    from .marketdata import AlpacaData, Unavailable
    try:
        AlpacaData(); prov = "Alpaca keys present"
    except Unavailable as e:
        prov = f"UNAVAILABLE here: {e}"
    L = LG.log(False)
    ok, probs = L.verify() if L.path.exists() else (True, [])
    scans = [r for r in L.load() if r["kind"] == "scan"]
    print(json.dumps({"version": AG.VERSION, "market_data": prov, "records": len(L.load()), "chain_intact": ok,
                      "scans": len(scans), "last_scan": scans[-1]["data"]["time"] if scans else None,
                      "setups": len(LG.setups(L)), "outcomes": len(LG.outcomes(L)), "language_model": "none configured"}, indent=1))
    return 0


def cmd_demo(a):
    from . import synthetic as SY
    from .marketdata import OfflineData
    syms = ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF", "GGG", "HHH"]
    prov = OfflineData(SY.daily(syms, end="2026-12-04", seed=11), SY.assets(syms), label="SYNTHETIC", name="synthetic random walks (bot/opportunity/synthetic.py)")
    now = datetime(2026, 12, 5, 13, 0, tzinfo=timezone.utc)
    res = AG.scan("ticker:" + ",".join(syms), "swing", prov, now=now, cfg={"min_rr": 1.5}, sec={}, demo=True)
    print(f"DEMONSTRATION on SYNTHETIC data: {res['decision']}; note {res['note']}")
    return 0


def cmd_verify(a):
    L = LG.log(a.demo)
    ok, probs = L.verify()
    print(f"{L.path.name}: {len(L.load())} records, chain {'intact' if ok else 'BROKEN'}" + (f": {probs[:3]}" if probs else ""))
    return 0 if ok else 1


def cmd_scheduled(a, now=None):
    """What a scheduled run does, decided from the New York clock and the NYSE calendar (DST-safe: GitHub fires two
    cron lines per slot and only the one in the right New York hour does anything)."""
    from .marketdata import NY
    now = now or datetime.now(timezone.utc)
    ny = now.astimezone(NY)
    scan = AG._scan_mod()
    if not scan.trading_day(ny.date())[0]:
        print(f"skip: {ny:%a %Y-%m-%d} is not a trading day"); return 0
    hm = ny.strftime("%H:%M")
    if "08:00" <= hm < "09:30":
        plan = [["universe", "refresh"]] if _universe_stale() else []
        plan += [["scan", "--universe", "index:sp500", "--horizon", "swing"], ["scan", "--universe", "index:sp500", "--horizon", "long"]]
    elif "10:00" <= hm < "10:45":
        plan = [["scan", "--universe", "watchlist:day-kernels", "--horizon", "day"]]
    elif "16:15" <= hm < "20:00":
        plan = [["evaluate"]]
    else:
        print(f"skip: {hm} New York is outside every slot"); return 0
    rc = 0
    for args in plan:
        print("$ python -m bot.opportunity " + " ".join(args), flush=True)
        rc = max(rc, main(args))
    return rc


def _universe_stale(days=7):
    from . import universe as UV
    if not UV.SP500.exists():
        return True
    got = json.loads(UV.SP500.read_text()).get("retrieved", "")[:10]
    return not got or (date.today() - date.fromisoformat(got)).days >= days


def cmd_history(a):
    """Historical base rates of the swing rules (pre-registered protocol first; see history.py)."""
    from . import history as H
    L = LG.log(False)
    prot = L.get(H.PROTOCOL_ID)
    if prot is None:
        rec, _ = H.register(L)
        print(f"protocol {H.PROTOCOL_ID} recorded at {rec['recorded_at']} (before any replay)")
        if a.register_only:
            return 0
    elif a.register_only:
        print(f"protocol already recorded at {prot['recorded_at']}"); return 0
    from . import universe as UV
    syms = [m["symbol"] for m in UV.resolve(a.universe)["members"]]
    prov = _provider()
    daily = prov.daily_bars(syms, "2015-01-01", datetime.now(timezone.utc))
    rows = H.replay(daily, AG.defaults())
    summ = H.summarize(rows)
    doc = H.write(summ, {"universe": a.universe, "symbols_with_bars": len(daily), "provider": prov.name})
    L.append("history_result", f"OPP-HISTORY-RESULT-{doc['generated'][:10]}", {"rules": summ, "universe": a.universe, "symbols": len(daily)},
             "bot/opportunity history", ref=H.PROTOCOL_ID)
    for k, v in summ.items():
        print(k, json.dumps(v))
    return 0


def cmd_batch(a):
    """Run the commands listed in a JSON file: {"commands": [["scan", "--universe", ...], ...]}."""
    rc = 0
    for args in json.loads(open(a.file).read())["commands"]:
        print("$ python -m bot.opportunity " + " ".join(args), flush=True)
        rc = max(rc, main(args))
    return rc


def cmd_run(a):
    """One command line given as a single string (the GitHub button), split safely - never passed to a shell."""
    import shlex
    args = shlex.split(a.args)
    if not args or args[0] not in ("scan", "review", "evaluate", "universe", "dashboard", "status", "verify", "history"):
        print(f"refused: '{a.args}' is not an agent command"); return 2
    return main(args)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m bot.opportunity", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan")
    s.add_argument("--universe", required=True)
    s.add_argument("--horizon", choices=["swing", "long", "day"], default="swing")
    s.add_argument("--max", type=int, default=5)
    s.add_argument("--min-rr", type=float, default=2.0)
    s.add_argument("--min-dollar-volume", type=float)
    s.add_argument("--risk-budget", type=float)
    s.add_argument("--rules")
    s.add_argument("--allow-short", action="store_true")
    s.add_argument("--no-record", action="store_true")
    r = sub.add_parser("review")
    r.add_argument("id")
    r.add_argument("--demo", action="store_true")
    e = sub.add_parser("evaluate")
    e.add_argument("--days", type=int, default=90)
    e.add_argument("--demo", action="store_true")
    u = sub.add_parser("universe")
    u.add_argument("action", choices=["refresh", "show"])
    sub.add_parser("dashboard")
    sub.add_parser("status")
    sub.add_parser("demo")
    v = sub.add_parser("verify")
    v.add_argument("--demo", action="store_true")
    hi = sub.add_parser("history")
    hi.add_argument("--universe", default="index:sp500")
    hi.add_argument("--register-only", action="store_true")
    sub.add_parser("scheduled")
    b = sub.add_parser("batch")
    b.add_argument("file")
    rr = sub.add_parser("run")
    rr.add_argument("args")
    a = ap.parse_args(argv)
    fn = {"scan": cmd_scan, "review": cmd_review, "evaluate": cmd_evaluate, "universe": cmd_universe, "status": cmd_status,
          "demo": cmd_demo, "verify": cmd_verify, "scheduled": cmd_scheduled, "history": cmd_history, "batch": cmd_batch, "run": cmd_run, "dashboard": lambda a: (print(RP.write_dashboard()), 0)[1]}[a.cmd]
    return fn(a)


if __name__ == "__main__":
    sys.exit(main())
