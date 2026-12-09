"""Tests for tools/yearsim (the one-year learning simulation). They never write inside the repository."""
import json
import tempfile
import unittest
from pathlib import Path

from bot import data
from bot import strategies as st
from bot.learn import core as LC
from tools.yearsim import daytrade as DT
from tools.yearsim import report as R
from tools.yearsim import sim


def _series(n=900):
    import math
    dates, d = [], 0
    from datetime import date, timedelta
    day = date(2023, 1, 2)
    while len(dates) < n:
        if day.weekday() < 5:
            dates.append(day.isoformat())
        day += timedelta(days=1)
    assets = ["US", "INTL", "BONDS", "LONGBONDS", "REIT", "GOLD", "COMMOD", "CASH"]
    lv = {}
    for k, a in enumerate(assets):
        lv[a] = [100 * math.exp(0.0002 * (k + 1) * i + 0.08 * math.sin(i / (20 + 9 * k))) for i in range(n)]
    return data.Series(dates, lv, {a: 0 for a in assets}, {})


class YearSim(unittest.TestCase):
    def test_data_only_http_refuses_orders(self):
        http = DT.data_only_http("k", "s")
        for m, p in (("POST", "/v2/orders"), ("DELETE", "/v2/orders"), ("GET", "/v2/account"), ("PATCH", "/v2/orders/1")):
            with self.assertRaises(PermissionError):
                http(m, p)
        with self.assertRaises(PermissionError):
            http("POST", "/v2/stocks/bars?symbols=SPY", body={})

    def test_cut_hides_the_future(self):
        s = _series()
        c = sim.cut(s, 500)
        self.assertEqual(len(c.dates), 501)
        self.assertTrue(all(len(v) == 501 for v in c.levels.values()))
        self.assertEqual(c.dates[-1], s.dates[500])

    def test_pit_check_matches_full_series(self):
        s = _series()
        core = st.Core()
        r = sim.bt.run(s, core, start=s.dates[400], cost_bps=10, band=0.0, capital=1.0)
        decs = sim.decisions(s, core, r, 10, start=r.weights_log[0][0])
        self.assertTrue(decs)
        self.assertTrue(sim.pit_check(s, core, decs)["ok"])

    def test_max_dd(self):
        self.assertAlmostEqual(sim.max_dd([1, 1.2, 0.9, 1.3])[0], 0.9 / 1.2 - 1)

    def _doc(self):
        dec = {"date": "2026-02-02", "until": "2026-03-02", "signal_date": "2026-01-30", "picks": ["GOLD"], "scores": {},
               "realized": {}, "trade_value": 0.02, "excess_vs_spy": -0.01, "ret_model": 0.01, "ret_spy": 0.02,
               "best_asset": "US", "picks_in_realized_top3": [], "weights": {"GOLD": 1.0}}
        m = {"total_return": 0.1, "max_dd": -0.09, "max_dd_date": "2026-11-20", "first_8pct_dd": "2026-11-20", "beta": 0.6}
        return {"window": ["2025-12-09", "2026-12-08"], "core": m, "core_double_costs": dict(m), "p_core_beats_spy": 0.2,
                "spy": {"total_return": 0.05, "max_dd": -0.11}, "months": [{"month": "2026-04", "core": 0.0, "spy": 0.05}],
                "attribution": {"GOLD": 0.06, "US": 0.04}, "decisions": [dec],
                "band_effect": {"with_band": 0.1, "without_band": 0.08, "signals": 12, "trades_with_band": 6, "trades_without_band": 11},
                "comparison": {"GEM": {"total_return": 0.05, "max_dd": -0.1}}, "daytrade": None}

    def test_lessons_are_proposed_never_approved(self):
        ls = R.derive_lessons(self._doc())
        self.assertGreaterEqual(len(ls), 8)
        for x in ls:
            self.assertIn(x["status"], ("DISCOVERED", "HYPOTHESIS PROPOSED"))
            self.assertIn(x["category"], LC.CATEGORIES)
            self.assertIn(x["subcategory"], LC.CATEGORIES[x["category"]])
            self.assertIn("no new rules", x["rule"])

    def test_record_is_chained_and_idempotent(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "lessons.jsonl"
            ls = R.derive_lessons(self._doc())
            R.record_lessons(ls, p)
            R.record_lessons(ls, p)
            self.assertEqual(len(p.read_text().strip().split("\n")), len(ls))
            self.assertTrue(R.verify(p)[0])

    def test_note_says_replay_and_not_approved(self):
        doc = self._doc()
        doc.update({"lessons": R.derive_lessons(doc), "generated": "2026-12-09", "rule": R.RULE, "cash": {"total_return": 0.03},
                    "pit_check": {"checked": 1, "mismatches": []}, "regimes": {}, "day_trader_policy": "cash"})
        for k in ("vol", "sharpe", "days_loss_over_2pct"):
            doc["core"][k] = doc["core_double_costs"][k] = 0
            doc["spy"][k] = 0
        doc["spy"].update(max_dd_date="2026-11-20", first_8pct_dd=None)
        txt = R.note(doc)
        self.assertIn("A replay, not trading", txt)
        self.assertIn("None is approved", txt)
        self.assertNotIn("APPROVED)", txt)


if __name__ == "__main__":
    unittest.main()
