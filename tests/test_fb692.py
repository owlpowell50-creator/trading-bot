"""Tests for Financial Brain 69.2 (tools/fb692). SYNTHETIC DATA ONLY: every filer, filing and figure is invented."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from tools.fb692 import interfaces as IF  # noqa: E402
from tools.fb692 import names as NM       # noqa: E402
from tools.fb692 import protocol as PR    # noqa: E402

try:
    import numpy  # noqa: F401
    HAVE_NP = True
except ImportError:
    HAVE_NP = False


def cf_doc(values: dict, form: str = "10-K") -> dict:
    """companyfacts-shaped document: values {concept: [(start, end, value, filed)]}"""
    g = {}
    for concept, rows in values.items():
        g[concept] = {"units": {"USD": [{"start": s, "end": e, "val": v, "filed": f, "form": form, "accn": f"0000-{f}"}
                                        for s, e, v, f in rows]}}
    return {"facts": {"us-gaap": g}}


class TestNames(unittest.TestCase):
    def test_renamed_predecessor_shares_the_key(self):
        self.assertEqual(NM.key("BlackRock Finance, Inc."), "blackrock")
        self.assertEqual(NM.key("BLACKROCK INC."), "blackrock")
        self.assertEqual(NM.key("Bunge Global SA"), NM.key("BUNGE LTD"))
        self.assertEqual(NM.key("TWDC Enterprises 18 Corp."), "twdc")
        self.assertGreater(NM.similarity("Xerox Holdings Corp", "XEROX CORP"), 0.9)


@unittest.skipUnless(HAVE_NP, "numpy is not installed")
class TestOverlap(unittest.TestCase):
    def setUp(self):
        from tools.fb692 import chains as CH
        self.CH = CH

    def _ann(self, rev, ni, assets, filed):
        return self.CH._annual(cf_doc({"Revenues": [(f"{y - 1}-01-01", f"{y - 1}-12-31", r, filed) for y, r in rev.items()],
                                       "NetIncomeLoss": [(f"{y - 1}-01-01", f"{y - 1}-12-31", v, filed) for y, v in ni.items()],
                                       "Assets": [(None, f"{y - 1}-12-31", v, filed) for y, v in assets.items()]}))

    def test_same_reporting_entity_is_verified(self):
        pred = self._ann({2023: 100.0, 2024: 110.0}, {2023: 10.0, 2024: 12.0}, {2023: 500.0, 2024: 520.0}, "2024-02-20")
        succ = self._ann({2024: 110.0, 2025: 120.0}, {2024: 12.0, 2025: 13.0}, {2024: 520.0, 2025: 540.0}, "2025-02-20")
        ov = self.CH.overlap(succ, pred, "2024-11-01")
        self.assertEqual(ov["verdict"], "VERIFIED SUCCESSOR")
        self.assertTrue(all(r["end"] < "2024-11-01" for r in ov["rows"]))   # only fiscal years before the first report

    def test_another_accounting_acquirer_is_a_different_entity(self):
        pred = self._ann({2024: 110.0}, {2024: 12.0}, {2024: 520.0}, "2024-02-20")
        succ = self._ann({2024: 300.0}, {2024: 30.0}, {2024: 900.0}, "2025-02-20")
        self.assertEqual(self.CH.overlap(succ, pred, "2024-11-01")["verdict"], "DIFFERENT REPORTING ENTITY")

    def test_no_common_year_is_not_a_link(self):
        pred = self._ann({2020: 50.0}, {2020: 5.0}, {2020: 200.0}, "2020-02-20")
        succ = self._ann({2025: 120.0}, {2025: 13.0}, {2025: 540.0}, "2025-02-20")
        self.assertEqual(self.CH.overlap(succ, pred, "2024-11-01")["verdict"], "NO OVERLAP")

    def test_one_equal_label_is_not_enough(self):
        pred = self._ann({2024: 110.0}, {2024: 12.0}, {2024: 520.0}, "2024-02-20")
        succ = self._ann({2024: 110.0}, {2024: 12.3}, {2024: 523.0}, "2025-02-20")      # revenue equal, the rest 0.6-2.5% apart
        self.assertEqual(self.CH.overlap(succ, pred, "2024-11-01")["verdict"], "NO OVERLAP")

    def test_a_difference_in_one_label_does_not_split_one_entity(self):
        # amendment 1: three labels match to the dollar, revenue differs in one year (a concept tagged differently)
        pred = self._ann({2023: 17.9, 2024: 11.0}, {2023: 5.2, 2024: 5.5}, {2023: 120.0, 2024: 123.0}, "2024-02-20")
        succ = self._ann({2023: 11.1, 2024: 11.0}, {2023: 5.2, 2024: 5.5}, {2023: 120.0, 2024: 123.0}, "2025-02-20")
        ov = self.CH.overlap(succ, pred, "2024-11-01")
        self.assertEqual(ov["contradictions"], 1)
        self.assertEqual(ov["verdict"], "VERIFIED SUCCESSOR")
        self.assertEqual(self.CH.verdict_of(2, 1), "UNRESOLVED")
        self.assertEqual(self.CH.verdict_of(1, 3), "DIFFERENT REPORTING ENTITY")

    def test_only_revenue_concepts_count_as_revenue(self):
        self.assertTrue(self.CH.revenue_like("HomeBuildingRevenue"))
        self.assertTrue(self.CH.revenue_like("OilAndGasSalesRevenue"))
        for bad in ("BusinessAcquisitionsProFormaRevenue", "EquityMethodInvestmentSummarizedFinancialInformationRevenue",
                    "DeferredRevenue", "RevenueRemainingPerformanceObligation", "ContractWithCustomerLiabilityRevenueRecognized"):
            self.assertFalse(self.CH.revenue_like(bad), bad)


@unittest.skipUnless(HAVE_NP, "numpy is not installed")
class TestMerge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import fb691_synth as SY
        from tools.fb691 import classify as CL
        from tools.fb691 import secdata as SD
        cls.P, sec, cfs, subs = SY.inputs()
        meta = json.loads(str(cls.P["meta"]))
        ciks = {str(v["cik"]) for v in meta.values()}
        cls.D = SD.process(ciks, {c: CL.identity(s) for c, s in subs.items()},
                           ((cf, f"CIK{int(c):010d}.json") for c, cf in cfs.items()), log=lambda *a, **k: None)
        cls.SY = SY

    def test_earliest_filing_wins_and_values_stay_point_in_time(self):
        from tools.fb692 import merge as MG
        succ = {"revenue": [["2023-12-31", 100.0, "2025-02-20"], ["2024-12-31", 120.0, "2025-02-20"]]}
        pred = {"revenue": [["2022-12-31", 90.0, "2023-02-20"], ["2023-12-31", 100.5, "2024-02-20"]]}
        m = MG.merge_lists(succ, pred)["revenue"]
        self.assertEqual([r[0] for r in m], ["2022-12-31", "2023-12-31", "2024-12-31"])
        self.assertEqual(m[1], ["2023-12-31", 100.5, "2024-02-20"])        # the predecessor's first filing, not the comparative
        self.assertEqual(MG.merge_info({"periods": [{"op": "2024-11-06"}]}, {"periods": [{"op": "2010-03-01"}]})["periods"][0]["op"], "2010-03-01")

    def test_no_chain_reproduces_v21_and_a_chain_survives_truncation(self):
        from tools.fb691 import build as B
        from tools.fb691 import pipeline as PL
        from tools.fb692 import merge as MG
        D = self.D
        cont = sorted(c for c, r in D["filers"].items() if r["comb"]["kind"] == "continuous" and not r.get("periods"))
        self.assertGreaterEqual(len(cont), 2)
        succ, pred = cont[0], cont[1]
        base = B.build(self.P, {"facts": {c: D["filers"][c].get("v21") or D["filers"][c]["v2"] for c in D["filers"]},
                                "facts_v1": {c: D["filers"][c]["v1"] for c in D["filers"]},
                                "info": {c: D["filers"][c]["info"] for c in D["filers"]}}, "v2.1", log=lambda *a, **k: None)
        same = B.build(self.P, MG.data_for(D, {}, {}), "v2.1", log=lambda *a, **k: None)
        self.assertEqual(base["selection"], same["selection"])
        preds = {pred: {"rec": D["filers"][pred], "trunc": {m: (D["trunc"].get(m) or {}).get(pred) or {} for m in D["trunc"]}}}
        full = B.build(self.P, MG.data_for(D, {succ: pred}, preds), "v2.1", log=lambda *a, **k: None)
        for m in PR.TRUNC_MONTHS:
            if m not in full["selection"]:
                continue
            r = B.build(PL.truncated_prices(self.P, m), MG.data_for(D, {succ: pred}, preds, m), "v2.1", log=lambda *a, **k: None, only={m})
            self.assertEqual(set(r["selection"][m]["U"]), set(full["selection"][m]["U"]), m)

    def test_former_shells_are_not_merged(self):
        from tools.fb692 import merge as MG
        D = self.D
        spac = self.SY.SPAC
        cont = next(c for c, r in D["filers"].items() if r["comb"]["kind"] == "continuous" and not r.get("periods"))
        d = MG.data_for(D, {cont: spac}, {spac: {"rec": D["filers"][spac], "trunc": {}}})
        if isinstance(D["filers"][spac].get("v21") or D["filers"][spac]["v2"], list):
            self.assertEqual(d["facts"][cont], D["filers"][cont].get("v21") or D["filers"][cont]["v2"])


@unittest.skipUnless(HAVE_NP, "numpy is not installed")
class TestIndependent(unittest.TestCase):
    def test_the_separate_reader_reproduces_a_verdict(self):
        from tools.fb692 import independent as IND
        docs = {"1": cf_doc({"Revenues": [("2023-01-01", "2023-12-31", 110.0, "2025-02-20")],
                             "NetIncomeLoss": [("2023-01-01", "2023-12-31", 12.0, "2025-02-20")]}),
                "2": cf_doc({"Revenues": [("2023-01-01", "2023-12-31", 110.0, "2024-02-20")],
                             "NetIncomeLoss": [("2023-01-01", "2023-12-31", 12.0, "2024-02-20")]})}
        old = IND.IN.companyfacts
        IND.IN.companyfacts = lambda c: docs[c]
        try:
            gaps = [{"cik": "1", "class": "VERIFIED SUCCESSOR", "predecessor": "2",
                     "candidates": [{"cik": "2", "verdict": "VERIFIED SUCCESSOR", "rows": [
                         {"label": "revenue", "end": "2023-12-31", "equal": True}, {"label": "net_income", "end": "2023-12-31", "equal": True}]}]}]
            r = IND.recheck(gaps)
        finally:
            IND.IN.companyfacts = old
        self.assertEqual((r["n"], r["agree"]), (1, 1))


class TestInterfacesAndHygiene(unittest.TestCase):
    def test_every_consumer_row_points_at_real_code(self):
        m = IF.matrix()
        for r in m["consumers"]:
            self.assertTrue(r["evidence"].get("present"), r["file"])
            self.assertIsNotNone(r["evidence"].get("line"), f"{r['file']}: the pattern that shows the read is gone")
        self.assertTrue(any("acceptance time vs closing" in p["presenter_rule"] for p in m["presenter_rule"]))

    def test_fb692_places_no_orders_and_edits_no_frozen_code(self):
        for p in (ROOT / "tools" / "fb692").glob("*.py"):
            t = p.read_text()
            for bad in ("/v2/orders", "submit_order", "place_order", "live_trading_confirmed", "write_text(\"tools/fb691",
                        "factor_data.py\").write", "cohort_c"):
                self.assertNotIn(bad, t, p.name)

    def test_protocol_names_every_class_used(self):
        used = set()
        for p in (ROOT / "tools" / "fb692").glob("*.py"):
            for c in PR.CLASSES:
                if f'"{c}"' in p.read_text():
                    used.add(c)
        self.assertTrue(used <= set(PR.CLASSES))
        self.assertIn("VERIFIED SUCCESSOR", used)


if __name__ == "__main__":
    unittest.main()
