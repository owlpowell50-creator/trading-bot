"""Backlog ticket T-19 (14 Dec 2026): capital structure arbitrage feasibility. No trading code; checks the library entry
and the note carry the verdict, point to the existing free proxy, and never mark the idea as tradable on our accounts."""
import unittest
from pathlib import Path

from tools.loop import catalogue as CAT, hunt as H, library

ROOT = Path(__file__).resolve().parents[1]
NOTE = ROOT / "Feasibility" / "Capital Structure Arbitrage.md"
ID = "YU2006-CAPSTRUCT"


class CapitalStructureArbitrage(unittest.TestCase):
    def entry(self):
        hits = [e for e in library.full() if e["id"] == ID]
        self.assertEqual(len(hits), 1)
        return hits[0]

    def test_entry_has_every_field_and_a_known_family_and_grade(self):
        e = self.entry()
        self.assertFalse(set(CAT.FIELDS) - set(e))
        self.assertIn(e["family"], CAT.FAMILIES)
        self.assertIn(e["grade"], CAT.GRADES)

    def test_verdict_is_recorded_and_it_never_reaches_the_shortlist(self):
        e = self.entry()
        self.assertTrue(e["status"].startswith("out of scope"))
        self.assertIn("verdict 14 Dec 2026 (T-19)", e["status"])
        self.assertIn("paid data", e["status"])
        self.assertEqual(e["account"], CAT.NO)
        self.assertTrue(e["limits_fit"].startswith("does NOT fit"))
        self.assertIsNone(e["module"], "feasibility only: no strategy module")
        self.assertIsNotNone(H._excluded(e))
        self.assertNotIn(ID, [r["id"] for r in H.ranked()])

    def test_data_cost_is_stated_and_the_free_proxy_exists_in_the_library(self):
        e = self.entry()
        self.assertTrue(e["data_free"].startswith("not free"))
        self.assertIn("$2,000", e["data_free"])
        ids = library.by_id()
        for other in e["overlap"]:
            self.assertIn(other, ids, "overlap must point to a real library entry")
        self.assertIn("GZ2012-CREDIT-LEAD", e["status"])
        self.assertEqual(ids["GZ2012-CREDIT-LEAD"]["module"], "credit_lead")

    def test_note_states_the_verdict_and_the_risks(self):
        txt = NOTE.read_text()
        self.assertIn("verdict:", txt.split("---")[1])
        for word in ("Not feasible on our paper accounts", "Testable with paid data", "GZ2012-CREDIT-LEAD",
                     "Non-convergence", "Model risk", "Short side", "Alpaca", "$2,000", "Sharpe ratio of **0.75**"):
            self.assertIn(word, txt)

    def test_no_trading_code_was_added(self):
        strategies = ROOT / "tools" / "loop" / "strategies"
        self.assertFalse(any(p.stem.startswith(("capstruct", "capital_structure")) for p in strategies.glob("*.py")))


if __name__ == "__main__":
    unittest.main()
