"""Rule approximation of Polaris Greystone's reported book, registered before testing as family QF-POLARIS-1."""
import json, math, os, sys
D, ROOT = sys.argv[1], sys.argv[2]
sys.path.insert(0, ROOT)
os.chdir(ROOT)
from firm import custom, equities, research  # noqa: E402

FAM = {"P1-polaris-style": ("Approximation of Polaris Greystone's 13F book (2016-2023: mostly large-cap dividend and quality "
                             "stocks with about 10% in bond funds): 90% VIG (US dividend growers) and 10% IEF (7-10 year "
                             "Treasuries), rebalanced at the last close of each quarter. 10 bps cost per unit of turnover.")}
reg = equities._register(fid="QF-POLARIS-1", fam=FAM)
print("registered", reg["registered"])
px = equities.fetch_daily(["SPY", "BIL", "VIG", "IEF", "AGG"], start="2016-01-01")
days = sorted(px["SPY"])
ends = equities.month_ends(days)[:-1]
book, spy, sixty, rf, dates, prev, changes = [], [], [], [], [], {}, 0
for i in range(1, len(ends) - 1):
    d, nxt = ends[i], ends[i + 1]
    g = lambda s: px[s][nxt] / px[s][d] - 1  # noqa: E731
    if not prev or d[5:7] in ("03", "06", "09", "12"):
        w = {"VIG": 0.9, "IEF": 0.1}
        turn = sum(abs(w.get(s, 0) - prev.get(s, 0)) for s in set(w) | set(prev))
        changes += 1
    else:
        turn = 0.0
        w = prev
    r = sum(x * g(s) for s, x in w.items())
    book.append(r - equities.COST * turn)
    tot = sum(x * (1 + g(s)) for s, x in w.items())
    prev = {s: x * (1 + g(s)) / tot for s, x in w.items()}
    spy.append(g("SPY")); sixty.append(0.6 * g("SPY") + 0.4 * g("AGG")); rf.append(g("BIL")); dates.append(nxt)
eq = json.load(open("state/firm/equities.json"))
pool = [v["sharpe_ann"] / math.sqrt(12) for b in (eq["results"], eq["sectors"]["results"]) for v in b.values() if "gate" in v]
extra = len(research.FAMILY) + len(equities.FAMILY) + len(equities.SECTOR_FAMILY) + len(custom.FAMILY) + 1
res = equities._score({"P1-polaris-style": book, "SPY": spy, "60/40": sixty}, FAM, rf, dates, extra,
                      {"P1-polaris-style": changes}, {"P1-polaris-style": ["VIG", "IEF"]}, spy, pool)
for k, v in res.items():
    print(k, {x: (round(y, 3) if isinstance(y, float) else y) for x, y in v.items() if x not in ("rule", "holdings_now")})
json.dump(res, open(os.path.join(D, "rule_result.json"), "w"), indent=1)
