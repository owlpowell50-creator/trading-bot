"""Financial Brain 64.0-65.0: protocol, selection order, freezing, licensed-data stripping, the 63.1 status checks."""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from datetime import date
from pathlib import Path

from tools.fb64 import protocol as PR

ROOT = Path(__file__).resolve().parents[1]


class Protocol(unittest.TestCase):
    def test_cohorts_are_chronological_and_purged(self):
        from tools.fb631 import strategy as ST
        a, b, c = (PR.COHORTS[k]["dates"] for k in "ABC")
        self.assertLess(ST.horizon_end(date.fromisoformat(a[-1])), b[0])
        self.assertLess(ST.horizon_end(date.fromisoformat(b[-1])), c[0])
        fb631 = json.loads((ROOT / "data/fb631/protocol.json").read_text())["decision_dates"]
        self.assertFalse(set(a + b + c) & set(fb631), "FB64 dates must not repeat FB63.1's")

    def test_at_most_100_cases_and_two_sectors_ineligible_with_a_reason(self):
        n = sum(len(PR.cases_of(k)) for k in PR.COHORTS)
        self.assertLessEqual(n, 100)
        self.assertEqual(len(PR.SECTORS), 11)
        self.assertEqual(set(PR.INELIGIBLE), {"XLF", "XLRE"})
        from tools.fb63 import fetch as FX
        mapped = {etf for _, _, etf in FX.SECTOR_ETF}
        self.assertEqual(mapped, set(PR.SECTORS) - set(PR.INELIGIBLE))     # every eligible sector exists in BOT 3's SIC map

    def test_selection_order_is_fixed_by_the_ticker_list_alone(self):
        from tools.fb64 import select as SE
        k1 = SE.order_key("2019-06-28", "XLK", "AAPL")
        self.assertEqual(k1, SE.order_key("2019-06-28", "XLK", "AAPL"))
        self.assertNotEqual(k1, SE.order_key("2019-06-28", "XLV", "AAPL"))
        self.assertNotEqual(k1, SE.order_key("2019-12-31", "XLK", "AAPL"))

    def test_the_question_and_the_expected_result_are_written_before_selection(self):
        b = PR.body()
        self.assertIn("H-FB64-1", b["pre_registered"])
        self.assertIn("expected to approve no buy", b["pre_registered"]["expected_decisions"])
        self.assertIn("using cohort B to tune anything", b["not_allowed"])


class Freezing(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.saved = (PR.DATA, PR.PROTO, PR.REGISTRY)
        PR.DATA, PR.PROTO, PR.REGISTRY = self.tmp / "data", self.tmp / "data" / "protocol.json", self.tmp / "registry.jsonl"

    def tearDown(self):
        PR.DATA, PR.PROTO, PR.REGISTRY = self.saved
        shutil.rmtree(self.tmp)

    def test_freeze_once_and_detect_changes(self):
        b = PR.freeze()
        self.assertTrue(PR.check()["ok"])
        with self.assertRaises(SystemExit):
            PR.freeze()
        P = json.loads(PR.PROTO.read_text())
        P["cohorts"]["B"]["dates"].append("2022-06-30")                     # a silent edit after the freeze
        PR.PROTO.write_text(json.dumps(P))
        self.assertFalse(PR.check()["config_intact"])
        self.assertEqual(PR.registry()[-1]["body"]["kind"], "protocol_frozen")
        from tools.fb46.common import chain_verify
        self.assertTrue(chain_verify(PR.REGISTRY)[0])
        self.assertEqual(b["quant_source_sha256"]["trades.jsonl.gz"], PR.sha_file(ROOT / "data/fb631/strategy/trades.jsonl.gz"))

    def test_decision_code_cannot_be_amended(self):
        PR.freeze()
        with self.assertRaises(SystemExit):
            PR.amend(["tools/fb631/strategy.py"], "engineering", "x", "y")


class Licensed(unittest.TestCase):
    def test_strip_removes_only_raw_prices(self):
        from tools.fb64 import pipeline as PL
        tmp = Path(tempfile.mkdtemp())
        try:
            base = tmp / "data" / "fb64"
            for sub in ("snapshot", "outcome"):
                d = base / "cases" / "FB64-A-2017-03-31-XLK" / sub
                d.mkdir(parents=True)
                (d / "prices_AAPL.csv").write_text("x")
                (d / "MANIFEST.json").write_text("{}")
            (base / "cases" / "FB64-A-2017-03-31-XLK" / "snapshot" / "sec_companyfacts.json.gz").write_text("x")
            gone = PL.strip_licensed(base)
            self.assertEqual(len(gone), 2)
            left = sorted(p.name for p in base.rglob("*") if p.is_file())
            self.assertEqual(left, ["MANIFEST.json", "MANIFEST.json", "sec_companyfacts.json.gz"])
        finally:
            shutil.rmtree(tmp)

    def test_pipeline_refuses_bot3_modules_pointed_at_another_folder(self):
        import os
        from tools.fb631 import cohort as CO
        from tools.fb64 import pipeline as PL
        if str(CO.DATA) == str(PR.DATA):
            self.skipTest("this process already points BOT 3's pipeline at data/fb64")
        old = os.environ.get("FB631_DATA")
        try:
            with self.assertRaises(SystemExit):
                PL.env()
        finally:
            if old is None:
                os.environ.pop("FB631_DATA", None)
            else:
                os.environ["FB631_DATA"] = old


class Status631(unittest.TestCase):
    def test_the_preserved_63_0_case_is_intact(self):
        from tools.fb64 import status631 as S
        r = S.preserved_63_0()
        self.assertTrue(r["intact"], r["changed_or_missing"])
        self.assertGreater(r["files_checked"], 20)

    def test_spac_values_come_from_bot1_and_differ_from_the_shell(self):
        from tools.fb64 import status631 as S
        r = S.spac()
        self.assertTrue(r["ok"])
        self.assertEqual(r["first_filed"]["value"], 3202748)
        self.assertEqual(r["latest_before_decision"]["value"], -102493000)


if __name__ == "__main__":
    unittest.main()
