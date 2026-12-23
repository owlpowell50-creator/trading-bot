"""The learning lab (bot/lab). SYNTHETIC prices and accounts only, in temporary folders; no network, no orders."""
import json
import random
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from bot import approval_list as AL
from bot import daytrade_live as dl
from bot import lab
from bot import offswitch as OFF
from bot.lab import day as D
from bot.lab import ideas as I
from bot.lab import learn as LN
from bot.lab import note, rehearse, swing
from bot.learn.core import Log
from bot.skill_trader import WATCH

DAY = date(2031, 3, 4)              # a Tuesday; SYNTHETIC
REPO = Path(__file__).resolve().parent.parent


def iso(d, hm):
    return dl.at(d, hm).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def hms(a="09:30", z="15:55"):
    m, e = int(a[:2]) * 60 + int(a[3:]), int(z[:2]) * 60 + int(z[3:])
    while m <= e:
        yield f"{m // 60:02d}:{m % 60:02d}"
        m += 5


def day_bars(sym, d, start=100.0, vol=0.002, drift=0.0):
    rnd, px, out = random.Random(f"{sym}{d}"), start, []
    for hm in hms():
        o = px
        px *= 1 + rnd.gauss(drift, vol)
        out.append({"t": iso(d, hm), "hm": hm, "o": round(o, 2), "h": round(max(o, px) * 1.0005, 2), "l": round(min(o, px) * 0.9995, 2), "c": round(px, 2), "v": 1000})
    return out


def daily_bars(sym, last, n=40):
    rnd, px, out, d = random.Random(sym), 100.0, [], last - timedelta(days=60)
    while d < last:
        if d.weekday() < 5:
            o = px
            px *= 1 + rnd.gauss(0, 0.012)
            out.append({"t": f"{d}T05:00:00Z", "o": o, "h": max(o, px) * 1.005, "l": min(o, px) * 0.995, "c": px})
        d += timedelta(days=1)
    return out


SYMS = ["SPY", "QQQ"] + WATCH
DAILY = {s: daily_bars(s, DAY) for s in SYMS}
BARS = {s: day_bars(s, DAY, DAILY[s][-1]["c"] * (1 + random.Random(s).choice([-0.015, 0, 0.015]))) for s in SYMS}


def trade(idea, r, day="2031-01-02", **tags):
    return {"idea": idea, "r": r, "pnl": r * 50, "tags": tags, "date": day, "id": "x"}


class Broker:
    """A paper broker on the synthetic day: brackets fill at the signal price, stops and targets fill inside the bars."""

    def __init__(self, hm="09:59"):
        self.t, self.orders, self.fills, self.asked = dl.at(DAY, hm), [], [], []

    now = lambda self: self.t  # noqa: E731

    def sleep(self, s):
        self.t += timedelta(seconds=s)

    def _px(self, s):
        done = [b for b in BARS[s] if dl.at(DAY, b["hm"]) + timedelta(minutes=5) <= self.t]
        return done[-1]["c"] if done else BARS[s][0]["o"]

    def _fill(self, oid, s, side, q, px):
        self.fills.append({"id": f"{len(self.fills):05d}", "order_id": oid, "symbol": s, "side": side, "qty": str(q), "price": str(px),
                           "transaction_time": self.t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})

    def positions(self):
        q = {}
        for f in self.fills:
            q[f["symbol"]] = q.get(f["symbol"], 0) + float(f["qty"]) * (1 if f["side"] == "buy" else -1)
        return {s: v for s, v in q.items() if abs(v) > 1e-9}

    def __call__(self, method, path, body=None):
        self.asked.append((method, path.split("?")[0]))
        if path == "/v2/clock":
            return {"is_open": True, "next_open": iso(DAY + timedelta(days=1), "09:30"), "next_close": iso(DAY, "16:00")}
        if path == "/v2/account":
            return {"equity": "98281", "last_equity": "98281"}
        if path.startswith("/v2/positions") and method == "DELETE":
            for s, q in self.positions().items():
                self._fill("flat", s, "sell" if q > 0 else "buy", abs(q), self._px(s))
            return []
        if path == "/v2/positions":
            return [{"symbol": s, "qty": str(q), "current_price": str(self._px(s))} for s, q in self.positions().items()]
        if path.startswith("/v2/orders") and method == "POST":
            o = {"id": f"o{len(self.orders)}", "client_order_id": body["client_order_id"], "symbol": body["symbol"], "body": body, "type": "market", "status": "filled",
                 "submitted_at": self.t.astimezone(timezone.utc).isoformat(), "legs": [{"id": "s", "symbol": body["symbol"], "type": "stop", "stop_price": body["stop_loss"]["stop_price"], "status": "held"}]}
            self.orders.append(o)
            self._fill(o["id"], body["symbol"], body["side"], body["qty"], self._px(body["symbol"]))
            return o
        if path.startswith("/v2/orders"):
            return [] if method == "DELETE" or "status=open" in path else self.orders
        if path.startswith("/v2/account/activities"):
            return [] if "page_token" in path else self.fills
        if "1Day" in path:
            return {"bars": DAILY}
        if path.startswith("/v2/stocks/bars"):
            from urllib.parse import parse_qs, urlparse
            want = parse_qs(urlparse(path).query)["symbols"][0].split(",")
            return {"bars": {s: [b for b in BARS[s] if dl.at(DAY, b["hm"]) <= self.t] for s in want}}
        return {}


class Session(unittest.TestCase):
    """The real session loop of the day trader, the real risk guard and the real risk officer, on the synthetic day."""

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        (self.root / "state").mkdir()
        self.cfg = {"mode": "paper", "active": ["orb-pair@v1", lab.DAY_STRATEGY], "shadow": []}

    def run_day(self, hm="09:59", until="10:45", flatten=None, words="yes, do it", broker=None, **kw):
        from bot import combined as CR, killswitch as KS, strategy_config as SC
        from bot.learn import core as LC
        b, st, out = broker or Broker(hm), self.root / "state", []
        b.t = dl.at(DAY, hm)
        ox = [AL.OWNER_EXCEPTIONS[0], dict(next(x for x in AL.OWNER_EXCEPTIONS if x["strategy"] == lab.DAY_STRATEGY), approved=words)]
        (st / "cfg.json").write_text(json.dumps({"paper_only": True, "bots": {"day-trader": self.cfg, "long-term": {"mode": "paper", "active": ["core@v1"], "shadow": []}}}))
        (st / "learn").mkdir(exist_ok=True)
        with mock.patch.multiple(dl, STATE=st / "daytrade_live.json", ALERT=st / "alert.md", et_now=b.now), mock.patch.object(dl.time, "sleep", b.sleep), \
                mock.patch.object(OFF, "FILE", st / "off.json"), mock.patch.object(SC, "FILE", st / "cfg.json"), mock.patch.object(LC, "STATE", st / "learn"), \
                mock.patch.object(KS, "HALT_FILE", st / "halt.json"), mock.patch.object(KS.halted, "__defaults__", (st / "halt.json",)), \
                mock.patch.object(KS, "peak_equity", lambda cur, state_path=None: cur), mock.patch.object(CR, "check", lambda side, eq, lt=None, hist=None: (True, 1.0, "")), \
                mock.patch.object(AL, "OWNER_EXCEPTIONS", ox):
            SC._record("day-trader", self.cfg, {}, "t", "t", None)
            dl.run(until, flatten, gate=False, poll=60, log=out.append, api=dl.Alpaca(http=b), skills=False, **kw)
            if flatten:
                D.after_close(dl.Alpaca(http=b), DAY, out.append, self.root)
        self.log = out
        return b

    def test_a_full_day_trades_records_and_explains_every_trade(self):
        b = self.run_day()
        morning = len(b.orders)
        self.assertGreaterEqual(morning, 4, self.log)
        self.run_day("14:15", "15:57", "15:55", broker=b, entries_from="14:20")
        self.assertGreater(len(b.orders), morning)
        self.assertLessEqual(len(b.orders), lab.MAX_ENTRIES + 2)
        self.assertEqual(b.positions(), {})                                             # flat
        labs = [o["body"] for o in b.orders if o["client_order_id"].startswith("lab-")]
        self.assertEqual(len({o["symbol"] for o in labs}), len(labs))                    # one trade per stock
        self.assertFalse({"SPY", "QQQ"} & {o["symbol"] for o in labs})
        for o in labs:
            self.assertEqual(o["order_class"], "bracket")
            self.assertLessEqual(float(o["client_order_id"].rsplit("-r", 1)[1]), lab.RISK_USD * 1.01)
        L = LN.logs(self.root)["day"]
        self.assertTrue(L.verify()[0])
        ent, ts = [r for r in L.load() if r["kind"] == "entry"], LN.closed(L)
        self.assertEqual(len(ent), len(labs))
        self.assertEqual(len(ts), len(labs))
        for t in ts:
            self.assertTrue(t["why"] and t["expect"]["text"] and t["text"], t)           # why, expected, happened
            self.assertEqual(set(t["what_if"]), set(lab.EXITS), t)
            self.assertAlmostEqual(t["pnl"], (t["exit"] - t["entry"]) * t["qty"] * (1 if t["side"] == "buy" else -1), delta=0.02)
        page = (self.root / "Trade Lessons" / "Learning Lab.md").read_text()
        self.assertIn("Coin flip", page)
        self.assertIn("What happened", page)
        lines = note.report_lines(DAY.isoformat(), self.root)
        self.assertIn(f"{len(labs)} learning trades opened in the day trader's account and {len(labs)} finished", lines[0])
        # the ledger of the SPY/QQQ rule holds none of them, and the account's move is explained
        self.assertAlmostEqual(sum(D.realised(self.root).values()), sum(t["pnl"] for t in ts), places=2)

    def test_the_same_day_twice_never_doubles(self):
        b = self.run_day()
        n = len([o for o in b.orders if o["client_order_id"].startswith("lab-")])
        self.run_day("10:20", broker=b)
        ids = [o["client_order_id"].rsplit("-r", 1)[0] for o in b.orders if o["client_order_id"].startswith("lab-")]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertLessEqual(len(ids), n + 2)                                            # only an idea that had not found a trade yet

    def test_nothing_is_sent_without_the_owners_words_or_the_switch(self):
        b = self.run_day(words="")
        self.assertEqual([o for o in b.orders if o["client_order_id"].startswith("lab-")], [])
        self.assertTrue(any("no owner approval" in x for x in self.log), self.log)
        self.cfg = {"mode": "paper", "active": ["orb-pair@v1"], "shadow": []}
        b = self.run_day()
        self.assertEqual([o for o in b.orders if o["client_order_id"].startswith("lab-")], [])

    def test_a_fault_in_the_lab_never_stops_the_session(self):
        with mock.patch.object(D.DayLab, "poll", side_effect=RuntimeError("boom")):
            b = self.run_day("15:30", "15:57", "15:55")
        self.assertIn(("DELETE", "/v2/positions"), b.asked)
        with mock.patch.object(D, "daily_looks", side_effect=RuntimeError("no prices")):
            self.run_day()
        self.assertTrue(any("sits this session out" in x for x in self.log))

    def test_the_days_risk_share_and_the_cap_hold(self):
        with mock.patch.object(lab.day, "DAY_USED_MAX", 120.0):
            b = self.run_day()
        self.assertLessEqual(len([o for o in b.orders if o["client_order_id"].startswith("lab-")]), 2)
        with mock.patch.object(lab.day, "MAX_ENTRIES", 1):
            self.root = self.root / "b"
            (self.root / "state").mkdir(parents=True)
            b = self.run_day()
        self.assertEqual(len([o for o in b.orders if o["client_order_id"].startswith("lab-")]), 1)

    def test_a_broken_record_keeps_the_lab_out(self):
        L = LN.logs(self.root)["day"]
        L.append("entry", "a", {"x": 1}, "t")
        L.path.write_text(L.path.read_text().replace('"x": 1', '"x": 2'))
        b = self.run_day()
        self.assertEqual([o for o in b.orders if o["client_order_id"].startswith("lab-")], [])
        self.assertTrue(any("do not verify" in x for x in self.log))


class Ideas(unittest.TestCase):
    def looks(self, hm="10:00"):
        cut = {s: [b for b in bs if b["hm"] < hm] for s, bs in BARS.items()}
        x = {s: I.look(cut[s], I.daily_stats(DAILY[s])) for s in WATCH}
        return {s: v for s, v in x.items() if v}, I.look(cut["SPY"], I.daily_stats(DAILY["SPY"]))

    def test_no_look_ahead(self):
        """Bars after the decision, however wild, change nothing."""
        a, spy = self.looks()
        wild = {s: [b if b["hm"] < "10:00" else dict(b, h=b["h"] * 3, c=b["c"] * 2) for b in bs] for s, bs in BARS.items()}
        with mock.patch.dict(BARS, wild):
            b, spy2 = self.looks()
        self.assertEqual((a, spy), (b, spy2))

    def test_every_idea_gives_a_reason_and_the_coin_flip_is_repeatable(self):
        looks, spy = self.looks()
        for i in I.MORNING + I.AFTERNOON:
            for c in I.candidates(i, looks, spy, "2031-03-04", "morning")[:3]:
                self.assertGreater(len(c["why"]), 30)
                self.assertIn(c["side"], ("buy", "sell"))
        f = lambda d: [(c["symbol"], c["side"]) for c in I.candidates("coin-flip", looks, spy, d, "morning")]  # noqa: E731
        self.assertEqual(f("2031-03-04"), f("2031-03-04"))
        self.assertNotEqual(f("2031-03-04"), f("2031-03-05"))

    def test_stop_and_target_are_the_same_rule_for_both_sides(self):
        x = {"last": 100.0, "atr": 0.02, "bar": "09:55"}
        up, dn = (I.plan({"symbol": "A", "side": s}, x, 50.0) for s in ("buy", "sell"))
        self.assertEqual((up["stop"], up["target"], up["qty"]), (99.2, 101.2, 62))
        self.assertEqual((dn["stop"], dn["target"], dn["qty"]), (100.8, 98.8, 62))
        self.assertIsNone(I.plan({"symbol": "A", "side": "buy"}, dict(x, last=20_000.0), 50.0))

    def test_a_split_is_not_a_gap(self):
        d = I.daily_stats(DAILY["AAPL"])
        self.assertIsNone(I.look([dict(b, o=b["o"] / 2, c=b["c"] / 2) for b in BARS["AAPL"][:8]], d))


class Lessons(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.log = Log(Path(t.name) / "l.jsonl")

    def test_nothing_is_learned_from_a_few_trades(self):
        self.assertEqual(LN.derive([trade("leader", -1.0, side="shorting")] * (LN.MIN_IDEA - 1)), {})

    def test_a_losing_idea_shrinks_a_winning_one_grows_and_a_lesson_can_be_dropped(self):
        rnd = random.Random(1)
        flat = [trade("coin-flip", rnd.gauss(0, 1)) for _ in range(40)]
        bad, good = [trade("snapback", rnd.gauss(-0.8, 1)) for _ in range(40)], [trade("leader", rnd.gauss(0.8, 1)) for _ in range(40)]
        LN.update("day", flat + bad + good, "2031-01-05", self.log)
        now = LN.in_force(self.log)
        self.assertEqual({k: v["way"] for k, v in now.items()}, {"snapback": "bad", "leader": "good"})
        self.assertEqual(LN.decide("snapback", {}, now, "s")["size"], 0.5)
        self.assertEqual((LN.decide("leader", {}, now, "s")["size"], LN.tries("leader", now)), (1.5, 2))
        self.assertIn("coin flip", now["leader"]["text"])
        self.assertEqual(LN.update("day", flat + bad + good, "2031-01-06", self.log), [])        # nothing new, nothing written
        back = [trade("snapback", rnd.gauss(0.9, 1)) for _ in range(60)]
        rec = LN.update("day", flat + bad + good + back, "2031-02-05", self.log)
        self.assertEqual([(r["kind"], r["data"]["key"]) for r in rec][0], ("dropped", "snapback"))
        self.assertTrue(self.log.verify()[0])

    def test_a_condition_lesson_changes_only_that_condition_and_never_stops_the_idea(self):
        ts = [trade("leader", 0.4 if k % 2 else -0.9, side="buying" if k % 2 else "shorting") for k in range(60)]
        LN.update("day", ts, "2031-01-05", self.log)
        now = LN.in_force(self.log)
        self.assertEqual(now["leader|shorting"]["way"], "bad")
        skips = [LN.decide("leader", {"side": "shorting"}, now, f"d{k}")["skip"] for k in range(400)]
        self.assertTrue(0.65 < sum(skips) / 400 < 0.85)                                   # one in four still trades: it keeps learning
        self.assertFalse(LN.decide("leader", {"side": "buying"}, now, "d")["skip"])
        self.assertEqual(LN.decide("coin-flip", {"side": "shorting"}, now, "d")["used"], [])    # the yardstick stays untouched

    def test_the_exit_lesson_compares_each_trade_with_itself(self):
        rnd = random.Random(3)

        def one(gain):
            r = rnd.gauss(0, 1)
            return trade("leader", r) | {"what_if": {"normal": r, "nearer target": r + rnd.gauss(gain, 0.5), "farther target": r - 0.1, "tighter stop": r + rnd.gauss(0, 0.5), "wider stop": r}}
        ts = [one(0.3) for _ in range(80)]
        self.assertNotIn("exit", LN.derive(ts[:LN.MIN_EXIT - 1]))
        LN.update("day", ts, "2031-01-05", self.log)
        now = LN.in_force(self.log)
        self.assertEqual(LN.exit_rule(now), "nearer target")
        x = {"last": 100.0, "atr": 0.02, "bar": "09:55"}
        self.assertEqual(I.plan({"symbol": "A", "side": "buy"}, x, 50.0, LN.exit_rule(now))["target"], 100.6)
        LN.update("day", ts + [one(-0.6) for _ in range(120)], "2031-03-05", self.log)
        self.assertEqual(LN.exit_rule(LN.in_force(self.log)), "normal")

    def test_what_if_matches_a_hand_worked_trade(self):
        up = [{"o": 100, "h": 100.5, "l": 99.9, "c": 100.4}, {"o": 100.4, "h": 101.0, "l": 100.3, "c": 100.9}, {"o": 100.9, "h": 100.9, "l": 99.0, "c": 99.1}]
        w = I.what_if("buy", 100.0, 0.02, up, cost=0.0)                                    # stop 99.20, target 101.20 the normal way
        self.assertEqual(w, {"normal": -1.0, "nearer target": 0.75, "farther target": -1.0, "tighter stop": 1.5, "wider stop": -0.75})

    def test_expectations_are_written_from_earlier_trades(self):
        self.assertIn("coin flip", LN.expected([], "leader")["text"])
        e = LN.expected([trade("leader", 1.0)] * 20, "leader")
        self.assertEqual((e["from_trades"], round(e["r"], 2)), (20, 0.5))
        self.assertIn("20 earlier trades", e["text"])


class Swing(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.L, self.sent, self.held, self.px = LN.logs(self.root), [], {}, {}
        from firm import themes
        self.names = [s for s in themes.ALL if s != "QQQ"]
        self.daily = {s: daily_bars(s, DAY) for s in self.names + ["SPY"]}
        self.held = {s: 10.0 for s in self.names}
        for p in (mock.patch.object(OFF, "FILE", self.root / "state" / "off.json"), mock.patch.object(swing.time, "sleep", lambda s: None)):
            p.start()
            self.addCleanup(p.stop)

    def api(self, method, path, body=None, host=None):
        if "1Day" in path:
            end = path.split("end=")[1][:10]
            return {"bars": {s: [b for b in bs if b["t"][:10] <= end] for s, bs in self.daily.items()}}
        if "snapshots" in path:
            return {s: {"latestTrade": {"p": self.px.get(s, bs[-1]["c"])}} for s, bs in self.daily.items()}
        if path == "/v2/positions":
            return [{"symbol": s, "qty": str(q)} for s, q in self.held.items()]
        if method == "POST":
            s = body["symbol"]
            p = self.px.get(s, self.daily[s][-1]["c"])
            q = float(body["qty"]) if "qty" in body else float(body["notional"]) / p
            self.held[s] += q if body["side"] == "buy" else -q
            self.sent.append({**body, "filled_qty": str(q), "filled_avg_price": str(p), "status": "filled", "id": str(len(self.sent))})
            return self.sent[-1]
        return self.sent[int(path.rsplit("/", 1)[1])]

    def go(self, day, **kw):
        return swing.run(day, self.api, self.api, log=lambda *a: None, trade_log=self.L["swing"], lessons=self.L["lessons"], **kw)

    def test_buys_three_holds_three_sessions_and_sells_only_its_own_shares(self):
        r = self.go("2031-03-03")
        self.assertEqual(len(r["bought"]), 3)
        self.assertTrue(all(b["side"] == "buy" and float(b["notional"]) == lab.SWING_USD for b in self.sent))
        self.assertEqual(self.go("2031-03-03")["bought"], [])                             # a second run the same day buys nothing
        own = swing.open_units(self.root)
        self.assertEqual(len(own), 3)
        for d in ("2031-03-04",):
            self.assertEqual(self.go(d, buy=False)["sold"], [])
        self.daily = {s: bs + [{**bs[-1], "t": f"2031-03-0{k}T05:00:00Z"} for k in (4, 5)] for s, bs in self.daily.items()}
        r = self.go("2031-03-06", buy=False)                                              # switched off: still sells what is due
        self.assertEqual(sorted(x["symbol"] for x in r["sold"]), sorted(own))
        self.assertTrue(all(abs(q - 10.0) < 1e-4 for q in self.held.values()))            # the baskets' shares are untouched
        self.assertEqual(swing.open_units(self.root), {})
        self.assertTrue(all(t["why"] and t["text"] for t in LN.closed(self.L["swing"])))

    def test_waits_on_rebalancing_days_and_obeys_the_stops(self):
        self.assertEqual(self.go("2031-03-03", rebalancing=True)["bought"], [])
        self.assertIn("paused", self.go("2031-03-03", paused="25% below its best value")["why_none"])
        d = "2031-03-03"
        self.assertEqual(swing.basket_day({"history": [{"date": d, "rebalanced": True}]}, d, False), (True, None))      # a missed month end made up
        self.assertEqual(swing.basket_day({"loss_pause": "x", "history": [{"date": d, "rebalanced": False}]}, d, False), (False, "x"))
        (self.root / "state" / "fb46").mkdir(parents=True)
        (self.root / "state" / "fb46" / "kill.json").write_text("{broken")
        self.assertIn("stop is on", self.go("2031-03-03")["why_none"])
        (self.root / "state" / "off.json").write_text('{"off": true}')
        self.assertIn("off switch", self.go("2031-03-03")["why_none"])
        self.assertEqual(self.sent, [])

    def test_never_more_than_nine_open(self):
        for k in range(3, 8):
            with mock.patch.object(swing, "SWING_DAYS", 99), mock.patch.object(swing, "SWING_STOP_ATR", 99):
                self.go(f"2031-03-0{k}")
        self.assertLessEqual(sum(1 for _ in swing._open(self.L["swing"])), lab.SWING_MAX_OPEN)

    def test_the_baskets_rebalance_leaves_the_learning_shares_alone(self):
        from bot import theme_trader as t
        self.L["swing"].append("entry", "e", {"symbol": "NVDA", "qty": 50.0, "date": "2031-03-03", "idea": "momentum", "entry": 100.0}, "t")
        sent = []
        w = t.target()

        def api(method, path, body=None, host=None):
            if "snapshots" in path:
                return {s: {"latestTrade": {"p": 100.0}} for s in path.split("symbols=")[1].split("&")[0].split(",")}
            if "calendar" in path:
                return [{"date": "2031-03-31"}]
            if path == "/v2/account":
                return {"account_number": "PA1", "equity": "100000"}
            if path == "/v2/positions":
                return [{"symbol": s, "market_value": str(x * 100000 + (5000 if s == "NVDA" else 0))} for s, x in w.items()]
            sent.append(body)
            return {"id": "1"}
        with mock.patch.object(t, "STATE", self.root / "state" / "firm" / "s.json"), mock.patch.object(t, "NOTE", self.root / "n.md"):
            t.run("2031-03-31", http=api)
        self.assertEqual(sent, [])


class Safety(unittest.TestCase):
    def test_off_until_the_owner_says_so_or_with_his_words(self):
        for x in AL.OWNER_EXCEPTIONS:
            if x["id"] in ("OX-0002", "OX-0003"):
                self.assertTrue(not x["approved"] or "Oliver" in x["approved"] or "UTC" in x["approved"])

    def test_orders_are_posted_only_through_the_callers_client(self):
        for f in (REPO / "bot" / "lab").glob("*.py"):
            t = f.read_text()
            self.assertNotIn("api.alpaca.markets/v2/orders", t)
            self.assertNotIn("urlopen", t)
            if f.name not in ("day.py", "swing.py"):
                self.assertNotIn('"POST"', t, f.name)

    def test_the_rehearsal_cannot_reach_an_account_or_send_an_order(self):
        g = rehearse.GetOnly("k", "s")
        for a in (("POST", "/v2/orders", {}, False), ("GET", "/v2/account", None, False), ("DELETE", "/v2/positions", None, True), ("GET", "/v2/x", {"a": 1}, True)):
            with self.assertRaises(PermissionError):
                g.call(*a)

    def test_reconcile_keeps_the_learning_trades_apart(self):
        from tools import daytrade_reconcile as R
        orders = [{"id": "a", "client_order_id": "orb-1", "submitted_at": "x"}, {"id": "b", "client_order_id": "lab-1", "submitted_at": "x"}]
        fills = [{"id": str(k), "order_id": o, "symbol": s, "side": d, "qty": "1", "price": p, "transaction_time": f"2031-03-04T15:0{k}:00Z"}
                 for k, (o, s, d, p) in enumerate((("a", "SPY", "buy", "100"), ("b", "AAPL", "buy", "50"), ("z", "SPY", "sell", "101"), ("z", "AAPL", "sell", "47")))]
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "s.json").write_text(json.dumps({"start": "2031-03-04", "start_equity": 100, "trades": [{"date": "2031-03-04", "symbol": "SPY", "side": "LONG", "qty": 1, "pnl": 1.0}]}))
            with mock.patch.multiple(R, STATE=Path(t) / "s.json", OUT=Path(t) / "o.json"), mock.patch("builtins.print"):
                res = R.run(lambda m, p: {"equity": "98"} if p == "/v2/account" else orders if "/orders" in p else fills)
        self.assertEqual((res["learning_lab_pnl"], res["broker_round_trip_pnl"], res["ledger_minus_broker"], res["account_minus_round_trips"], res["not_in_ledger"]), (-3.0, 1.0, 0.0, 0.0, []))


class Rehearsal(unittest.TestCase):
    def test_it_trades_every_day_and_learns_from_a_planted_edge(self):
        days, d = [], DAY
        while len(days) < 40:
            if d.weekday() < 5:
                days.append(d)
            d += timedelta(days=1)
        syms = ["SPY"] + WATCH[:14]
        daily = {s: daily_bars(s, days[-1] + timedelta(days=1), 100) for s in syms}
        # a planted world: whatever leads the market in the first half hour keeps running
        bars = {}
        for x in days:
            bars[x.isoformat()] = {}
            for s in syms:
                base = next((b["c"] for b in reversed(daily[s]) if b["t"][:10] < x.isoformat()), None) or 100.0
                g = 0.0 if s == "SPY" else random.Random(f"{s}{x}g").gauss(0, 0.0006)
                bars[x.isoformat()][s] = day_bars(s, x, base, 0.0008, g)
        for s in syms:                                                                    # daily bars must exist before the first day
            first = daily[s][0]
            daily[s] = [{**first, "t": f"{DAY - timedelta(days=90 - k)}T05:00:00Z", "h": first["c"] * 1.01, "l": first["c"] * 0.99} for k in range(30)] + daily[s]
        with tempfile.TemporaryDirectory() as t:
            logs = {n: Log(Path(t) / f"{n}.jsonl") for n in ("day", "swing", "lessons")}
            per = rehearse.replay([x.isoformat() for x in days], bars, daily, logs, log=lambda *a: None)
            s = rehearse.summary(per, logs)
            force = LN.in_force(logs["lessons"])
        self.assertEqual(s["days_with_trades"], 40)
        self.assertLessEqual(s["most_in_a_day"], lab.MAX_ENTRIES)
        self.assertGreater(s["ideas"]["leader"]["avg"], s["ideas"]["coin-flip"]["avg"])
        self.assertTrue(any(v["way"] == "good" for v in force.values()), force)


if __name__ == "__main__":
    unittest.main()
