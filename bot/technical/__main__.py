"""
python -m bot.technical <command>  - Financial Brain 45.0, the Technical Market Analyst (research only; never trades)

  analyze TICKER [--held] [--hypothetical]     ANALYZE TICKER on daily and weekly charts (--hypothetical: as if held, for HOLD/SELL)
  scan SPEC [--mode MODE] [--record changes]   SCAN WATCHLIST / SCAN PORTFOLIO / a sector, industry or the S&P 500
        SPEC: ticker:A,B | watchlist:skill-pack | portfolio | sector:technology | industry:semiconductors | index:sp500
        MODE: all | bullish-alignment | bearish-alignment | support-tests | resistance-breakouts | momentum-reversals
              | approaching-resistance | improving-momentum
  evaluate [--days 120]                        EVALUATE PREVIOUS SIGNALS (observation records; a signal is never rewritten)
  history [--universe SPEC] [--register-only]  point-in-time replay of the signal rules (protocol recorded first)
  dashboard | status | verify | demo           GENERATE the Command Center / status / hash chain / labelled synthetic demonstration
  run "ARGS" | batch FILE | scheduled          the GitHub button / a list of commands / what the schedule runs now
Live data needs the Alpaca data keys (GitHub secrets only): Actions -> "Technical analysis".
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta, timezone

from . import agent as AG
from . import memory as M
from . import report as RP


def _provider():
    from ..opportunity.marketdata import AlpacaData, Unavailable
    try:
        return AlpacaData()
    except Unavailable as e:
        print(f"MARKET DATA UNAVAILABLE: {e}. Nothing was analysed and nothing was invented.", file=sys.stderr)
        sys.exit(3)


def _print(out):
    for r in out["results"]:
        lv = ((r.get("signal") or {}).get("levels") or {}) if r["assessment"].startswith("BUY") else {}
        st = lv.get("setup")
        print(f"{r['symbol']:6s} {r['assessment']:34s} {((r.get('signal') or {}).get('alignment') or r.get('reason') or '')[:46]:46s}"
              + (f" entry {st['entry']['price']:.2f} stop {st['stop']['price']:.2f} T1 {st['target1']['price']:.2f} R:R {lv['reward_risk_after_costs']}" if st else ""))
    print(f"{len(out['results'])} result(s); notes: {len(out.get('notes', []))}; log {out.get('log')}")


def cmd_analyze(a):
    out = AG.run("ticker:" + a.ticker, _provider(), held_override=True if a.held else None, hypothetical=a.hypothetical)
    _print(out)
    return 0


def cmd_scan(a):
    out = AG.run(a.spec, _provider(), mode=a.mode, record={"all": True, "changes": "changes", "none": False}[a.record])
    _print(out)
    return 0


def evaluate_all(provider, L, now=None, days=120, log=print):
    now = now or datetime.now(timezone.utc)
    an = [r for r in L.load() if r["kind"] == "analysis"]
    last = {}
    for r in L.load():
        if r["kind"] == "observation":
            last[r["ref"]] = r
    todo = [r for r in an if not (r["id"] in last and last[r["id"]]["data"].get("complete"))
            and r["data"]["as_of"] >= (now.date() - timedelta(days=days)).isoformat()]
    if not todo:
        log("nothing to evaluate"); return []
    syms = sorted({r["data"]["symbol"] for r in todo})
    daily = provider.daily_bars(syms, min(r["data"]["as_of"] for r in todo), now)
    out = []
    for r in todo:
        later = [b for b in daily.get(r["data"]["symbol"], []) if b["d"] > r["data"]["as_of"]]
        if not later:                                      # nothing has happened yet: no observation to record
            continue
        o = M.observe(r["data"], later)
        prev = last.get(r["id"])
        if prev and prev["data"].get("forward") == o["forward"] and prev["data"]["kind"] == o["kind"]:
            continue
        n = len([x for x in L.by_ref(r["id"]) if x["kind"] == "observation"]) + 1
        rec, _ = L.append("observation", f"{r['id']}~O{n}", o, f"bot/technical evaluate ({provider.label})", ref=r["id"])
        out.append(rec)
        log(f"{r['id']}: {o['kind']} {o['forward']}")
    return out


def cmd_evaluate(a):
    evaluate_all(_provider(), M.log(False), days=a.days)
    RP.write_dashboard()
    return 0


def cmd_history(a):
    from . import history as H
    return H.main(a)


def cmd_status(a):
    from ..opportunity.marketdata import AlpacaData, Unavailable
    try:
        AlpacaData(); prov = "Alpaca keys present"
    except Unavailable as e:
        prov = f"UNAVAILABLE here: {e}"
    L = M.log(False)
    ok, _ = L.verify() if L.path.exists() else (True, [])
    an = [r for r in L.load() if r["kind"] == "analysis"]
    print(json.dumps({"version": AG.VERSION, "market_data": prov, "records": len(L.load()), "chain_intact": ok, "analyses": len(an),
                      "last": an[-1]["data"]["time"] if an else None, "language_model": "none configured"}, indent=1))
    return 0


def cmd_verify(a):
    L = M.log(a.demo)
    ok, probs = L.verify()
    print(f"{L.path.name}: {len(L.load())} records, chain {'intact' if ok else 'BROKEN'}" + (f": {probs[:3]}" if probs else ""))
    return 0 if ok else 1


def cmd_demo(a):
    """All four assessments on labelled SYNTHETIC series: an uptrend ending on a pullback that held (BUY), a random walk
    (NO TRADE), a downtrend (NO TRADE when not held; SELL / REDUCE when held) and the uptrend held (HOLD)."""
    from ..opportunity import synthetic as SY
    from ..opportunity.marketdata import OfflineData
    from . import synthetic as TS
    syms = ["TRND", "DOWN", "FLAT"]
    d = {"TRND": TS.uptrend_with_pullback(n=685), "DOWN": TS.downtrend(n=380), "FLAT": SY.daily(["FLAT"], end="2026-12-04", n=700, seed=3, drift={"FLAT": 0.0})["FLAT"]}
    prov = OfflineData(d, SY.assets(syms), label="SYNTHETIC", name="synthetic series (bot/technical/synthetic.py)")
    now = datetime(2026, 12, 5, 13, 0, tzinfo=timezone.utc)
    print("-- not held (a BUY CANDIDATE or NO TRADE; bearish views on unheld stocks are NO TRADE: no short orders)")
    _print(AG.run("ticker:" + ",".join(syms), prov, now=now, sec={}, demo=True))
    print("-- as if held (HOLD or SELL / REDUCE)")
    _print(AG.run("ticker:DOWN,TRND", prov, now=now, sec={}, demo=True, hypothetical=True))
    print("DEMONSTRATION on SYNTHETIC data; notes in state/technical/demo/")
    return 0


def cmd_scheduled(a, now=None):
    from ..opportunity.marketdata import NY
    from ..opportunity import agent as OA
    now = now or datetime.now(timezone.utc)
    ny = now.astimezone(NY)
    if not OA._scan_mod().trading_day(ny.date())[0]:
        print(f"skip: {ny:%a %Y-%m-%d} is not a trading day"); return 0
    hm = ny.strftime("%H:%M")
    if not ("16:30" <= hm < "20:00"):
        print(f"skip: {hm} New York is outside the after-close slot"); return 0
    rc = 0
    for args in (["evaluate"], ["scan", "portfolio", "--record", "changes"], ["scan", "watchlist:skill-pack", "--record", "changes"],
                 ["scan", "watchlist:liquid-etfs", "--record", "changes"]):
        print("$ python -m bot.technical " + " ".join(args), flush=True)
        rc = max(rc, main(args))
    return rc


def cmd_batch(a):
    rc = 0
    for args in json.loads(open(a.file).read())["commands"]:
        print("$ python -m bot.technical " + " ".join(args), flush=True)
        rc = max(rc, main(args))
    return rc


def cmd_run(a):
    import shlex
    args = shlex.split(a.args)
    if not args or args[0] not in ("analyze", "scan", "evaluate", "history", "dashboard", "status", "verify"):
        print(f"refused: '{a.args}' is not an agent command"); return 2
    return main(args)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m bot.technical", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    an = sub.add_parser("analyze"); an.add_argument("ticker"); an.add_argument("--held", action="store_true"); an.add_argument("--hypothetical", action="store_true")
    sc = sub.add_parser("scan"); sc.add_argument("spec"); sc.add_argument("--mode", default="all", choices=sorted(AG.FILTERS))
    sc.add_argument("--record", default="all", choices=["all", "changes", "none"])
    ev = sub.add_parser("evaluate"); ev.add_argument("--days", type=int, default=120)
    hi = sub.add_parser("history"); hi.add_argument("--universe", default="index:sp500"); hi.add_argument("--register-only", action="store_true")
    sub.add_parser("dashboard"); sub.add_parser("status"); sub.add_parser("demo"); sub.add_parser("scheduled")
    v = sub.add_parser("verify"); v.add_argument("--demo", action="store_true")
    b = sub.add_parser("batch"); b.add_argument("file")
    rr = sub.add_parser("run"); rr.add_argument("args")
    a = ap.parse_args(argv)
    fn = {"analyze": cmd_analyze, "scan": cmd_scan, "evaluate": cmd_evaluate, "history": cmd_history, "status": cmd_status, "verify": cmd_verify,
          "demo": cmd_demo, "scheduled": cmd_scheduled, "batch": cmd_batch, "run": cmd_run,
          "dashboard": lambda a: (print(RP.write_dashboard()), 0)[1]}[a.cmd]
    return fn(a)


if __name__ == "__main__":
    sys.exit(main())
