"""Financial Brain 67.0 (BOT 2): shadow forecasts, the readiness gate, the evaluation framework."""
from __future__ import annotations

import shutil
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from tools.fb66 import contracts as K

ROOT = Path(__file__).resolve().parents[1]


def _dossier(t: str, items=None, ticker="ABC", cik=123):
    ident = dict(K.identity(cik, ticker, t[:10], "ABC Corp", "test"), status="RESOLVED")
    return {"id": f"DOS-CIK{cik:010d}-x", "sha256": "0" * 64, "as_of": K.parse_time(t).isoformat(), "identity": ident, "items": items or [],
            "excluded_after_cutoff": {}, "sec": {"fiscal_year_end": "2025-12-31", "sources": ["test"]}}


BUY = {"spec_decision": "BUY CANDIDATE APPROVED FOR HISTORICAL SIMULATION", "stances": {}, "why": "test", "risk": {"decision": "APPROVE (paper only)", "failed": []}}
NO = {"spec_decision": "NO TRADE", "stances": {}, "why": "test", "risk": {"decision": "REJECT", "failed": ["x"]}}


class Forecasts(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.j = self.d / "f.jsonl"

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_a_timely_call_is_valid_and_a_late_one_is_marked_not_hidden(self):
        from tools.fb67 import forecast as FC
        t = "2026-12-07T21:30:00Z"
        ok = FC.make(BUY, _dossier(t), t, "2027-03-08T21:00:00Z", path=self.j, recorded_at="2026-12-07T21:31:00Z", price_as_of="2026-12-07")
        self.assertTrue(ok["data"]["valid"])
        late = FC.make(BUY, _dossier(t, ticker="XYZ"), t, "2027-03-08T21:00:00Z", path=self.j, recorded_at="2026-12-08T09:00:00Z")
        self.assertFalse(late["data"]["valid"])
        self.assertIn("backdated", " ".join(late["data"]["problems"]))
        from bot.learn.core import Log
        self.assertEqual(len(Log(self.j).load()), 2)                         # both kept

    def test_refuses_an_unverified_identity_or_a_dossier_that_saw_the_future(self):
        from tools.fb67 import forecast as FC
        t = "2026-12-07T21:30:00Z"
        bad = _dossier(t)
        bad["identity"]["status"] = "UNRESOLVED"
        with self.assertRaises(ValueError):
            FC.make(BUY, bad, t, "2027-03-08T21:00:00Z", path=self.j)
        with self.assertRaises(ValueError):
            FC.make(BUY, _dossier("2026-12-06T21:30:00Z"), t, "2027-03-08T21:00:00Z", path=self.j)
        leaky = _dossier(t, items=[{"available_at": "2026-12-08T00:00:00+00:00"}])
        with self.assertRaises(ValueError):
            FC.make(BUY, leaky, t, "2027-03-08T21:00:00Z", path=self.j)
        self.assertFalse(self.j.exists())

    def test_stale_prices_make_the_call_invalid_by_amendment(self):
        from tools.fb67 import forecast as FC, evaluate as EV
        t = "2026-12-07T21:30:00Z"
        r = FC.make(BUY, _dossier(t), t, "2027-03-08T21:00:00Z", path=self.j, recorded_at="2026-12-07T21:31:00Z", price_as_of="2026-11-20")
        self.assertTrue(r["data"]["valid"])                                    # the original record is never edited
        ev = EV.evaluate(self.j)
        self.assertEqual(len(ev["invalid"]), 1)
        self.assertIn("days old", " ".join(ev["invalid"][0]["problems"]))

    def test_restart_does_not_duplicate(self):
        from tools.fb67 import forecast as FC
        from bot.learn.core import Log
        t = "2026-12-07T21:30:00Z"
        a = FC.make(BUY, _dossier(t), t, "2027-03-08T21:00:00Z", path=self.j, recorded_at="2026-12-07T21:31:00Z")
        b = FC.make(BUY, _dossier(t), t, "2027-03-08T21:00:00Z", path=self.j, recorded_at="2026-12-07T21:32:00Z")
        self.assertEqual(a["id"], b["id"])
        self.assertEqual(len(Log(self.j).load()), 1)

    def test_evaluation_counts_everything_and_claims_no_profit(self):
        from tools.fb67 import forecast as FC, evaluate as EV
        from bot.learn.core import Log
        base = datetime(2026, 12, 7, 21, 30, tzinfo=timezone.utc)
        ids = []
        for i, (dec, ex) in enumerate([(BUY, 0.05), (BUY, -0.02), (BUY, 0.01), (NO, None), (BUY, None)]):
            t = (base + timedelta(days=i)).strftime("%Y-%m-%dT%H:%M:%SZ")
            r = FC.make(dec, _dossier(t, ticker=f"T{i}"), t, (base + timedelta(days=90 + i)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                        path=self.j, recorded_at=t)
            ids.append((r["id"], ex, r["data"]["horizon_end"]))
        before = Log(self.j).get(ids[0][0])
        for pid, ex, hz in ids[:3]:
            FC.resolve(pid, 0.10 + ex, 0.10, hz, "test prices", path=self.j)
        ev = EV.evaluate(self.j, as_of="2027-12-31T00:00:00Z")
        self.assertEqual(ev["forecasts"], 5)
        self.assertEqual(ev["abstentions"], 1)
        self.assertEqual(ev["resolved"], 3)
        self.assertEqual(ev["directional_accuracy"], round(2 / 3, 4))
        self.assertEqual(len(ev["missing_outcomes"]), 1)                       # the fifth call's horizon has passed, no outcome
        lo, hi = ev["accuracy_95ci"]
        self.assertLess(lo, 0.5)                                               # 2 of 3 proves nothing
        self.assertIsNone(ev["calibration_brier"])
        self.assertIn("not executable trading profitability", ev["note"])
        self.assertEqual(Log(self.j).get(ids[0][0]), before)                   # a resolution never edits the forecast
        self.assertTrue(ev["chain_intact"])

    def test_an_early_resolution_is_invalid(self):
        from tools.fb67 import forecast as FC, evaluate as EV
        t = "2026-12-07T21:30:00Z"
        r = FC.make(BUY, _dossier(t), t, "2027-03-08T21:00:00Z", path=self.j, recorded_at=t)
        FC.resolve(r["id"], 0.2, 0.1, "2027-01-01T00:00:00Z", "test", path=self.j)
        ev = EV.evaluate(self.j)
        self.assertEqual(ev["resolved"], 0)
        self.assertIn("observed before the horizon ended", ev["invalid"][0]["problems"])


class Gate(unittest.TestCase):
    def test_gate_reads_live_state_and_starts_nothing(self):
        from tools.fb67 import gate as G
        before = sorted(p.name for p in (ROOT / ".github" / "workflows").iterdir())
        r = G.readiness()
        self.assertEqual(r["total"], 12)
        self.assertFalse(r["started"])
        self.assertEqual(sorted(p.name for p in (ROOT / ".github" / "workflows").iterdir()), before)
        by = {i["n"]: i for i in r["items"]}
        self.assertEqual(by[6]["status"], "NOT MET" if not G.WORKFLOW.exists() else "MET")
        from bot.reality import approvals as AP
        self.assertEqual(by[12]["status"] == "MET", bool(AP.valid_grant("START_FORWARD_EXPERIMENT", G.SCOPE)))
        self.assertEqual(r["status"], "READY" if r["met"] == 12 else "BLOCKED")

    def test_stale_contracts_fail_the_identity_requirement(self):
        from tools.fb67 import gate as G
        r = G.readiness(at="2027-06-01T00:00:00Z")
        by = {i["n"]: i for i in r["items"]}
        self.assertEqual(by[2]["status"], "NOT MET")


if __name__ == "__main__":
    unittest.main()


# ------------------------------------------------------------------------------------------------ isolation (INC-71-001)
# No test in this module may write inside the repository: tests/_isolation.py raises at the attempt.
import sys as _sys  # noqa: E402
from pathlib import Path as _P  # noqa: E402
_sys.path.insert(0, str(_P(__file__).resolve().parent))
import _isolation  # noqa: E402
setUpModule, tearDownModule = _isolation.module_guard(__name__)
