"""Replay Polaris Greystone's reported 13F holdings (value weights), each from the day after it was FILED (no look-ahead)
to the next filing, on Alpaca's free adjusted daily closes. Compare with SPY and a 60/40 SPY/AGG mix."""
import bisect, json, math, os, sys

D, ROOT = sys.argv[1], sys.argv[2]
sys.path.insert(0, ROOT)
from firm import equities  # noqa: E402

f = sorted(json.load(open(os.path.join(D, "filings.json"))), key=lambda q: q["filed"])
f = [q for q in f if q["filed"] >= "2016-02-01"]
m = json.load(open(os.path.join(D, "cusip_map.json")))
tick = sorted({v["ticker"].replace("/", ".") for v in m.values() if v.get("ticker")} | {"SPY", "AGG", "BIL"})
cache = os.path.join(D, "px.json")
if os.path.exists(cache):
    px = json.load(open(cache))
else:
    px = equities.fetch_daily(tick, start="2016-01-01")
    json.dump(px, open(cache, "w"))
days = sorted(px["SPY"])
end = "2024-02-14"   # about when the next 13F after the last one (filed 2023-10-11) would have been due
sd = {s: sorted(v) for s, v in px.items()}


def close(s, d):
    j = bisect.bisect_right(sd[s], d) - 1
    return px[s][sd[s][j]] if j >= 0 else None


cov, segs = [], []
for i, q in enumerate(f):
    a = q["filed"]
    b = f[i + 1]["filed"] if i + 1 < len(f) else end
    tot = sum(r["value"] for r in q["rows"] if not r["putcall"])
    w = {}
    for r in q["rows"]:
        if r["putcall"]:
            continue
        t = (m.get(r["cusip"]) or {}).get("ticker")
        t = t.replace("/", ".") if t else None
        if t and t in px and sd[t][0] <= a and close(t, b):
            w[t] = w.get(t, 0) + r["value"]
    got = sum(w.values())
    cov.append(got / tot if tot else 0)
    segs.append((a, b, {t: v / got for t, v in w.items()}))

rets = {"Polaris clone": [], "SPY": [], "60/40 SPY/AGG": []}
dates, rf = [], []
for a, b, w in segs:
    span = [d for d in days if a < d <= b]
    prev = a
    for d in span:
        g = lambda s: (close(s, d) / close(s, prev) - 1) if close(s, prev) else 0.0  # noqa: E731
        rets["Polaris clone"].append(sum(x * g(s) for s, x in w.items()))
        rets["SPY"].append(g("SPY"))
        rets["60/40 SPY/AGG"].append(0.6 * g("SPY") + 0.4 * g("AGG"))
        rf.append(g("BIL"))
        dates.append(d)
        prev = d


def stats(r):
    eq, peak, dd = 1.0, 1.0, 0.0
    for x in r:
        eq *= 1 + x
        peak = max(peak, eq)
        dd = max(dd, 1 - eq / peak)
    yrs = len(r) / 252
    ex = [x - rf[i] for i, x in enumerate(r)]
    m_ = sum(ex) / len(ex)
    sdv = math.sqrt(sum((x - m_) ** 2 for x in ex) / (len(ex) - 1))
    cut = int(len(r) * 0.7)
    ex2 = ex[cut:]
    m2 = sum(ex2) / len(ex2)
    s2 = math.sqrt(sum((x - m2) ** 2 for x in ex2) / (len(ex2) - 1))
    return {"cagr": eq ** (1 / yrs) - 1, "sharpe": m_ / sdv * math.sqrt(252), "oos_sharpe": m2 / s2 * math.sqrt(252),
            "max_dd": dd, "vol": sdv * math.sqrt(252)}


def beta(r, b):
    mr, mb = sum(r) / len(r), sum(b) / len(b)
    cov_ = sum((x - mr) * (y - mb) for x, y in zip(r, b))
    return cov_ / sum((y - mb) ** 2 for y in b)


out = {k: stats(v) for k, v in rets.items()}
out["Polaris clone"]["beta_spy"] = beta(rets["Polaris clone"], rets["SPY"])
print("period", dates[0], dates[-1], "segments", len(segs))
print("coverage of reported value: min %.0f%% median %.0f%%" % (min(cov) * 100, sorted(cov)[len(cov) // 2] * 100))
for k, v in out.items():
    print(k, {x: round(y, 3) for x, y in v.items()})
json.dump({"stats": out, "coverage": cov, "from": dates[0], "to": dates[-1]}, open(os.path.join(D, "clone_result.json"), "w"), indent=1)
