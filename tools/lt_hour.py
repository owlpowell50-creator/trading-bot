"""lt_hour.py - would the monthly CORE rebalance do better or worse at 10:30 New York than at 15:45? Research, never trades.
For each first trading day of a month since 2016: the change in weights times each fund's move from 10:30 to 15:45."""
import json
import statistics as st
import urllib.parse

import run as R
from bot import config, data, strategies as ST
from bot.daytrade_live import Alpaca

cfg = config.load(); s = data.build_series(); strat = R.make_strategy(cfg); api = Alpaca()
sym = {a: v["symbol"] for a, v in cfg["instruments"].items()}
me = ST.MonthEnds(s); rows, prev = [], None
for i in me.me:
    if s.dates[i] < "2015-12-01":
        continue
    try:
        tgt = strat.target(s, me, i)
    except Exception:  # noqa: BLE001
        tgt = None
    if not tgt or i + 1 >= len(s.dates):
        continue
    day = s.dates[i + 1]
    if prev is not None:
        d = {a: tgt.get(a, 0) - prev.get(a, 0) for a in set(tgt) | set(prev) if abs(tgt.get(a, 0) - prev.get(a, 0)) > 1e-6}
        if d:
            q = {"symbols": ",".join(sym[a] for a in d), "timeframe": "5Min", "feed": "sip", "adjustment": "raw", "limit": 10000,
                 "start": f"{day}T13:30:00Z", "end": f"{day}T21:00:00Z"}
            bars = (api.call("GET", "/v2/stocks/bars?" + urllib.parse.urlencode(q), data=True).get("bars") or {})
            from datetime import datetime
            from zoneinfo import ZoneInfo
            diff, miss = 0.0, []
            for a, w in d.items():
                p = {datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ZoneInfo("America/New_York")).strftime("%H:%M"): b["o"]
                     for b in bars.get(sym[a], [])}
                early = next((p[k] for k in ("10:30", "10:35", "10:40", "10:45") if k in p), None)
                late = next((p[k] for k in ("15:45", "15:50", "15:40", "15:35", "15:55") if k in p), None)
                if early and late:
                    diff += w * (late / early - 1)
                else:
                    miss.append(a)
            rows.append((day, diff, sum(abs(x) for x in d.values()) / 2, miss))
    prev = tgt
ok = [r for r in rows if not r[3]]
v = [r[1] * 1e4 for r in ok]
m, sd = st.mean(v), st.stdev(v)
print("REBALANCES", len(rows), "usable", len(ok), "from", ok[0][0], "to", ok[-1][0], "avg turnover", round(st.mean(r[2] for r in ok), 3))
print(f"EARLY MINUS LATE per rebalance: mean {m:+.2f} bp, sd {sd:.1f} bp, t {m / (sd / len(v) ** .5):+.2f}, a year {m * 12:+.0f} bp, worst {min(v):.0f}, best {max(v):.0f}")
print("LAST 30%", round(st.mean(v[int(len(v) * .7):]), 2), "bp; missing", [r for r in rows if r[3]][:5])
