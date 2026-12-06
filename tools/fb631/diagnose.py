"""
diagnose.py - Financial Brain 63.1 follow-up (owner's request, 6 Dec 2026): find out why five backtest decisions
crashed, and how far back the daily price history reaches. Read-only: it re-runs the same decisions from the same
cached data and saves the full tracebacks and the history coverage. Nothing in the frozen results is changed.

    python -m tools.fb631.diagnose diagnose | strategy2     (GitHub: needs the SEC and daily-bar caches of the strategy stage)
"""
from __future__ import annotations

import json
import traceback
from datetime import date

from . import backtest2 as BT       # the follow-up copy; backtest.py stays as FB64 pinned it

CRASHED = [("cio-631", "CHDN", "2018-01-31"), ("cio-631", "CHDN", "2018-05-31"), ("cio-631", "CHDN", "2018-06-29"),
           ("cio-630", "CRSP", "2024-02-29"), ("cio-631", "CRSP", "2024-02-29")]


def run() -> int:
    import numpy as np
    from tools.fb63 import quant as Q
    from tools.fb631 import strategy as ST
    L = Q.load()
    F = BT.formations(L)
    U = {m: [j for j, _ in Q.universe_at(L, t)] for t, m, _ in F}
    js = sorted({j for v in U.values() for j in v})
    syms = {j: L["syms"][j] for j in js}
    SEC = BT.load_sec({int(L["cik_of"][j]) for j in js})
    B = BT.load_bars(L, [syms[j] for j in js], {L["syms"][j] for j in L["inactive"]})
    D = B["dates"]
    kpos = {d: i for i, d in enumerate(D)}
    out = {"crashes": [], "history": {}}
    by_sym = {v: j for j, v in syms.items()}
    for v, sym, ds in CRASHED:
        j = by_sym[sym]
        cik = int(L["cik_of"][j])
        sec = SEC.get(cik)
        fu = BT.Fund(sec["cf"], sec["sub"])
        d = date.fromisoformat(ds)
        at = ST.decision_time(d)
        k = kpos[ds]
        bj = B["pos"][sym]
        rows = BT.rows_asof(B, bj, k)
        C = BT.case_for(sym, cik, fu, sec, rows, BT.rows_asof(B, B["pos"]["SPY"], k), d, at, fu.filings_before(at))
        rec = {"version": v, "symbol": sym, "date": ds, "cik": cik, "rows": len(rows),
               "last_rows": [{k2: r[k2] for k2 in ("date", "open", "high", "low", "close", "volume")} for r in rows[-3:]]}
        try:
            r = ST.decide(v, C, quant=None)
            rec["result"] = f"no crash now: {r['final']}"
        except Exception as e:  # noqa: BLE001
            rec["error"] = f"{type(e).__name__}: {e}"
            rec["traceback"] = traceback.format_exc().splitlines()[-14:]
        out["crashes"].append(rec)
        print(json.dumps({k2: rec.get(k2) for k2 in ("version", "symbol", "date", "error")}), flush=True)
    c = B["c"]
    first = []
    for s in B["symbols"]:
        i = np.where(np.isfinite(c[B["pos"][s]]))[0]
        if len(i):
            first.append(D[i[0]])
    first.sort()
    out["history"] = {"calendar_first_session": D[0], "spy_first_bar": D[int(np.where(np.isfinite(c[B["pos"]["SPY"]]))[0][0])],
                      "earliest_first_bar": first[0] if first else None, "median_first_bar": first[len(first) // 2] if first else None,
                      "symbols_with_bars": len(first)}
    for m in ("2016-12", "2017-01", "2017-02", "2017-03"):
        fm = next(x for x in F if x[1] == m)
        k = kpos[fm[2]]
        n = [int(np.isfinite(c[B["pos"][syms[j]], :k + 1]).sum()) for j in U[m] if syms[j] in B["pos"]]
        out["history"][f"sessions_to_{m}"] = {"median": sorted(n)[len(n) // 2] if n else None, "min": min(n) if n else None}
    print(json.dumps(out["history"]), flush=True)
    BT.OUT.mkdir(parents=True, exist_ok=True)
    (BT.OUT / "diagnose.json").write_text(json.dumps(out, indent=1, default=float))
    return 0


def strategy2() -> int:
    """Owner's request of 6 Dec 2026: the backtest again with the open gaps closed, into data/fb631/strategy_v2 (the frozen
    data/fb631/strategy stays as it is): Yahoo history before 2016 for the first formations, crashes recorded as ERROR,
    and version cio-631.1 (tools/fb631/v2.py) beside cio-631. Then: would any of the 32 frozen cases have
    seen a validated edge with these trades?"""
    from tools.fb631 import cohort as CO
    out = CO.DATA / "strategy_v2"
    rc = BT.run(out=out, versions=["cio-631", "cio-631.1"], extend=True)   # cio-630 is in the frozen first run
    compare(out)
    return rc


def compare(out) -> dict:
    import gzip
    from datetime import date as _d
    from tools.fb631 import cohort as CO, strategy as ST
    v1 = json.loads((CO.DATA / "strategy" / "backtest.json").read_text())
    v2 = json.loads((out / "backtest.json").read_text())
    trades = [json.loads(l) for l in gzip.open(out / "trades.jsonl.gz", "rt")]
    P = json.loads(CO.PROTO.read_text())
    row = lambda x: {"approved": x["approved"], "filled": x["filled"], "mean_excess": x["per_trade"]["all"]["excess_vs_spy"].get("mean"),  # noqa: E731
                     "t_by_month": x["by_formation_month"]["all"].get("t"), "first_month": x["edge_at_end"].get("first_month"),
                     "account": x["account_100k"].get("total_return"), "validated_edge_dec_2026": x["edge_at_end"]["validated_edge"]}
    res = {"v1": {v: row(x) for v, x in v1["versions"].items()}, "v2": {v: row(x) for v, x in v2["versions"].items()},
           "errors_v2": v2.get("errors"), "history_backfill": {k: (len(v) if isinstance(v, list) else v) for k, v in (v2.get("history_backfill") or {}).items()},
           "cohort_quant_recheck": [{"date": d, **{v: ST.validated_edge(trades, v, _d.fromisoformat(d))["verdict"][:160] for v in ("cio-631", "cio-631.1")}}
                                    for d in P["decision_dates"]]}
    res["any_cohort_edge"] = any("PASS" in r[v] for r in res["cohort_quant_recheck"] for v in ("cio-631", "cio-631.1"))
    (out / "compare.json").write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps({k: res[k] for k in ("v1", "v2", "any_cohort_edge")}, indent=1, default=float), flush=True)
    return res


if __name__ == "__main__":
    import sys
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    raise SystemExit(run() if cmd == "diagnose" else strategy2() if cmd == "strategy2" else 2)
