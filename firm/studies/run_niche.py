import json, math, os, sys
ROOT, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, ROOT)
os.chdir(ROOT)
from bot import data  # noqa: E402
from firm import campaign, custom, equities, research  # noqa: E402

eq = json.load(open("state/firm/equities.json"))
pool = [v["sharpe_ann"] / math.sqrt(12) for b in (eq["results"], eq["sectors"]["results"]) for v in b.values() if "gate" in v]
extra = (len(research.FAMILY) + len(equities.FAMILY) + len(equities.SECTOR_FAMILY) + len(custom.FAMILY) + 1
         + len(campaign.FAMILY) + len(campaign.NICHE))
h = data.load_history()
n = campaign.niche(h)
res = campaign.score(n["books"], n["spy"], n["rf"], n["dates"], pool, extra, fam=campaign.NICHE)
json.dump({"N": res, "now": n["now"]}, open(os.path.join(OUT, "niche.json"), "w"), indent=1)
for k, v in res.items():
    print(f"  {k:18s} cagr {v['cagr']:+.1%} sharpe {v['sharpe_ann']:.2f} oos {v['oos_sharpe_ann']:.2f} dd {v['max_drawdown']:.1%} "
          f"beta {v['beta']:.2f} dsr {v.get('deflated_sharpe_family', 0):.3f}/{v.get('deflated_sharpe', 0):.3f} {v.get('gate', '')}")
