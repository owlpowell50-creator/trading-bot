"""rehearse_daily.py - tomorrow's long-term run from end to end, with no way to place an order. Temporary, branch only.
Every request that is not a GET is answered here instead of being sent, and the network layer refuses it as well."""
import json
import sys
import urllib.request

real = urllib.request.urlopen


def only_get(req, *a, **k):
    m = req.get_method() if hasattr(req, "get_method") else "GET"
    url = req.full_url if hasattr(req, "full_url") else str(req)
    if m != "GET" and "alpaca" in url:
        raise SystemExit(f"refused: {m} to Alpaca")
    return real(req, *a, **k)


urllib.request.urlopen = only_get
from bot.broker import AlpacaBroker  # noqa: E402

http, sent = AlpacaBroker._http, []


def fake(self, method, path, body=None):
    if method != "GET":
        sent.append(body)
        print("REHEARSED, not sent:", json.dumps(body))
        return {"id": f"rehearsal-{len(sent)}"}
    if path == "/v2/clock":
        return {"is_open": True}
    if path.startswith("/v2/orders/rehearsal-"):
        return {"status": "filled", "filled_qty": "1", "filled_avg_price": "1"}
    return http(self, method, path, body)


AlpacaBroker._http = fake
import run  # noqa: E402

sys.argv = ["run.py", "daily"]
code = run.main()
d = json.load(open("state/last_run.json"))
print("EXIT", code, "| STATUS", d["date"], d["status"], "|", d["headline"], "| data through", d.get("data_through"))
print("PROBLEMS", d["problems"], "| NOTES", d["risk_notes"], "| TARGET", {k: round(v, 3) for k, v in d["weights_target"].items()})
import csv  # noqa: E402
from bot.reality import brokers as BR  # noqa: E402
api = BR.ReadOnlyAlpaca("long-term")
r = api.get(BR.DATA, "/v1/corporate-actions", {"symbols": "VOO,SPY,IEFA,EFA,IEF,TLT,VNQ,GLDM,GLD,PDBC,DBC,SGOV,BIL", "types": "cash_dividend", "start": "2026-12-01", "end": "2026-12-31", "limit": 1000})
px = {}
for f in ("data/history.csv", "data/risk42_extra.csv"):
    for x in csv.DictReader(open(f)):
        px.setdefault(x["symbol"], {})[x["date"]] = (float(x["close"]), float(x["adjclose"]))
for a in (r.get("corporate_actions") or {}).get("cash_dividends", []):
    d = px.get(a["symbol"], {}); prev = max((x for x in d if x < a["ex_date"]), default=None)
    print("PAYOUT", a["symbol"], a["ex_date"], a["rate"], "no own price file" if not prev else f"adjusted by {1 - d[prev][1] / d[prev][0]:.4f}, expected {a['rate'] / d[prev][0]:.4f}" if a["ex_date"] in d else "not reached yet")
