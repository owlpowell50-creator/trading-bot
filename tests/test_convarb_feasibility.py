"""Backlog ticket T-18 (14 Dec 2026): convertible arbitrage feasibility. No trading code; checks the library entry
and the note carry the verdict and never mark the idea as tradable on our accounts."""
import unittest
from pathlib import Path

from tools.loop import catalogue as CAT, hunt as H, library

ROOT = Path(__file__).resolve().parents[1]
NOTE = ROOT / "Feasibility" / "Convertible Arbitrage.md"


class ConvertibleArbitrage(unittest.TestCase):
    def entry(self):
        hits = [e for e in library.full() if e["id"] == "AFLN2011-CONVARB"]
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
        self.assertIn("verdict 14 Dec 2026", e["status"])
        self.assertIn("paid data", e["status"])
        self.assertEqual(e["account"], CAT.NO)
        self.assertTrue(e["limits_fit"].startswith("does NOT fit"))
        self.assertIsNone(e["module"], "feasibility only: no strategy module")
        self.assertIsNotNone(H._excluded(e))
        self.assertNotIn("AFLN2011-CONVARB", [r["id"] for r in H.ranked()])

    def test_data_cost_is_stated_not_bought(self):
        e = self.entry()
        self.assertTrue(e["data_free"].startswith("not free"))
        self.assertIn("$2,000", e["data_free"])

    def test_note_states_the_verdict_and_the_risks(self):
        txt = NOTE.read_text()
        self.assertIn("verdict:", txt.split("---")[1])
        for word in ("Not feasible on our paper accounts", "Testable with paid data", "proxy", "Credit", "Liquidity",
                     "short side", "Crowding", "Alpaca"):
            self.assertIn(word, txt)

    def test_no_trading_code_was_added(self):
        self.assertFalse((ROOT / "tools" / "loop" / "strategies" / "convarb.py").exists())


if __name__ == "__main__":
    unittest.main()
