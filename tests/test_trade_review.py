"""Tests for the trade review agent (tools/trade_review). Synthetic trades are labelled SYN-* and are never
presented as real ones; real-record tests read the bots' own state files."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

from tools.trade_review import core as C  # noqa: E402
from tools.trade_review import __main__ as CLI  # noqa: E402


def syn(i, side="LONG", entry=100.0, exit=99.0, qty=10, risk=10.0, et="2026-11-20T15:00:00Z", xt="2026-11-20T16:00:00Z", **kw):
    t = C.Trade(id=f"SYN-{i}", account="synthetic", bot="day-trader", symbol=kw.pop("symbol", "SPY"), side=side, qty=qty,
                entry=entry, exit=exit, entry_time=et, exit_time=xt, pnl=0.0, source="synthetic test", risk=risk, **kw)
    t.pnl = t.gross_pnl
    return t


class Accounting(unittest.TestCase):
    def test_long_and_short_pnl(self):
        self.assertAlmostEqual(syn(1, "LONG", 100, 103, 10).gross_pnl, 30)
        self.assertAlmostEqual(syn(2, "SHORT", 100, 103, 10).gross_pnl, -30)
        self.assertAlmostEqual(syn(3, "SHORT", 100, 97, 10).gross_pnl, 30)

    def test_r_multiple(self):
        self.assertAlmostEqual(syn(1, "LONG", 100, 98, 10, risk=20).r, -1.0)

    def test_real_trades_match_price_times_quantity(self):
        for t in C.day_trades():
            self.assertAlmostEqual(t.gross_pnl, t.pnl, delta=0.05, msg=t.id)

    def test_real_total_equals_broker_round_trips(self):
        rec = json.loads((C.STATE / "daytrade_reconcile.json").read_text())
        self.assertAlmostEqual(sum(t.pnl for t in C.day_trades()), rec["broker_round_trip_pnl"], places=2)

    def test_chronological_and_last_n(self):
        T = C.day_trades()
        self.assertEqual([t.exit_time for t in T], sorted(t.exit_time for t in T))
        last = C.last_n(T, 20)
        self.assertEqual(len(last), min(20, len(T)))
        self.assertEqual(last[-1].exit_time, T[-1].exit_time)

    def test_every_real_trade_linked_to_its_decision(self):
        self.assertTrue(all(t.decision_id for t in C.day_trades()))

    def test_long_term_fifo(self):
        J = [{"kind": "fill", "data": {"bot": "long-term", "symbol": "X", "side": "buy", "qty": 10, "price": 10.0, "filled_at": "2026-11-01T15:00:00Z"}},
             {"kind": "fill", "data": {"bot": "long-term", "symbol": "X", "side": "buy", "qty": 10, "price": 12.0, "filled_at": "2026-11-02T15:00:00Z"}},
             {"kind": "fill", "data": {"bot": "long-term", "symbol": "X", "side": "sell", "qty": 15, "price": 11.0, "filled_at": "2026-11-03T15:00:00Z"}}]
        T = C.long_term_trades(J)
        self.assertEqual([round(t.pnl, 6) for t in T], [10.0, -5.0])


class Execution(unittest.TestCase):
    def test_slippage_sign(self):
        self.assertAlmostEqual(syn(1, "LONG", 100, 98.9, 10, stop=99.0, how="stopped out").exit_slippage, 1.0)
        self.assertAlmostEqual(syn(2, "SHORT", 100, 101.1, 10, stop=101.0, how="stopped out").exit_slippage, 1.0)
        self.assertAlmostEqual(syn(3, "LONG", 100, 102.1, 10, target=102.0, how="hit target").exit_slippage, -1.0)
        self.assertIsNone(syn(4).exit_slippage)

    def test_overnight_uses_new_york_dates(self):
        self.assertFalse(syn(1, et="2026-11-20T20:30:00Z", xt="2026-11-20T20:55:00Z").overnight)   # 15:30 -> 15:55 NY
        self.assertTrue(syn(2, et="2026-11-20T20:30:00Z", xt="2026-11-21T14:35:00Z").overnight)


class Judgement(unittest.TestCase):
    def test_a_normal_loss_is_not_a_mistake(self):
        T = [syn(i, "LONG", 100, 99, 10, risk=10, et=f"2026-12-0{i}T15:00:00Z", xt=f"2026-12-0{i}T16:00:00Z") for i in range(1, 6)]
        self.assertEqual([m["key"] for m in C.mistakes(T)], [])

    def test_overnight_and_beyond_plan_are_flagged(self):
        T = [syn(1, "LONG", 100, 96, 10, risk=10, et="2026-11-24T14:50:00Z", xt="2026-11-25T14:42:00Z")]
        keys = [m["key"] for m in C.mistakes(T)]
        self.assertIn("carried-overnight", keys)
        self.assertIn("loss-beyond-plan", keys)

    def test_biases_need_evidence(self):
        T = [syn(i, et=f"2026-12-0{i}T15:00:00Z", xt=f"2026-12-0{i}T16:00:00Z") for i in range(1, 4)]
        v = {b["pattern"]: b["verdict"] for b in C.behaviour(T)}
        for b in ("Overconfidence", "Recency bias", "Loss aversion"):
            self.assertEqual(v[b], "INSUFFICIENT EVIDENCE")

    def test_regime_pattern_is_not_reported_when_capping_removes_it(self):
        rc = C.regime_check(C.last_n(C.day_trades()))
        self.assertIsNotNone(rc)
        self.assertEqual(rc["supported"], rc["with_avg_r_capped"] - rc["against_avg_r_capped"] >= 0.25)

    def test_hindsight_guard(self):
        J = [{"kind": "opportunity", "id": "SK-2026-12-01-AAA-1000~OPP", "data": {"r": 3.0, "outcome": "target", "skip_reason": "time machine: x",
              "reasonable": "yes: the written rule called for this skip"}},
             {"kind": "opportunity", "id": "SK-2026-12-02-BBB-1000~OPP", "data": {"r": -1.0, "outcome": "stop", "skip_reason": "manual",
              "reasonable": "no: the rule did not call for this skip"}}]
        m = C.missed(J)
        self.assertEqual([x["id"] for x in m["valid_missed"]], ["SK-2026-12-02-BBB-1000~OPP"])   # the +3R winner is not 'missed'

    def test_exactly_three_complete_rules(self):
        T = C.last_n(C.day_trades())
        R = C.rules(T, C.mistakes(T))
        self.assertEqual(len(R), 3)
        for r in R:
            for k in ("problem", "supporting_trades", "change", "condition", "mechanism", "tradeoff", "metric", "validation"):
                self.assertTrue(r[k] or r[k] == [], (r["id"], k))


class Memory(unittest.TestCase):
    def test_ids_stable_and_future_occurrences_counted(self):
        a = syn(1, "LONG", 100, 96, 10, risk=10, et="2026-11-24T14:50:00Z", xt="2026-11-25T14:42:00Z")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "m.json"
            m1 = C.update_memory(C.mistakes([a]), [a], "2026-11-26", p)
            p.write_text(json.dumps(m1))
            b = syn(2, "LONG", 100, 96, 10, risk=10, et="2026-12-01T14:50:00Z", xt="2026-12-02T14:42:00Z")
            m2 = C.update_memory(C.mistakes([a, b]), [a, b], "2026-12-03", p)
        self.assertEqual(m1["mistakes"]["carried-overnight"]["id"], m2["mistakes"]["carried-overnight"]["id"])
        self.assertEqual(m2["mistakes"]["carried-overnight"]["future_occurrences"], ["SYN-2"])


class Safety(unittest.TestCase):
    def test_no_order_paths(self):
        src = "".join(p.read_text() for p in (HERE / "tools" / "trade_review").glob("*.py"))
        for bad in ("submit_order", "place_order", "/v2/orders", "alpaca_trade_api", "requests.post", "urlopen", "strategy_config.set"):
            self.assertNotIn(bad, src)

    def test_report_builds_from_real_records(self):
        md, js = CLI.build(20)
        self.assertIn("Three personalized rules", md)
        self.assertEqual(len(js["rules"]), 3)
        self.assertEqual(js["last_n"], 20)


if __name__ == "__main__":
    unittest.main()
