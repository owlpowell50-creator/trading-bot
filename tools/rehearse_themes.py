"""Temporary, branch only: what the theme baskets would do on 31 Dec with today's holdings. Cannot send an order."""
import json, tempfile
from pathlib import Path
from bot import theme_trader as t

real = t.Client(*t.keys())
t.check_account(real)
sent = []

def api(method, path, body=None, host=t.PAPER):
    if method != "GET":
        assert path == "/v2/orders"
        sent.append(body)
        return {"id": "none"}
    if path.startswith("/v2/calendar"):
        return [{"date": DAY}]                      # pretend DAY is the month's last session
    return real("GET", path, host=host)

d = Path(tempfile.mkdtemp())
(d / "s.json").write_text(t.STATE.read_text())
t.STATE, t.NOTE = d / "s.json", d / "n.md"
print("real check, today is a month end:", t.month_end_today(real, "2026-12-22"), "| 31 Dec:", t.month_end_today(real, "2026-12-31"))
DAY = "2026-12-23"                                  # not the month's end
t.month_end_today_real = t.month_end_today
t.month_end_today = lambda a, day: False
row = t.run("2026-12-22", http=api)
print("ordinary day: rebalanced", row["rebalanced"], "orders", len(sent))
t.month_end_today = lambda a, day: True
DAY = "2026-12-31"
row = t.run("2026-12-31", http=api)
eq = row["account"]["equity"]
print("month end: orders", len(sent))
for o in sent:
    print(f"  {o['side']:4} {o['symbol']:6} {float(o['notional']) / eq:.1%} of the account  {o['client_order_id']}")
print("names held:", len(real("GET", "/v2/positions")), "open orders:", len(real("GET", "/v2/orders?status=open")))
