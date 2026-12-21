import json, os, urllib.request
H = "https://paper-api.alpaca.markets"
P = {"long-term": ("LK", "LS"), "day-trader": ("DK", "DS"), "themes": ("TK", "TS")}
out = {}
for n, (k, s) in P.items():
    def g(p):
        r = urllib.request.Request(H + p, method="GET", headers={"APCA-API-KEY-ID": os.environ[k].strip(), "APCA-API-SECRET-KEY": os.environ[s].strip()})
        return json.loads(urllib.request.urlopen(r, timeout=25).read())
    try:
        a = g("/v2/account")
        out[n] = {"account": {x: a.get(x) for x in ("equity", "last_equity", "cash", "created_at", "status", "long_market_value", "short_market_value")},
                  "positions": [{x: p.get(x) for x in ("symbol", "qty", "side", "market_value", "avg_entry_price", "current_price", "unrealized_pl", "unrealized_plpc", "cost_basis")} for p in g("/v2/positions")],
                  "open_orders": [{x: o.get(x) for x in ("symbol", "side", "qty", "notional", "status")} for o in g("/v2/orders?status=open")],
                  "history": g("/v2/account/portfolio/history?period=3M&timeframe=1D"),
                  "cash_moves": [{x: v.get(x) for x in ("activity_type", "date", "net_amount")} for v in g("/v2/account/activities/JNLC")]}
    except Exception as e:
        out[n] = {"error": f"{type(e).__name__} {getattr(e, 'code', '')}"}
open("/tmp/p.json", "w").write(json.dumps(out))
