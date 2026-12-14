import json, math, os, sys
ROOT, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, ROOT)
os.chdir(ROOT)
from firm import equities, themes  # noqa: E402

eq = json.load(open("state/firm/equities.json"))
pool = [v["sharpe_ann"] / math.sqrt(12) for b in (eq["results"], eq["sectors"]["results"]) for v in b.values() if "gate" in v]
px = equities.fetch_daily(themes.ALL + ["SPY", "BIL"], start="2016-01-01")
print("no data for:", sorted(set(themes.ALL) - set(px)))
print("first bar:", {s: sorted(px[s])[0] for s in ("SPCX", "FLY", "CRWV", "GEV", "TLN") if s in px})
res = themes.run(px, register=True, pool_srs=pool)
json.dump(res, open(os.path.join(OUT, "themes.json"), "w"), indent=1)
for k, v in res["results"].items():
    def pfrom(y):
        return v.get("cagr")
    print(f"  {k:22s} cagr {v['cagr']:+.1%} sharpe {v['sharpe_ann']:.2f} oos {v['oos_sharpe_ann']:.2f} dd {v['max_drawdown']:.1%} "
          f"corrSPY {v['corr_spy']:.2f} dsr {v.get('deflated_sharpe_family', 0):.3f}/{v.get('deflated_sharpe', 0):.3f} {v.get('gate', '')}")
