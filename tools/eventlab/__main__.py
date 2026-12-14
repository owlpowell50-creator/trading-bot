"""python -m tools.eventlab selftest | calibrate | demo | compare STRATEGY [--start D] [--end D] | study EVENTS.csv PRICES.csv
[--market SPY] [--model market] [--out PATH]"""
from __future__ import annotations

import argparse
import json
import sys


def _selftest() -> int:
    """A synthetic run through every part: engine, audit, event study. No repository data needed."""
    import random
    from . import audit, engine, study
    rng = random.Random(1)
    days = [f"2020-{m:02d}-{d:02d}" for m in range(1, 13) for d in range(1, 29) if (m * 31 + d) % 7 not in (0, 6)]
    bars, p = {"AAA": {}, "MKT": {}}, {"AAA": 100.0, "MKT": 100.0}
    for d in days:
        for s in bars:
            o = p[s] * (1 + rng.gauss(0, 0.004))
            c = o * (1 + rng.gauss(0, 0.01))
            bars[s][d] = {"open": o, "high": max(o, c) * 1.003, "low": min(o, c) * 0.997, "close": c, "volume": 1e6}
            p[s] = c

    class MA:
        def on_close(self, ctx):
            h = ctx.data.history("AAA", "close", 20)
            if len(h) == 20:
                ctx.target_weights({"AAA": 0.5 if h[-1] > sum(h) / 20 else 0.0}, "MOO")

    res = engine.run(MA(), bars)
    a = audit.lookahead(lambda b, s: MA(), bars, n=6)
    ev = [{"id": f"e{i}", "symbol": "AAA", "date": days[60 + i * 30]} for i in range(5)]
    st = study.run(ev, {s: {d: b["close"] for d, b in ser.items()} for s, ser in bars.items()}, market="MKT",
                   estimation=(-50, -6), window=(-5, 5), min_estimation=30)
    ok = res["events_processed"] > 0 and a["ok"] and len(st["events"]) == 5
    print(json.dumps({"engine_fills": len(res["fills"]), "events_processed": res["events_processed"],
                      "audit_ok": a["ok"], "audit_checked": a["checked"], "study_events": len(st["events"]),
                      "ok": ok}, indent=1))
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m tools.eventlab")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("selftest")
    sub.add_parser("calibrate")
    sub.add_parser("demo")
    c = sub.add_parser("compare")
    c.add_argument("strategy")
    c.add_argument("--start")
    c.add_argument("--end")
    s = sub.add_parser("study")
    s.add_argument("events")
    s.add_argument("prices", help="CSV with symbol,date,close (or adjclose)")
    s.add_argument("--market", default="SPY")
    s.add_argument("--model", default="market")
    s.add_argument("--out")
    a = ap.parse_args(argv)
    if a.cmd == "selftest":
        return _selftest()
    if a.cmd == "calibrate":
        from . import calibrate
        print(json.dumps(calibrate.report(), indent=1))
        return 0
    if a.cmd == "demo":
        from . import demo
        r = demo.main()
        e = r["earnings"]
        print(json.dumps({"earnings": e.get("tests") if e.get("available") else e,
                          "loop_execution": {k: {kk: (vv.get("cagr"), vv.get("sharpe")) for kk, vv in v.items() if isinstance(vv, dict) and "cagr" in vv}
                                             for k, v in r["loop_execution"].items()}}, indent=1, default=str))
        print(f"written: {demo.OUT.relative_to(demo.ROOT)}")
        return 0
    if a.cmd == "compare":
        from . import adapter
        print(json.dumps(adapter.compare(a.strategy, start=a.start, end=a.end), indent=1, default=str))
        return 0
    if a.cmd == "study":
        import csv
        from . import study
        px = {}
        with open(a.prices) as f:
            for r in csv.DictReader(f):
                v = r.get("adjclose") or r.get("close")
                try:
                    px.setdefault(r["symbol"], {})[r["date"]] = float(v)
                except (TypeError, ValueError):
                    continue
        res = study.run(study.events_csv(a.events), px, market=a.market, model=a.model)
        if a.out:
            study.write(res, a.out)
        print(json.dumps({"tests": res["tests"], "excluded": len(res["excluded"]), "clusters": res["clusters"]},
                         indent=1, default=str))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
