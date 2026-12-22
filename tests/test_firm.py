"""Tests for the Quant Firm layer (firm/). Paper only: nothing here can place an order."""
from __future__ import annotations

import ast
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import firm                                   # noqa: E402
from firm import bus, guard, playbook, research   # noqa: E402

PAPER_CFG = {"mode": "alpaca-paper", "live_trading_confirmed": False}


class Guard(unittest.TestCase):
    def test_live_trading_constant_is_false(self):
        self.assertFalse(firm.LIVE_TRADING)

    def test_live_key_prefix_stops(self):
        r = guard.check(env={"APCA_API_KEY_ID": "AKXXXXXXXX", "APCA_API_SECRET_KEY": "s"}, cfg=PAPER_CFG,
                        http=lambda k, s: (True, "x"))
        self.assertEqual(r["status"], "STOP")
        self.assertTrue(any("NOT a paper key" in x for x in r["failed"]))

    def test_key_refused_by_paper_host_stops(self):
        r = guard.check(env={"APCA_DT_KEY_ID": "PKXXXXXXXX", "APCA_DT_SECRET_KEY": "s"}, cfg=PAPER_CFG,
                        http=lambda k, s: (False, "paper host refused the key: HTTP 401"))
        self.assertEqual(r["status"], "STOP")

    def test_paper_key_passes(self):
        r = guard.check(env={"APCA_API_KEY_ID": "PKXXXXXXXX", "APCA_API_SECRET_KEY": "s"}, cfg=PAPER_CFG,
                        http=lambda k, s: (True, "ok"))
        self.assertEqual(r["status"], "PASS")

    def test_live_mode_stops(self):
        r = guard.check(env={}, cfg={"mode": "alpaca-live", "live_trading_confirmed": True})
        self.assertEqual(r["status"], "STOP")

    def test_report_never_contains_key(self):
        key = "AKSECRETVALUE123"
        r = guard.check(env={"APCA_API_KEY_ID": key, "APCA_API_SECRET_KEY": "x"}, cfg=PAPER_CFG)
        self.assertNotIn(key, str(r))

    def test_real_code_has_only_the_guarded_live_host(self):
        r = guard.check(env={}, cfg=PAPER_CFG)
        self.assertTrue(any(x.startswith("code:") for x in r["passed"]), r["failed"])


class NoOrderPath(unittest.TestCase):
    def test_firm_never_posts_to_a_broker(self):
        for p in (ROOT / "firm").glob("*.py"):
            src = p.read_text()
            self.assertNotIn("/v2/orders", src, p.name)
            self.assertNotIn('"POST"', src, p.name)
            tree = ast.parse(src)
            names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | \
                    {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
            self.assertFalse({"execute", "submit_order", "place_order"} & names, p.name)


class Bus(unittest.TestCase):
    def test_chain_and_permissions(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bus.jsonl"
            bus.send("RESEARCH", "CIO", "REPORT", "x", {"a": 1}, path=p)
            bus.send("RISK", "CIO", "VETO", "no", {}, path=p)
            self.assertEqual(bus.verify(p), [])
            with self.assertRaises(PermissionError):
                bus.send("RESEARCH", "OWNER", "PROPOSAL", "x", {}, path=p)
            with self.assertRaises(PermissionError):
                bus.send("CIO", "RISK", "PROPOSAL", "x", {}, path=p)
            with self.assertRaises(PermissionError):
                bus.send("CIO", "OWNER", "DECISION", "x", {}, path=p)
            lines = p.read_text().splitlines()
            p.write_text("\n".join([lines[0].replace('"a": 1', '"a": 2')] + lines[1:]) + "\n")
            self.assertTrue(bus.verify(p))


class Playbook(unittest.TestCase):
    base = {"side": "BUY", "asset": "US", "units": 10, "price": 100, "equity": 100000, "atr": 2.0,
            "exit_rule": "x", "sma200": 90, "position_value_before": 0, "position_unrealized_pl": 0,
            "position_value_after": 1000, "portfolio_heat_after": 1000, "drawdown": -0.01, "daily_pnl": 0.0,
            "cash_before": 50000, "value": 1000, "strategy_status": "passed-gate", "market_open": True,
            "universe": ("US",)}

    def test_clean_trade_passes(self):
        self.assertEqual(playbook.breaks(dict(self.base)), [])

    def test_each_rule_can_break(self):
        cases = {"P1": {"units": 1000}, "P2": {"exit_rule": None}, "P3": {"sma200": 110},
                 "P4": {"position_value_before": 5000, "position_unrealized_pl": -100},
                 "P5": {"position_value_after": 30000}, "P6": {"portfolio_heat_after": 7000},
                 "P7": {"drawdown": -0.09}, "P8": {"days_since_kill_event": 1}, "P9": {"value": 60000},
                 "P10": {"strategy_status": "none"}, "P11": {"market_open": False}, "P12": {"universe": ("X",)}}
        for rid, change in cases.items():
            t = dict(self.base, **change)
            self.assertIn(rid, playbook.breaks(t), rid)

    def test_missing_data_is_unknown_not_pass(self):
        t = dict(self.base)
        del t["sma200"]
        self.assertEqual(playbook.score(t)["P3"], "UNKNOWN")

    def test_selling_to_cash_is_never_blocked(self):
        t = dict(self.base, side="SELL", drawdown=-0.5, market_open=True)
        self.assertEqual(playbook.breaks(t), [])

    def test_limits_come_from_the_kill_switch(self):
        from bot import killswitch
        self.assertEqual((killswitch.MAX_DAILY_LOSS, killswitch.MAX_DRAWDOWN, killswitch.MAX_TRADE_RISK), (0.02, 0.08, 0.01))


class Research(unittest.TestCase):
    def _hist(self):
        import math
        from datetime import date, timedelta
        h, d = {}, date(2006, 1, 2)
        days = []
        while d < date(2020, 1, 1):
            if d.weekday() < 5:
                days.append(d.isoformat())
            d += timedelta(days=1)
        for k, t in enumerate(research.UNIVERSE):
            h[t] = {x: (1, 1, 100 * math.exp(0.0002 * (k + 1) * i + 0.05 * math.sin(i / 50 + k))) for i, x in enumerate(days)}
        return h

    def test_runs_and_reports_both_counts(self):
        r = research.run(self._hist(), register=False)
        for k in research.FAMILY:
            v = r["results"][k]
            self.assertLessEqual(v["deflated_sharpe"], v["deflated_sharpe_family"] + 1e-9)
            self.assertIn("gate", v)

    def test_no_look_ahead_in_weights(self):
        h = self._hist()
        ends, px = research.monthly(h)
        i = 100
        w1 = research.weights("F3-rotation-top3", px, i, {})
        cut = {s: p[: i + 1] + [p[i] * 10] * (len(p) - i - 1) for s, p in px.items()}
        self.assertEqual(w1, research.weights("F3-rotation-top3", cut, i, {}))

    def test_registry_refuses_a_changed_family(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "reg.jsonl"
            research._register(p)
            old = dict(research.FAMILY)
            research.FAMILY["F1-faber-10m"] = "changed"
            try:
                with self.assertRaises(RuntimeError):
                    research._register(p)
            finally:
                research.FAMILY.clear()
                research.FAMILY.update(old)


class Office(unittest.TestCase):
    def test_renders_valid_svg_with_every_desk(self):
        import xml.dom.minidom
        from firm import office
        msgs = [{"from": "RISK", "to": "CIO", "type": "VETO", "subject": "no <risk> & stop", "ts": "2026-12-09T21:30:00"}]
        svg = office.render({"date": "2026-12-09", "guard": "PASS", "risk": {"account": {}, "stops_present": {}}}, msgs)
        xml.dom.minidom.parseString(svg)
        for name, *_ in office.DESKS:
            self.assertIn(dict((d[0], d[3]) for d in office.DESKS)[name].upper(), svg)
        self.assertIn("PAPER ONLY", svg)
        self.assertIn("TEMPLE OF THE FIRM", svg)

    def test_hierarchy_renders_every_agent(self):
        import xml.dom.minidom
        from firm import hierarchy
        msgs = [{"from": "CIO", "to": "OWNER", "type": "PROPOSAL", "subject": "a <b> & c", "ts": "2026-12-09T21:30:00"}]
        svg = hierarchy.render(msgs)
        xml.dom.minidom.parseString(svg)
        for _, _, title, _ in hierarchy.NODES.values():
            self.assertIn(title, svg)
        self.assertIn("PROPOSAL", svg)


class Equities(unittest.TestCase):
    def test_point_in_time_members_and_pipeline(self):
        import random
        from datetime import date, timedelta
        from firm import equities
        rows = equities.parse_members('date,tickers\n2016-01-04,"AAA,BBB,CCC"\n2019-01-02,"AAA,BBB,DDD"\n')
        self.assertEqual(equities.members_on(rows, "2018-06-01"), {"AAA", "BBB", "CCC"})
        self.assertEqual(equities.members_on(rows, "2020-01-01"), {"AAA", "BBB", "DDD"})
        rnd = random.Random(1)
        days, d = [], date(2016, 1, 4)
        while d < date(2021, 12, 31):
            if d.weekday() < 5:
                days.append(d.isoformat())
            d += timedelta(days=1)
        px = {}
        for s, mu in (("AAA", 0.0006), ("BBB", 0.0001), ("CCC", -0.0002), ("DDD", 0.0003), ("SPY", 0.0003), ("BIL", 0.00008)):
            p, ser = 100.0, {}
            for x in days:
                p *= 1 + mu + rnd.gauss(0, 0.01 if s != "BIL" else 0.0001)
                ser[x] = p
            px[s] = ser
        res = equities.run(px, rows, register=False)
        self.assertIn("E1-momentum", res["results"])
        self.assertEqual(res["coverage_by_year"]["2018"], 1.0)
        self.assertTrue(set(res["results"]["E1-momentum"]["holdings_now"]) <= {"AAA", "BBB", "DDD"})
        self.assertIn("survivorship", equities.note(res))

    def test_sector_family_and_profit_rules(self):
        import random
        from datetime import date, timedelta
        from firm import equities, playbook
        rnd, days, d = random.Random(4), [], date(2016, 1, 4)
        while d < date(2021, 6, 30):
            if d.weekday() < 5:
                days.append(d.isoformat())
            d += timedelta(days=1)
        px = {}
        for s in equities.SECTORS + ["SPY", "BIL"]:
            p, ser = 100.0, {}
            for x in days:
                p *= 1 + 0.0002 + rnd.gauss(0, 0.01)
                ser[x] = p
            px[s] = ser
        res = equities.run_sectors(px, register=False)
        self.assertEqual(len(res["results"]["S1-sector-top3"]["holdings_now"]) <= 3, True)
        self.assertIn("corr_spy", res["results"]["S2-sector-top3-volsized"])
        late = {"date": "2026-12-15", "side": "BUY", "asset": "US", "symbol": "SPY", "ny_minutes": 10 * 60 + 5,
                "days_since_prev_rebalance": 3, "risk_share_ratio": 2.0}
        sc = playbook.score(late)
        self.assertEqual((sc["P13"], sc["P14"], sc["P15"], sc["P16"]), ("BREAK", "BREAK", "PASS", "BREAK"))
        old = dict(late, date="2026-11-12")
        sc = playbook.score(old)
        self.assertEqual((sc["P13"], sc["P14"], sc["P16"]), ("PASS", "PASS", "PASS"))

    def test_member_list_keeps_the_tested_years_and_follows_the_live_file(self):
        import io
        import urllib.error
        from unittest import mock
        from firm import equities as EQ
        lists = {EQ.MEMBERS_OLD_URL: 'date,tickers\n2016-01-04,"AAA,BKNG"\n2018-06-01,"BBB,BKNG"\n2026-08-18,"OLD"\n',
                 EQ.MEMBERS_URL: 'date,tickers\n2016-01-04,"AAA,PCLN"\n2018-12-24,"BBB,BKNG,CCC"\n2026-12-04,"NEW"\n'}
        rows = EQ.load_members(lists.__getitem__)
        self.assertEqual([EQ.members_on(rows, d) for d in ("2017-01-03", "2019-01-14", EQ.MEMBERS_SEAM, "2026-08-18", "2026-12-07")],
                         [{"AAA", "BKNG"}, {"BBB", "BKNG"}, {"BBB", "BKNG", "CCC"}, {"BBB", "BKNG", "CCC"}, {"NEW"}])
        gone = urllib.error.HTTPError(EQ.MEMBERS_URL, 404, "Not Found", {}, io.BytesIO())
        with mock.patch.object(EQ.urllib.request, "urlopen", side_effect=gone):      # the message says what to look at
            with self.assertRaisesRegex(RuntimeError, "renamed or moved"):
                EQ._text(EQ.MEMBERS_URL)

    def test_never_trades(self):
        import inspect
        from firm import equities
        src = inspect.getsource(equities)
        for bad in ("/v2/orders", "submit_order", "paper-api", "api.alpaca.markets/v2/orders"):
            self.assertNotIn(bad, src)


if __name__ == "__main__":
    unittest.main()


class Auditors(unittest.TestCase):
    def _hist(self, n=80, gap=None, jump=None):
        from datetime import date, timedelta
        days, d = [], date(2026, 8, 3)
        while len(days) < n:
            if d.weekday() < 5:
                days.append(d.isoformat())
            d += timedelta(days=1)
        spy = {x: (100.0, 100.0, 100.0 + i * 0.1) for i, x in enumerate(days)}
        qqq = {x: v for x, v in spy.items() if not (gap and x >= days[-gap])}
        if jump:
            qqq[days[-3]] = (150.0, 150.0, 150.0)
        return {"SPY": spy, "QQQ": qqq}, days[-1]

    def test_data_quality_finds_gaps_jumps_and_staleness(self):
        from firm import auditors
        h, last = self._hist()
        self.assertEqual(auditors.data_quality(h, last, ["SPY", "QQQ"])["issues"], [])
        h, last = self._hist(gap=10, jump=False)
        self.assertTrue(any("QQQ: missing 10" in i for i in auditors.data_quality(h, last, ["SPY", "QQQ"])["issues"]))
        h, last = self._hist(jump=True)
        self.assertTrue(any("one-day move" in i for i in auditors.data_quality(h, last, ["SPY", "QQQ"])["issues"]))
        h, _ = self._hist()
        self.assertTrue(any("stale" in i for i in auditors.data_quality(h, "2027-01-15", ["SPY"])["issues"]))

    def test_skeptic_blocks_what_the_gate_lets_through(self):
        from firm import auditors
        good = {"gate": "PASS", "deflated_sharpe": 0.97, "sharpe_ann": 0.9, "oos_sharpe_ann": 0.8, "changes": 40}
        bench = {"sharpe_ann": 0.7}
        self.assertEqual(auditors.audit_rule("X", good, "F", bench, set(), {"F"}), [])
        self.assertTrue(auditors.audit_rule("X", good, "F", bench, {"X"}, {"F"}))                 # retired
        self.assertTrue(auditors.audit_rule("X", good, "G", bench, set(), {"F"}))                 # never registered
        self.assertTrue(auditors.audit_rule("X", dict(good, oos_sharpe_ann=0.2), "F", bench, set(), {"F"}))  # fades
        self.assertTrue(auditors.audit_rule("X", dict(good, sharpe_ann=0.6, oos_sharpe_ann=0.6), "F", bench, set(), {"F"}))  # below SPY

    def test_new_agents_are_on_the_bus_and_skeptic_can_veto(self):
        self.assertIn("SKEPTIC", bus.AGENTS)
        self.assertIn("DATA", bus.AGENTS)
        self.assertIn("SKEPTIC", bus.ALLOWED["VETO"])
        self.assertNotIn("DATA", bus.ALLOWED["VETO"])
        self.assertNotIn("SKEPTIC", bus.ALLOWED["PROPOSAL"])


class Custom(unittest.TestCase):
    def test_trend_riskparity_runs_and_one_rule_is_still_deflated(self):
        import random
        from datetime import date, timedelta
        from firm import custom
        rnd, days, d = random.Random(7), [], date(2016, 1, 4)
        while d < date(2021, 6, 30):
            if d.weekday() < 5:
                days.append(d.isoformat())
            d += timedelta(days=1)
        px = {}
        for s in custom.ASSETS + ["SPY", "BIL"]:
            p, ser = 100.0, {}
            for x in days:
                p *= 1 + 0.0002 + rnd.gauss(0, 0.0001 if s == "BIL" else 0.01)
                ser[x] = p
            px[s] = ser
        alone = custom.run(px, register=False)["results"]["C1-trend-riskparity"]
        pooled = custom.run(px, register=False, pool_srs=[0.3, -0.1, 0.2, 0.05])["results"]["C1-trend-riskparity"]
        self.assertAlmostEqual(sum(alone["weights_now"].values()), 1.0, places=2)
        self.assertLess(pooled["deflated_sharpe"], alone["deflated_sharpe"])


class EquityDataKeys(unittest.TestCase):
    def test_falls_back_to_day_trader_pair(self):
        import os
        from unittest import mock
        from firm import equities as EQ
        env = {"APCA_API_KEY_ID": "", "APCA_API_SECRET_KEY": "s1", "APCA_DT_KEY_ID": "k2", "APCA_DT_SECRET_KEY": "s2"}
        with mock.patch.dict(os.environ, env, clear=False):
            self.assertEqual(EQ.data_keys(), ("k2", "s2"))
        env.update(APCA_API_KEY_ID="k1")
        with mock.patch.dict(os.environ, env, clear=False):
            self.assertEqual(EQ.data_keys(), ("k1", "s1"))


class Projections(unittest.TestCase):
    """Owner's request 10 Dec 2026: the Projections page is rebuilt from the records every night."""

    def test_note_shows_ranges_live_pace_and_waiting_books(self):
        from firm import projections
        case = projections._case(0.30, 1.2)
        self.assertAlmostEqual(case["middle"], (0.30 + projections.LONG_RUN) / 2)
        lo, mid, hi = projections._range(100_000, case, 1.0)
        self.assertLess(lo, mid)
        self.assertLess(mid, hi)
        path = [(f"2026-12-{d:02d}", 100_000 + d * 100) for d in range(1, 31)]
        b = {"date": "2026-12-30", "quarter_end": "2027-03-10", "spy_case": projections._case(0.15, 0.86),
             "books": [{"name": "Theme account (all 5)", "path": path, "case": case},
                       {"name": "Long-term account (CORE)", "path": [("2026-12-30", 0.0)], "waiting": True,
                        "case": case}]}
        text = projections.note(b)
        self.assertIn("a year pace", text)
        self.assertIn("no CORE run since 9 Dec yet", text)
        self.assertIn("```chart", text)
        self.assertNotIn("order", projections.__doc__.lower().replace("nothing here trades", ""))
