"""The pre-market briefing (bot/premarket, PLAYBOOK section 32): context only, read only, no look-ahead."""
import hashlib
import json
import math
import random
import tempfile
import unittest
import urllib.parse
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

from bot.premarket import analysis as A, brief as B, data as D, events as E, gameplan as G, options as O, report as R, universe as U

ROOT = Path(__file__).resolve().parents[1]
DAY = date(2026, 12, 14)          # a Monday


def _bars(n=300, drift=0.0, vol=0.01, seed=1, start=100.0, end_day=DAY, volume=1e6):
    rng = random.Random(seed)
    days, d = [], end_day - timedelta(days=1)
    while len(days) < n:
        if d.weekday() < 5:
            days.append(d)
        d -= timedelta(days=1)
    days.reverse()
    out, x = [], start
    for dd in days:
        o = x
        x *= math.exp(drift + rng.gauss(0, vol))
        h, l = max(o, x) * (1 + abs(rng.gauss(0, vol / 2))), min(o, x) * (1 - abs(rng.gauss(0, vol / 2)))
        out.append({"date": dd.isoformat(), "o": o, "h": h, "l": l, "c": x, "v": volume})
    return out


RISK_OK = {"limits": {"MODE": "alpaca-paper", "MAX_SINGLE_ASSET": 0.8, "MAX_DRAWDOWN_HALT_LONG_TERM": 0.25,
                      "MAX_TRADE_RISK": 0.01, "TRADE_RISK_USD": 500.0, "MAX_DAILY_LOSS": 0.02, "MAX_DRAWDOWN": 0.08},
           "problems": [], "stopped": False, "reasons": [], "checked": "x"}


class Trend(unittest.TestCase):
    def test_up_down_sideways(self):
        up = [100 * 1.003 ** i for i in range(260)]
        dn = [100 * 0.997 ** i for i in range(260)]
        for k, n in A.TIMEFRAMES.items():
            self.assertEqual(A.trend(up, n)["label"], "up", k)
            self.assertEqual(A.trend(dn, n)["label"], "down", k)
        rng = random.Random(4)
        flat = [100 + rng.gauss(0, 0.2) for _ in range(260)]
        self.assertEqual(A.trend(flat, 20)["label"], "sideways")

    def test_short_history_is_no_data(self):
        self.assertIsNone(A.trend([1, 2, 3], 20)["label"])
        self.assertEqual(A.ARROW[None], "NO DATA")

    def test_flow_proxy_needs_volume(self):
        b = _bars(80)
        self.assertIsNotNone(A.flow_proxy(b))
        for x in b:
            x["v"] = None
        self.assertIsNone(A.flow_proxy(b))

    def test_breadth_counts(self):
        bars = {"A": _bars(260, drift=0.002, vol=0.001, seed=1), "B": _bars(260, drift=-0.002, vol=0.001, seed=2)}
        br = A.breadth(bars, ["A", "B", "MISSING"])
        self.assertEqual(br["basket"], 2)
        self.assertEqual(br["above_200d"], 0.5)


class Levels(unittest.TestCase):
    def test_support_below_resistance_above(self):
        lv = A.levels(_bars(300, seed=7))
        self.assertTrue(all(z["price"] > lv["close"] for z in lv["resistance"]))
        self.assertTrue(all(z["price"] < lv["close"] for z in lv["support"]))
        w = A.watch_levels(lv)
        self.assertGreater(w["above"], lv["close"]); self.assertLess(w["below"], lv["close"])

    def test_zone_never_wider_than_tolerance(self):
        pts = [("d", 100 + 0.1 * i) for i in range(50)]          # a chain of close prices
        zones = A.cluster(pts, 0.5)
        self.assertGreater(len(zones), 5)                       # single linkage would merge them into one zone

    def test_too_little_history(self):
        self.assertIsNone(A.levels(_bars(10)))
        self.assertIsNone(A.watch_levels(None))


class Events(unittest.TestCase):
    CAL = {"bls": [{"name": "Consumer Price Index", "at": "2026-12-14T13:30:00+00:00", "url": "u"},
                   {"name": "Real Earnings", "at": "2026-12-14T13:30:00+00:00", "url": "u"},
                   {"name": "County Employment and Wages", "at": "2026-12-14T15:00:00+00:00", "url": "u"},
                   {"name": "Producer Price Index", "at": "2026-12-15T13:30:00+00:00", "url": "u"},
                   {"name": "Employment Situation", "at": "2026-12-15T01:00:00+00:00", "url": "u"}],
           "bea": [], "fomc": [{"date": "2026-12-16", "statement_at": "2026-12-16T19:00:00+00:00", "projections": True, "url": "u"}],
           "bls_checked": "2026-12-13T21:00:00+00:00", "bea_checked": "2026-12-13T21:00:00+00:00",
           "fomc_checked": "2026-12-13T21:00:00+00:00", "company_dates": []}

    def test_impact_flags(self):
        self.assertEqual(E.impact("Consumer Price Index"), "HIGH")
        self.assertEqual(E.impact("Employment Situation"), "HIGH")
        self.assertEqual(E.impact("FOMC statement"), "HIGH")
        self.assertEqual(E.impact("Producer Price Index"), "MEDIUM")
        self.assertEqual(E.impact("Employment Situation of Veterans"), "LOW")
        self.assertEqual(E.impact("County Employment and Wages"), "LOW")

    def test_today_in_new_york_time(self):
        e = E.economic(DAY, self.CAL)
        names = [x["name"] for x in e["events"]]
        self.assertEqual(names[0], "Consumer Price Index")
        self.assertEqual(e["events"][0]["time_ny"], "08:30")
        # 01:00 UTC on the 15th is 20:00 New York on the 14th: it belongs to today
        self.assertIn("Employment Situation", names)
        wk = [x["name"] for x in e["week"]]
        self.assertIn("Producer Price Index", wk)
        self.assertTrue(any(n.startswith("FOMC") for n in wk))
        self.assertNotIn("County Employment and Wages", wk)
        self.assertFalse(e["stale"])

    def test_missing_calendar_says_so(self):
        e = E.economic(DAY, {})
        self.assertFalse(e["ok"])

    def test_index_rules(self):
        self.assertEqual(E.third_friday(2026, 12), date(2026, 12, 18))
        self.assertEqual(E.third_friday(2027, 3), date(2027, 3, 19))
        ev = E.index_events(date(2026, 12, 18), extra=[])
        self.assertTrue(any("quarterly rebalance" in x["name"] for x in ev["today"]))
        self.assertTrue(all(x["status"] == "estimated by rule" for x in ev["today"]))
        ev = E.index_events(DAY, extra=[{"date": "2026-12-14", "name": "X", "impact": "LOW", "time_ny": "09:30"}])
        self.assertEqual(ev["today"][0]["status"], "official")

    def test_earnings_flag_traded_symbols(self):
        cat = {"company_dates": [{"date": "2026-12-15", "symbol": "NVDA", "name": "N"},
                                 {"date": "2026-12-14", "symbol": "ZZZZ", "name": "Z"},
                                 {"date": "2027-02-01", "symbol": "AAPL"}]}
        r = E.earnings(DAY, {"NVDA", "AAPL"}, cat=cat, cal={})
        self.assertEqual([x["symbol"] for x in r["rows"]], ["ZZZZ", "NVDA"])
        self.assertEqual([x["impact"] for x in r["rows"]], ["LOW", "HIGH"])


class Options(unittest.TestCase):
    CH = [{"type": "call", "strike": 100.0, "expiry": "2026-12-18", "oi": 1000, "iv": 0.20, "gamma": 0.05},
          {"type": "call", "strike": 105.0, "expiry": "2026-12-18", "oi": 3000, "iv": 0.18, "gamma": 0.03},
          {"type": "put", "strike": 95.0, "expiry": "2026-12-18", "oi": 4000, "iv": 0.25, "gamma": 0.03},
          {"type": "put", "strike": 100.0, "expiry": "2026-12-18", "oi": 2000, "iv": 0.22, "gamma": 0.05},
          {"type": "call", "strike": 100.0, "expiry": "2027-01-15", "oi": 10, "iv": 0.21, "gamma": 0.02},
          {"type": "put", "strike": 100.0, "expiry": "2027-01-15", "oi": 10, "iv": 0.23, "gamma": 0.02}]

    def test_ratios_and_walls(self):
        self.assertAlmostEqual(O.put_call_ratio(self.CH), 6010 / 4010, places=3)
        self.assertEqual(O.wall(self.CH, "call")["strike"], 105.0)
        self.assertEqual(O.wall(self.CH, "put")["strike"], 95.0)

    def test_max_pain_brute_force(self):
        cs = [c for c in self.CH if c["expiry"] == "2026-12-18"]
        pay = lambda s: sum(c["oi"] * (max(0, s - c["strike"]) if c["type"] == "call" else max(0, c["strike"] - s)) for c in cs)
        best = min({c["strike"] for c in cs}, key=pay)
        self.assertEqual(O.max_pain(self.CH, "2026-12-18"), best)

    def test_atm_iv_skips_expiries_under_a_week(self):
        iv = O.atm_iv(self.CH, 100.0, DAY)
        self.assertEqual(iv["expiry"], "2027-01-15")
        self.assertAlmostEqual(iv["iv"], 0.22)

    def test_summary_and_vix(self):
        s = O.summarize("SPY", self.CH, 100.0, DAY)
        self.assertTrue(s["ok"]); self.assertIn("naive", s["gamma_read"])
        self.assertFalse(O.summarize("SPY", [], 100.0, DAY)["ok"])
        v = O.vix_term([("2026-12-10", 20.0), ("2026-12-11", 26.0)], [("2026-12-11", 24.0)])
        self.assertEqual(v["date"], "2026-12-11"); self.assertIn("inverted", v["read"])


class ReadOnlyClient(unittest.TestCase):
    def test_refuses_orders_and_other_hosts(self):
        api = D.ReadOnly(http=lambda url: {})
        for host, path in ((D.PAPER_HOST, "/v2/orders"), (D.PAPER_HOST, "/v2/positions"), (D.PAPER_HOST, "/v2/account"),
                           ("https://api.alpaca.markets", "/v2/calendar"), (D.DATA_HOST, "/v2/stocks/bars/../../orders")):
            with self.assertRaises(D.NotAllowed):
                api.get(host, path)
        self.assertFalse(hasattr(api, "post"))

    def test_no_order_code_in_the_package(self):
        code = "\n".join(p.read_text() for p in (ROOT / "bot" / "premarket").glob("*.py"))
        for w in ("submit_order", "place_order", 'method="POST"', "'POST'", '"DELETE"', "strategy_config.set",
                  "set_off", "set_on", "halt(", "write_text(json.dumps(cfg"):
            self.assertNotIn(w, code, w)

    def test_bars_from_today_are_dropped(self):
        def http(url):
            return {"bars": {"SPY": [{"t": "2026-12-11T05:00:00Z", "o": 1, "h": 2, "l": 1, "c": 1.5, "v": 9},
                                     {"t": "2026-12-14T05:00:00Z", "o": 9, "h": 9, "l": 9, "c": 9, "v": 9}]}}
        b = D.bars_alpaca(D.ReadOnly(http=http), ["SPY"], "2026-01-01", DAY.isoformat())
        self.assertEqual([x["date"] for x in b["SPY"]], ["2026-12-11"])


def fake_market(calendar_open=True):
    """A fake broker answering only the briefing's GET paths."""
    syms = U.all_symbols()
    bars = {s: _bars(300, drift=0.0005 * (1 if i % 2 else -1), seed=i, start=50 + i) for i, s in enumerate(syms)}

    def http(url):
        u = urllib.parse.urlparse(url)
        q = dict(urllib.parse.parse_qsl(u.query))
        if u.path == "/v2/stocks/bars":
            return {"bars": {s: [{"t": b["date"] + "T05:00:00Z", **{k: b[k] for k in "ohlcv"}} for b in bars[s]]
                             for s in q["symbols"].split(",") if s in bars}}
        if u.path == "/v2/calendar":
            return [{"date": q["start"], "open": "09:30", "close": "16:00"}] if calendar_open else []
        if u.path == "/v2/stocks/snapshots":
            return {s: {"latestTrade": {"p": bars[s][-1]["c"] * 1.01, "t": DAY.isoformat() + "T12:00:00Z"}}
                    for s in q["symbols"].split(",") if s in bars}
        if u.path == "/v2/options/contracts":
            k = float(q["strike_price_gte"]) / 0.88
            return {"option_contracts": [
                {"symbol": f"{q['underlying_symbols']}C", "type": "call", "strike_price": str(round(k * 1.02)), "expiration_date": "2026-12-18", "open_interest": "500", "open_interest_date": "2026-12-11"},
                {"symbol": f"{q['underlying_symbols']}P", "type": "put", "strike_price": str(round(k * 0.98)), "expiration_date": "2026-12-18", "open_interest": "800", "open_interest_date": "2026-12-11"}]}
        if u.path.startswith("/v1beta1/options/snapshots/"):
            und = u.path.rsplit("/", 1)[1]
            return {"snapshots": {f"{und}C": {"impliedVolatility": 0.2, "greeks": {"gamma": 0.01}},
                                  f"{und}P": {"impliedVolatility": 0.25, "greeks": {"gamma": 0.01}}}}
        raise AssertionError(f"unexpected request {url}")
    return D.ReadOnly(http=http)


class FullBriefing(unittest.TestCase):
    PROTECTED = ["state/strategy_config.json", "state/halt.json", "state/fb46/kill.json", "state/off_switch.json",
                 "02 - Risk Limits.md", "state/reality/approvals.jsonl", "state/reality/approved_limits.json"]

    def _hashes(self):
        return {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() if (ROOT / p).exists() else None for p in self.PROTECTED}

    def _write(self, b):
        with tempfile.TemporaryDirectory() as td:
            t = Path(td)
            with mock.patch.object(R, "STATE", t / "state"), mock.patch.object(R, "NOTES", t / "notes"), \
                    mock.patch.object(R, "LATEST_NOTE", t / "notes" / "00 - Pre-Market Briefing.md"):
                R.write(b, t)
                note = (t / "notes" / f"Briefing {b['date']}.md").read_text()
                js = json.loads((t / "state" / "latest.json").read_text())
                al = (t / "premarket_alert.md").read_text() if (t / "premarket_alert.md").exists() else None
        return note, js, al

    def test_live_like_run(self):
        before = self._hashes()
        b = B.build(day=DAY, api=fake_market(), risk=RISK_OK)
        self.assertEqual(before, self._hashes(), "the briefing changed a strategy, limit, stop or approval file")
        self.assertTrue(b["trading_day"])
        self.assertEqual(b["data_through"], "2026-12-11")
        self.assertTrue(all(t["premarket"] for s, t in b["trend"].items() if t["traded"]))
        self.assertEqual(len(b["options"]["chains"]), 2)
        self.assertTrue(b["options"]["chains"][0]["ok"])
        self.assertTrue(all(r["flow"] is not None for r in b["sectors"]))
        alert_syms = {a["symbol"] for a in b["alerts"]}
        self.assertIn("SPY", alert_syms)
        self.assertNotIn("AAPL", alert_syms)              # the shadow watchlist gets levels, not alerts
        note, js, al = self._write(b)
        for h in ("## 1. Trend", "### Sectors and flows", "### Breadth", "## 2. Key levels", "## 3. Today's events",
                  "## 4. Options positioning (context only)", "## 5. Game plan", "## 6. Price levels to watch", "Context only"):
            self.assertIn(h, note)
        self.assertEqual(set(js["home"]) >= {"date", "headline", "trend", "events", "risk", "watch", "regime"}, True)
        self.assertIn("SPY", al)
        self.assertNotIn("@", al)                           # nothing personal in the issue body

    def test_stopped_risk_layer_means_no_orders(self):
        risk = dict(RISK_OK, stopped=True, reasons=["kill switch tripped"])
        b = B.build(day=DAY, api=fake_market(), risk=risk)
        self.assertTrue(b["game_plan"]["stopped"])
        self.assertTrue(b["game_plan"]["allowed"].startswith("No new orders"))
        self.assertIn("NO new orders", b["headline"])

    def test_holiday_sends_no_alert(self):
        b = B.build(day=DAY, api=fake_market(calendar_open=False), risk=RISK_OK)
        self.assertFalse(b["trading_day"])
        _, _, al = self._write(b)
        self.assertIsNone(al)

    def test_offline_falls_back_to_repo_files_and_says_so(self):
        b = B.build(day=DAY, api=D.ReadOnly(key="", secret=""), offline=True, risk=RISK_OK)
        self.assertTrue(any("repo's price files" in p for p in b["problems"]))
        self.assertEqual(b["options"]["chains"], [])


class GamePlan(unittest.TestCase):
    def test_no_active_strategy_no_plan(self):
        cfg = {"bots": {"long-term": {"mode": "cash", "active": []}, "day-trader": {"mode": "no-trade", "active": [], "shadow": ["orb-pair@v1"]}}}
        g = G.build(DAY, cfg=cfg, last={}, risk=RISK_OK)
        self.assertFalse(any(x["setup"] for x in g["bots"]))
        self.assertIn("No approved", g["bots"][1]["text"])

    def test_month_end_signal_due(self):
        cfg = {"bots": {"long-term": {"mode": "paper", "active": ["core@v1"]}, "day-trader": {}}}
        last = {"date": "2027-01-04", "shadow_signal": {"date": "2026-11-30", "target": {"US": 1.0}}}
        self.assertTrue(G.build(date(2027, 1, 4), cfg=cfg, last=last, risk=RISK_OK)["bots"][0]["setup"])
        last["shadow_signal"]["date"] = "2026-12-31"
        self.assertFalse(G.build(date(2027, 1, 4), cfg=cfg, last=last, risk=RISK_OK)["bots"][0]["setup"])

    def test_stale_bot_run_is_flagged(self):
        cfg = {"bots": {"long-term": {"mode": "paper", "active": ["core@v1"], "since": "2026-12-09T03:37:03Z"}, "day-trader": {}}}
        g = G.build(DAY, cfg=cfg, last={"date": "2026-12-08"}, risk=RISK_OK)
        self.assertTrue(any("older than its current setting" in n for n in g["notes"]))

    def test_revoked_grants_are_dropped(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "a.jsonl"
            p.write_text("\n".join(json.dumps(r) for r in [
                {"id": "GRANT-1", "kind": "grant", "data": {"action": "PROMOTE_STRATEGY_TO_PAPER", "scope": {"bot": "x"}}},
                {"id": "GRANT-2", "kind": "grant", "data": {"action": "PROMOTE_STRATEGY_TO_PAPER", "scope": {"bot": "y"}}},
                {"id": "GRANT-3", "kind": "grant", "data": {"action": "CONNECT_EXTERNAL_SERVICE", "scope": {}}},
                {"id": "REV-1", "kind": "revoke", "data": {"grant_id": "GRANT-1"}}]))
            self.assertEqual([g["id"] for g in G.strategy_grants(p)], ["GRANT-2"])

    def test_real_risk_layer_reads(self):
        r = G.risk_layer()
        self.assertEqual(r["limits"]["MAX_DRAWDOWN"], 0.08)
        self.assertIn("stopped", r)


class Universe(unittest.TestCase):
    def test_traded_symbols(self):
        t = U.traded()
        self.assertIn("SPY", t); self.assertIn("VOO", t); self.assertIn("AAPL", t)
        self.assertEqual(len(U.all_symbols()), len(set(U.all_symbols())))


class HomePanel(unittest.TestCase):
    def test_panel_js(self):
        import shutil
        import subprocess
        node = shutil.which("node")
        js = ROOT / "vault-kit" / "home" / "premarket-panel.test.js"
        if not node or not js.exists():
            self.skipTest("node or the panel test not available")
        r = subprocess.run([node, str(js)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
