"""Financial Brain 63.0: controlled failure scenarios for the historical-decision pipeline.

SYNTHETIC TEST DATA ONLY: invented prices, filings and orders in temporary folders. Nothing here reads the real case
data, places an order or touches the paper bots.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

from tools.fb63 import common as C, fetch as F, simulate as SM  # noqa: E402


def bars(start="2025-09-01", n=60, px=100.0, vol=1_000_000, step=0.0):
    out, d = [], date.fromisoformat(start)
    while len(out) < n:
        if d.weekday() < 5:
            p = px * (1 + step) ** len(out)
            out.append({"date": d.isoformat(), "open": p, "high": p * 1.01, "low": p * 0.99, "close": p, "volume": vol, "adjclose_pit": p})
        d += timedelta(days=1)
    return out


ORDER = {"qty": 33, "price": 100.0, "stop": 85.0}


class MissingPrices(unittest.TestCase):
    def test_no_bar_on_the_execution_day_waits_then_cancels(self):
        rows = [r for r in bars() if r["date"] <= "2025-09-30"]          # nothing after the decision: no session to fill in
        res = SM.run_position(ORDER, rows, [], [], [], "2026-09-30", label="SYNTHETIC")
        self.assertFalse(res["filled"])
        self.assertIn("cancelled", res["why"])

    def test_untradable_opens_are_skipped_for_at_most_five_sessions(self):
        rows = bars(n=60)
        for r in rows:
            if "2025-10-01" <= r["date"] <= "2025-10-02":
                r["open"] = None
        res = SM.run_position(ORDER, rows, [], [], [], rows[-1]["date"], label="SYNTHETIC")
        self.assertTrue(res["filled"])
        self.assertEqual(res["fill"]["date"], "2025-10-03")
        self.assertEqual(res["fill"]["waited_sessions"], 2)


class FutureInformation(unittest.TestCase):
    def test_sec_values_filed_on_or_after_the_cutoff_are_dropped(self):
        cf = {"cik": 1, "facts": {"us-gaap": {"Revenues": {"label": "R", "units": {"USD": [
            {"val": 1, "filed": "2025-09-29", "end": "2024-12-31", "start": "2024-01-01", "form": "10-K"},
            {"val": 2, "filed": "2025-09-30", "end": "2024-12-31", "start": "2024-01-01", "form": "10-K/A"},
            {"val": 3, "filed": "2026-02-20", "end": "2025-12-31", "start": "2025-01-01", "form": "10-K"}]}}}}}
        fb = F.facts_before(cf, C.FACT_CUTOFF)
        self.assertEqual([v["val"] for v in fb["facts"]["us-gaap"]["Revenues"]["units"]["USD"]], [1])
        self.assertEqual(fb["dropped_filed_on_or_after_cutoff"], 2)

    def test_manifest_refuses_a_snapshot_with_a_later_price(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            C.write_csv(t / "prices_X.csv", bars(n=30), F.PRICE_COLS)           # runs into October 2025
            C.write_json(t / "news.json", {"items": [{"created_at": "2025-09-30T21:00:00Z", "headline": "x"}]})
            saved = F.DIR
            try:
                F.DIR = HERE / "data" / "fb63"
                with self.assertRaises(SystemExit) as cm:
                    F.finalize(t)
            finally:
                F.DIR = saved
            self.assertIn("after the decision", str(cm.exception))
            self.assertIn("prices_X.csv", str(cm.exception))
            self.assertIn("news.json", str(cm.exception))

    def test_a_later_split_hidden_in_the_history_is_detected_and_undone(self):
        y = {"rows": [{"date": "2025-09-30", "open": 50, "high": 51, "low": 49, "close": 50, "volume": 100}], "dividends": [], "splits": []}
        lsf = F.later_split_factor(y["rows"], [{"date": "2025-09-30", "close": 200.0}], [])
        self.assertEqual(lsf["factor"], 4.0)                               # Yahoo divided 2025 prices by a later 4-for-1 split
        self.assertEqual(F.freeze_prices(y, lsf["factor"])["rows"][0]["close"], 200.0)
        bad = F.later_split_factor(y["rows"], [{"date": "2025-09-30", "close": 61.0}], [])
        self.assertIsNone(bad["factor"])                                   # 1.22x matches no split: the sources disagree, refuse


class InvalidIdentifier(unittest.TestCase):
    def test_bad_symbol_fails_the_gate_and_the_identity_check(self):
        from tools.fb46 import cro
        from tools.fb63 import research as R
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "02 - Risk Limits.md").write_text("---\nmode: alpaca-paper\nlive_trading_confirmed: false\ncost_bps: 10\ndata_max_age_days: 4\n---\n")
            (t / "strategy_config.json").write_text(json.dumps({"bots": {"research-account": {"mode": "paper", "active": ["cio-research-candidate"]}}}))
            o = {"bot": "research-account", "symbol": "BRK/B$", "side": "buy", "qty": 10, "price": 100.0, "stop": 85.0, "strategy": "cio-research-candidate",
                 "equity": 100000.0, "time": "2025-10-01T13:30:00+00:00", "data_as_of": "2025-09-30", "mode": "paper"}
            g = cro.gate(o, state=t, root=t, data_report={"series": []}, paths={"config": t / "strategy_config.json"})
            self.assertIn("Instrument eligible", g["payload"]["failed"])
        idc = R.identity_check({"symbol_at_decision": "ZZZZ", "cik": None, "name_at_decision": "Nothing Inc"}, {"items": []}, {})
        self.assertFalse(idc["ok"])


class RiskLimit(unittest.TestCase):
    def test_oversized_order_is_rejected_and_the_cio_cannot_approve(self):
        from tools.fb46 import cio, cro
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "02 - Risk Limits.md").write_text("---\nmode: alpaca-paper\nlive_trading_confirmed: false\ncost_bps: 10\ndata_max_age_days: 4\n---\n")
            (t / "strategy_config.json").write_text(json.dumps({"bots": {"research-account": {"mode": "paper", "active": ["cio-research-candidate"]}}}))
            o = {"bot": "research-account", "symbol": "SYNT", "side": "buy", "qty": 400, "price": 100.0, "stop": 85.0, "strategy": "cio-research-candidate",
                 "equity": 100000.0, "time": "2025-10-01T13:30:00+00:00", "data_as_of": "2025-09-30", "mode": "paper"}
            g = cro.gate(o, state=t, root=t, data_report={"series": [{"symbol": "SYNT", "status": "PASS", "issues": []}]},
                         paths={"config": t / "strategy_config.json"})
        self.assertEqual(g["payload"]["decision"], "REJECT")
        self.assertIn("Position size within limits", g["payload"]["failed"])      # 400 x $15 = $6,000 risk > $500
        views = {"fundamental": {"stance": "SUPPORTIVE"}, "technical": {"stance": "SUPPORTIVE"}, "news": {"stance": "NEUTRAL"},
                 "quant": {"stance": "SUPPORTIVE", "validated_edge": True}, "exposure": {"stance": "NEUTRAL"}}
        d = cio.decide(views, g)
        self.assertEqual(d["decision"], "NO TRADE")
        self.assertTrue(d["why"].startswith("the CRO vetoed"))


class AccountingDiscrepancy(unittest.TestCase):
    def test_tampered_ledger_fails_reconciliation(self):
        rows = bars(n=80)
        res = SM.run_position(ORDER, rows, [], [], [], rows[-1]["date"], label="SYNTHETIC")
        self.assertTrue(SM.reconcile(res)["ok"])
        res["ledger"][1]["cash_change"] += 25.0                             # an untraceable $25
        self.assertFalse(SM.reconcile(res)["ok"])


class CorporateActions(unittest.TestCase):
    def test_split_and_dividend_are_booked_on_their_dates(self):
        rows = bars(n=80)
        split_day = rows[40]["date"]
        for r in rows[:40]:                    # as-traded prices: 200 before a 2-for-1 split, 100 after
            for k in ("open", "high", "low", "close"):
                r[k] *= 2
        divs = [{"ex_date": rows[50]["date"], "pay_date": rows[55]["date"], "amount": 0.5, "source": "SYNTHETIC"}]
        o = {"qty": 16, "price": 200.0, "stop": 170.0}
        res = SM.run_position(o, rows, divs, [{"date": split_day, "ratio": 2.0}], [], rows[-1]["date"], label="SYNTHETIC")
        ev = [e["event"] for e in res["ledger"]]
        self.assertIn("split", ev)
        self.assertEqual(res["exit"]["reason"], "horizon end")          # the stop was halved with the split, not hit
        self.assertEqual([e for e in res["ledger"] if e["event"] == "split"][0]["shares_after"], 32)
        self.assertAlmostEqual(res["dividends_received"], 32 * 0.5)
        self.assertTrue(SM.reconcile(res)["ok"])

    def test_forgetting_the_split_would_trigger_a_false_stop(self):
        rows = bars(n=80)
        for r in rows[:40]:
            for k in ("open", "high", "low", "close"):
                r[k] *= 2
        res = SM.run_position({"qty": 16, "price": 200.0, "stop": 170.0}, rows, [], [], [], rows[-1]["date"], label="SYNTHETIC")
        self.assertEqual(res["exit"]["reason"], "stop")                 # the audit's replay with the split would disagree


class Execution(unittest.TestCase):
    def test_order_larger_than_one_percent_of_volume_fills_partially(self):
        rows = bars(n=40, vol=1500)                                          # 1% of 1,500 = 15 shares
        res = SM.run_position(ORDER, rows, [], [], [], rows[-1]["date"], label="SYNTHETIC")
        self.assertTrue(res["fill"]["partial"])
        self.assertEqual(res["fill"]["qty"], 15)

    def test_never_fills_at_the_decision_day_close(self):
        rows = bars(n=40)
        res = SM.run_position(ORDER, rows, [], [], [], rows[-1]["date"], label="SYNTHETIC")
        self.assertGreater(res["fill"]["date"], C.D.isoformat())
        self.assertAlmostEqual(res["fill"]["fill_price"], rows[[r["date"] for r in rows].index(res["fill"]["date"])]["open"] * 1.001)

    def test_gap_through_the_stop_fills_at_the_open(self):
        rows = bars(n=40)
        i = [r["date"] for r in rows].index("2025-10-10")
        rows[i].update(open=70.0, low=69.0, high=72.0, close=71.0)
        res = SM.run_position(ORDER, rows, [], [], [], rows[-1]["date"], label="SYNTHETIC")
        self.assertEqual(res["exit"]["reason"], "stop")
        self.assertAlmostEqual(res["exit"]["price"], 70.0 * 0.999)


class MissingBenchmark(unittest.TestCase):
    def test_benchmark_without_a_matching_fill_is_blocked(self):
        res = SM.run_position(ORDER, [r for r in bars() if r["date"] <= "2025-09-30"], [], [], [], "2026-09-30", label="SYNTHETIC")
        self.assertFalse(res["filled"])
        bench = {"qty": None}
        with self.assertRaises(TypeError):
            SM.run_position(bench, bars(n=40), [], [], [], "2026-09-30", label="SYNTHETIC benchmark")


class Guard(unittest.TestCase):
    def test_the_decision_process_cannot_read_todays_state(self):
        code = ("import sys; sys.path.insert(0, %r)\n"
                "from tools.fb63 import decide\n"
                "decide.install_guard()\n"
                "try:\n    open(%r).read(); print('READ')\nexcept PermissionError as e:\n    print('BLOCKED')\n"
                "try:\n    open(%r).read(); print('SNAP-OK')\nexcept PermissionError:\n    print('SNAP-BLOCKED')\n"
                ) % (str(HERE), str(HERE / "state" / "strategy_config.json"), str(HERE / "data" / "fb63" / "preregistration.json"))
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
        self.assertIn("BLOCKED", r.stdout, r.stderr)
        self.assertIn("SNAP-OK", r.stdout, r.stderr)

    def test_outcome_download_refused_without_a_frozen_decision(self):
        from tools.fb63 import decide
        saved = decide.DEC
        try:
            with tempfile.TemporaryDirectory() as t:
                decide.DEC = Path(t)
                ok, why = decide.verify_decision()
        finally:
            decide.DEC = saved
        self.assertFalse(ok)
        self.assertIn("no decision record", why)


if __name__ == "__main__":
    unittest.main()
