# Temporary, on a side branch only: today's theme picks with the real account and prices READ, and every order kept here.
import tempfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from bot import theme_trader as TT
from bot.lab import learn as LN, swing
from bot.reality.brokers import ReadOnlyAlpaca, PAPER, DATA, scrub
from firm import equities
class Read:
    def __init__(s, k): s.r = ReadOnlyAlpaca("day-trader", env={"APCA_DT_KEY_ID": k[0], "APCA_DT_SECRET_KEY": k[1]}); s.kept = {}; s.px = {}
    def __call__(s, method, path, body=None, host=PAPER):
        if method == "POST":
            p = s.px[body["symbol"]]; q = float(body["qty"]) if "qty" in body else float(body["notional"]) / p
            o = {"id": f"dry{len(s.kept)}", "status": "filled", "filled_qty": str(q), "filled_avg_price": str(p)}
            s.kept[o["id"]] = o; print("KEPT HERE, NOT SENT:", body["side"], body["symbol"], body.get("notional") or body.get("qty")); return o
        if path.startswith("/v2/orders/dry"): return s.kept[path.rsplit("/", 1)[1]]
        assert method == "GET" and body is None
        return s.r.get(host, path)
acc, data = Read(TT.keys()), Read(equities.data_keys())
TT.check_account(acc); print("account check ok; loss pause:", TT.load().get("loss_pause"))
from firm import themes
acc.px = TT.last_closes(data, sorted(themes.ALL)); print(len(acc.px), "prices of", len(themes.ALL))
swing.time.sleep = lambda s: None
today = datetime.now(ZoneInfo("America/New_York")).date().isoformat()
print("month end:", TT.month_end_today(data, today), swing.basket_day(TT.load(), today, False))
with tempfile.TemporaryDirectory() as t:
    L = LN.logs(Path(t))
    r = swing.run(today, acc, data, trade_log=L["swing"], lessons=L["lessons"])
    print(r)
    for x in L["swing"].load(): print(x["data"]["why"], "| risk", x["data"]["risk"], "| expects:", x["data"]["expect"]["text"])
