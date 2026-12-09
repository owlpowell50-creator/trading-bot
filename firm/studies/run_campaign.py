import json, math, os, sys, urllib.request
ROOT, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, ROOT)
os.chdir(ROOT)
from bot import data  # noqa: E402
from firm import campaign, custom, equities, research  # noqa: E402

eq = json.load(open("state/firm/equities.json"))
pool = [v["sharpe_ann"] / math.sqrt(12) for b in (eq["results"], eq["sectors"]["results"]) for v in b.values() if "gate" in v]
extra = len(research.FAMILY) + len(equities.FAMILY) + len(equities.SECTOR_FAMILY) + len(custom.FAMILY) + 1 + len(campaign.FAMILY)
h = data.load_history()
a = campaign.timing(h)
resA = campaign.score(a["books"], a["spy"], a["rf"], a["dates"], pool, extra)
with urllib.request.urlopen(equities.MEMBERS_URL, timeout=60) as r:
    rows = equities.parse_members(r.read().decode())
cache = os.path.join(OUT, "sp_px.json")
if os.path.exists(cache):
    px = json.load(open(cache))
else:
    syms = set()
    for d, s in rows:
        if d >= "2015-01-01":
            syms |= s
    px = equities.fetch_daily(sorted(syms | {"SPY", "BIL"}), start="2015-01-01")
    json.dump(px, open(cache, "w"))
b = campaign.stocks(px, rows)
resB = campaign.score(b["books"], b["spy"], b["rf"], b["dates"], pool, extra)
json.dump({"A": resA, "B": resB, "nowA": a["now"], "nowB": b["now"]}, open(os.path.join(OUT, "campaign.json"), "w"), indent=1)
for name, res in (("TIMING 2007-", resA), ("STOCKS 2016-", resB)):
    print(name)
    for k, v in res.items():
        print(f"  {k:18s} cagr {v['cagr']:+.1%} sharpe {v['sharpe_ann']:.2f} oos {v['oos_sharpe_ann']:.2f} dd {v['max_drawdown']:.1%} "
              f"beta {v['beta']:.2f} dsr {v.get('deflated_sharpe_family', 0):.3f}/{v.get('deflated_sharpe', 0):.3f} {v.get('gate', '')}")
