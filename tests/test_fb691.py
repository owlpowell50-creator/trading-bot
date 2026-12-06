"""Financial Brain 69.1: the SPAC / shell identity repair of FB40's data, point-in-time safety, and the Phase 7 checks.

REAL SEC DATA where a test says NuScale (state/reality/pit/CIK0001822966.json: PROJECT REALITY's point-in-time copy of
EDGAR, public domain); SYNTHETIC DATA everywhere else (tests/fb691_synth.py). Nothing here places an order.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "tests"))
try:
    import numpy  # noqa: F401
    HAVE_NP = True
except ImportError:            # the bots' bare Python 3.11: FB40's data code needs numpy
    HAVE_NP = False
NEEDS_NP = unittest.skipUnless(HAVE_NP, "needs numpy (tools/factor_data.py, the research environment)")
NUSCALE = HERE / "state" / "reality" / "pit" / "CIK0001822966.json"


def ident(events=(), former=(), name="OPERATING CO", sic="3600", filings=None, ipo=None):
    return {"cik": 1, "name": name, "sic": sic, "former_names": list(former), "filings": filings or {},
            "events_506": list(events), "process_forms": [], "ipo_prospectus": ipo}


class TestClassify(unittest.TestCase):
    """The five classes from EDGAR evidence (standard library only)."""

    def setUp(self):
        from tools.fb691 import classify as CL
        self.CL = CL

    def test_506_gives_closing_and_public_time(self):
        c = self.CL.combination(ident([{"accession": "a", "report_date": "2022-04-29", "accepted": "2022-05-05T20:31:57Z", "items": "5.06"}]))
        self.assertEqual((c["kind"], c["basis"], c["closing"], c["known_at"]), ("combined", "8-K 5.06", "2022-04-29", "2022-05-05T20:31:57Z"))

    def test_an_amended_8k_is_the_same_combination(self):
        ev = [{"accession": "a", "report_date": "2022-04-29", "accepted": "2022-05-05T20:00:00Z", "items": "5.06"},
              {"accession": "b", "report_date": "2022-04-29", "accepted": "2022-05-20T20:00:00Z", "items": "5.06,9.01"}]
        c = self.CL.combination(ident(ev))
        self.assertEqual((c["closing"], c["known_at"], c["notes"]), ("2022-04-29", "2022-05-05T20:00:00Z", []))

    def test_the_latest_of_two_shell_status_changes_is_the_closing(self):
        ev = [{"accession": "a", "report_date": "2010-03-01", "accepted": "2010-03-03T20:00:00Z", "items": "5.06"},
              {"accession": "b", "report_date": "2021-08-10", "accepted": "2021-08-12T20:00:00Z", "items": "5.06"}]
        c = self.CL.combination(ident(ev))
        self.assertEqual(c["closing"], "2021-08-10")
        self.assertIn("2 shell-status changes", c["notes"][0])
        self.assertEqual(self.CL.combination(ident(ev), at="2015-01-01")["closing"], "2010-03-01")   # as known in 2015

    def test_evidence_after_the_cutoff_is_invisible(self):
        ev = [{"accession": "a", "report_date": "2022-04-29", "accepted": "2022-05-05T20:31:57Z", "items": "5.06"}]
        spac = [{"name": "SPRING VALLEY ACQUISITION CORP.", "from": "2020-09-02", "to": "2022-04-29"}]
        self.assertEqual(self.CL.combination(ident(ev, spac), at="2021-06-30")["kind"], "shell")      # SPAC name in use
        self.assertEqual(self.CL.combination(ident(ev), at="2021-06-30")["kind"], "continuous")        # nothing public yet
        self.assertEqual(self.CL.combination(ident(ev, spac), at="2022-05-06")["basis"], "8-K 5.06")

    def test_rename_date_is_weaker_evidence(self):
        F = {"q1": ["10-Q", "2020-09-30", "2020-11-10T20:00:00Z", "2020-11-10"]}
        c = self.CL.combination(ident(former=[{"name": "XYZ ACQUISITION CORP", "from": "2020-01-01", "to": "2021-07-01"}], filings=F))
        self.assertEqual((c["kind"], c["basis"], c["closing"]), ("combined", "rename date (weaker)", "2021-07-01"))

    def test_an_acquisition_vehicle_is_not_a_shell(self):
        """Amendment 5 (real case: Petco Health & Wellness, formerly PET Acquisition LLC, IPO Jan 2021): no periodic
        report under the acquisition-like name, so the name is not evidence of a public shell."""
        F = {"s1": ["S-1", None, "2020-12-04T20:00:00Z", "2020-12-04"], "p": ["424B4", None, "2021-01-14T20:00:00Z", "2021-01-14"]}
        c = self.CL.combination(ident(former=[{"name": "PET Acquisition LLC", "from": "2020-10-02", "to": "2021-01-11"}], filings=F))
        self.assertEqual(c["kind"], "continuous")
        self.assertIn("acquisition vehicle", c["notes"][0])

    def test_never_combined_blank_check_is_a_shell(self):
        self.assertEqual(self.CL.combination(ident(name="ABC CAPITAL CORP", sic="6770"))["kind"], "shell")
        self.assertEqual(self.CL.combination(ident(name="ABC ACQUISITION CORP"))["kind"], "shell")

    def test_report_period_not_filing_date_decides(self):
        """A 10-K filed AFTER the closing for a year that ended before it is the shell's report (BOT 3's filing-date
        rule would call it the registrant's)."""
        comb = {"kind": "combined", "closing": "2022-02-15"}
        F = {"k21": ["10-K", "2021-12-31", "2022-03-20T20:00:00Z", "2022-03-20"], "k22": ["10-K", "2022-12-31", "2023-03-01T20:00:00Z", "2023-03-01"]}
        I = ident(filings=F)
        self.assertEqual(self.CL.filing_class("k21", comb, I, {}, {}), "shell")
        self.assertEqual(self.CL.filing_class("k22", comb, I, {}, {}), "registrant")
        self.assertEqual(self.CL.fact_class("2021-12-31", "registrant", comb), "accounting predecessor")
        self.assertEqual(self.CL.fact_class("2022-12-31", "registrant", comb), "post-merger")
        self.assertEqual(self.CL.fact_class("2022-03-15", "shell", comb, cover_shares=True), "post-merger")
        self.assertEqual(self.CL.fact_class("2021-12-31", "shell", comb), "shell")

    def test_revenue_before_a_shell_status_change_is_unresolved(self):
        comb = {"kind": "combined", "closing": "2021-08-10"}
        I = ident(filings={"old": ["10-K", "2008-12-31", "2009-03-01T20:00:00Z", "2009-03-01"]})
        self.assertEqual(self.CL.filing_class("old", comb, I, {}, {"old": True}), "unresolved")
        self.assertEqual(self.CL.filing_class("old", comb, I, {}, {}), "shell")
        self.assertEqual(self.CL.filing_class("nodate", comb, I, {}, {}), "unresolved")   # no report date, no facts

    def test_continuous_filer_values_are_all_usable(self):
        comb = self.CL.combination(ident())
        self.assertEqual(self.CL.fact_class("2015-12-31", self.CL.filing_class("x", comb, ident(), {}, {}), comb), "valid continuous")


@NEEDS_NP
class TestNuScale(unittest.TestCase):
    """REAL SEC DATA: NuScale Power (CIK 1822966), formerly Spring Valley Acquisition Corp (closing 29 Apr 2022)."""

    @classmethod
    def setUpClass(cls):
        from tools import factor_data as FD
        from tools.fb691 import facts as FX
        cls.FD, cls.FX = FD, FX
        cls.doc = json.loads(NUSCALE.read_text())
        cls.rl = FX.from_pit_store(cls.doc)
        cf = {"facts": {}}
        for r in cls.doc["records"]:
            tax, c = r["concept"].split(":", 1)
            cf["facts"].setdefault(tax, {}).setdefault(c, {"units": {}})["units"].setdefault(r.get("unit") or "USD", []).append(
                {"start": r.get("period_start"), "end": r.get("period_end"), "val": r.get("value"), "filed": r.get("filed"),
                 "accn": r.get("accession"), "form": r.get("form")})
        cls.cf = cf
        cls.d = FX.derive(cls.rl)

    def test_rebuilt_lists_equal_the_frozen_extract(self):
        self.assertEqual(self.d["v1"], self.FD.extract(self.cf))

    def test_closing_from_the_8k_506(self):
        c = self.d["comb"]
        self.assertEqual((c["closing"], c["known_at"], c["accession"]), ("2022-04-29", "2022-05-05T20:31:57Z", "0001104659-22-056493"))

    def test_fy2021_net_income_shell_vs_registrant(self):
        v1 = {e: (v, f, self.d["p1"]["net_income"][e][0]) for e, v, f in self.d["v1"]["net_income"]}
        v2 = {e: (v, f, self.d["p2"]["net_income"][e][0]) for e, v, f in self.d["v2"]["net_income"]}
        self.assertEqual(v1["2021-12-31"], (3202748.0, "2022-03-10", "0001104659-22-032501"))
        self.assertEqual(self.d["v1_class"]["net_income"]["2021-12-31"], "shell")
        self.assertEqual(v2["2021-12-31"], (-102493000.0, "2023-03-16", "0001822966-23-000059"))
        assets2 = {e: v for e, v, _ in self.d["v2"]["assets"]}
        self.assertNotIn("2020-12-31", assets2)                   # only the shell ever reported it: unresolved, not merged
        self.assertEqual(assets2["2021-12-31"], 121197000.0)

    def test_operating_status_from_the_first_registrant_report(self):
        self.assertEqual(self.d["operating"]["op"], "2022-08-12")
        self.assertEqual(self.d["first_registrant_month"], "2022-05")

    def test_nothing_filed_after_the_cutoff_is_used(self):
        for at in ("2021-03-30", "2022-03-09", "2022-03-11", "2022-05-05", "2023-03-15", "2023-03-17", "2025-01-01"):
            d = self.FX.derive(self.rl, at=at)
            for k in ("v1", "v2"):
                for label, rows in d[k].items():
                    self.assertTrue(all(r[2] < at for r in rows), (at, k, label))
            if at < "2022-05-05":
                self.assertNotEqual(d["comb"]["basis"], "8-K 5.06")
            if at <= "2023-03-16":
                self.assertFalse([r for r in d["v2"].get("net_income", []) if r[0] == "2021-12-31"])

    def test_amendments_never_reach_back(self):
        """FY2020 equity: 10-K 5,000,006 (31 Mar 2021), 10-K/A 5,000,001 (7 May 2021), 10-K/A -39,614,525 (21 Dec 2021).
        The first-filed rule keeps the first; at no cutoff does a later amendment change what an earlier date saw."""
        seen = {}
        for at in ("2021-04-30", "2021-06-30", "2022-01-31"):
            d = self.FX.derive(self.rl, at=at)
            seen[at] = {e: v for e, v, _ in d["v1"]["equity"]}["2020-12-31"]
        self.assertEqual(set(seen.values()), {5000006.0})


@NEEDS_NP
class TestBuild(unittest.TestCase):
    """SYNTHETIC DATA: the rebuilt FB40 equals the frozen one; the corrections are point in time."""

    @classmethod
    def setUpClass(cls):
        import fb691_synth as SY
        from tools import factor_data as FD
        from tools.fb691 import build as B
        from tools.fb691 import classify as CL
        from tools.fb691 import secdata as SD
        cls.FD, cls.B, cls.SY = FD, B, SY
        cls.P, cls.sec, cfs, subs = SY.inputs()
        meta = json.loads(str(cls.P["meta"]))
        ciks = {str(v["cik"]) for v in meta.values()}
        cls.D = SD.process(ciks, {c: CL.identity(s) for c, s in subs.items()},
                           ((cf, f"CIK{int(c):010d}.json") for c, cf in cfs.items()), log=lambda *a, **k: None)

    def test_v1_equals_factor_data_build(self):
        ref = self.FD.build(self.P, self.sec, log=lambda *a, **k: None)
        mine = self.B.build(self.P, {"facts": self.sec["facts"]}, "v1", log=lambda *a, **k: None)
        self.assertEqual(ref["tracks"], mine["tracks"])
        self.assertEqual(ref["diagnostics"]["scored"], mine["diagnostics"]["scored"])

    def test_parity_for_every_filer(self):
        self.assertEqual(self.D["parity_with_factor_data_extract"]["mismatch"], 0)

    def test_the_post_closing_shell_10k_is_shell(self):
        f = self.D["filers"][self.SY.SPAC]
        self.assertEqual(f["v1_class"]["net_income"]["2018-12-31"], "shell")            # filed 20 Jun 2019, after the closing
        self.assertEqual({e: v for e, v, _ in f["v2"]["net_income"]}["2018-12-31"], -5.0e7)

    def test_shell_is_out_of_the_universe_and_its_trading_out_of_volatility(self):
        info = {c: f["info"] for c, f in self.D["filers"].items()}
        fx = {c: f["v2"] for c, f in self.D["filers"].items()}
        v1 = self.B.build(self.P, {"facts": self.sec["facts"]}, "v1", log=lambda *a, **k: None, audit={self.SY.SPAC})
        v2 = self.B.build(self.P, {"facts": fx, "info": info}, "v2-spac", log=lambda *a, **k: None, audit={self.SY.SPAC})
        m1 = sorted({r["month"] for r in v1["audit"]})
        m2 = sorted({r["month"] for r in v2["audit"]})
        self.assertLess(m1[0], "2019-06")                                                 # v1: the shell was "operating"
        self.assertEqual(m2[0], "2019-09")                                                # v2: 3 own months after June
        vol = [r["month"] for r in v2["audit"] if r["inputs"].get("vol12")]
        self.assertEqual(vol[0], "2020-07")                                               # 12 own returns
        f3_v1 = [r["month"] for r in v1["audit"] if r["scores"].get("F3 low volatility", {}).get("top") and r["month"] < "2019-06"]
        self.assertTrue(f3_v1, "on its flat shell trading, v1's low-volatility portfolio held it")

    def test_truncated_data_gives_the_same_selection(self):
        """Point in time, end to end: each formation month recomputed from inputs cut at its cutoff (facts filed before,
        EDGAR evidence accepted before, bars up to that month) selects exactly what the full run selected."""
        from tools.fb691 import pipeline as PL
        F = self.D["filers"]
        info = {c: f["info"] for c, f in F.items()}
        fx = {c: f["v2"] for c, f in F.items()}
        f1 = {c: f["v1"] for c, f in F.items()}
        full = self.B.build(self.P, {"facts": fx, "facts_v1": f1, "info": info}, "v2", log=lambda *a, **k: None)
        for m, cut in self.D["trunc_cutoffs"].items():
            T = self.D["trunc"][m]
            ft = {c: (T[c]["v2"] if "v2" in T[c] else PL._cut(self.B.facts_at(fx[c], cut), cut)) for c in F}   # noqa: SLF001
            r = self.B.build(PL.truncated_prices(self.P, m), {"facts": ft, "facts_v1": {c: PL._cut(x, cut) for c, x in f1.items()},  # noqa: SLF001
                                                              "info": {c: T[c]["info"] for c in T}}, "v2", log=lambda *a, **k: None, only={m})
            self.assertEqual(r["selection"][m]["U"], full["selection"][m]["U"], m)
            self.assertEqual(r["selection"][m]["top"], full["selection"][m]["top"], m)

    def test_a_future_value_cannot_change_an_earlier_month(self):
        import copy
        F = self.D["filers"]
        info = {c: f["info"] for c, f in F.items()}
        fx = {c: f["v2"] for c, f in F.items()}
        a = self.B.build(self.P, {"facts": fx, "info": info}, "v2", log=lambda *a, **k: None, only={"2018-06"})
        fx2 = copy.deepcopy(fx)
        for c in list(fx2)[:50]:
            for lists in ([x[1] for x in fx2[c]] if isinstance(fx2[c], list) else [fx2[c]]):
                for label, rows in lists.items():
                    for r in rows:
                        if r[2] >= "2018-06-29":
                            r[1] = -r[1] * 7.0                                             # rewrite everything filed later
        b = self.B.build(self.P, {"facts": fx2, "info": info}, "v2", log=lambda *a, **k: None, only={"2018-06"})
        self.assertEqual(a["selection"], b["selection"])

    def test_stale_concept_used_only_when_verified_and_only_from_the_evidence(self):
        f = self.D["filers"][self.SY.STALE]
        x = f["stale"][0]
        self.assertTrue(x["status"].startswith("verified"))
        self.assertEqual(x["evidence_public"], "2018-02-20")                              # the FY2017 10-K
        rev = {e: (v, d) for e, v, d in f["v21"]["revenue"]}
        self.assertIn("2017-12-31", rev)
        self.assertGreaterEqual(rev["2017-12-31"][1], "2018-02-20")
        self.assertNotIn("2017-12-31", {e for e, _, _ in f["v2"]["revenue"]})

    def test_an_ipo_prospectus_does_not_make_a_known_operating_company(self):
        """Amendment 4: the first real run's truncation test found 35 of 1,000 universe members of June 2018 admitted
        early by min(revenue facts, IPO prospectus): the revenue facts existed only LATER. Operating status now needs
        revenue and total-assets facts public before the date."""
        f = self.D["filers"][self.SY.IPO]
        self.assertEqual(f["operating"]["ipo_prospectus"], "2014-03-01")
        self.assertEqual(f["operating"]["op"], "2019-02-20")
        for m, cut in self.D["trunc_cutoffs"].items():
            op = self.D["trunc"][m][self.SY.IPO]["info"]["periods"][0]["op"]
            self.assertEqual(op, "2019-02-20" if cut > "2019-02-20" else None, m)

    def test_a_former_operating_company_keeps_its_history_until_the_change(self):
        """Amendment 6 (real case: Cara Therapeutics, operating in 2018, reverse merger into Tvardi in Apr 2025): before
        the 8-K 5.06 is public, the filer is the operating company it was; after it, its old reports are not the new
        registrant's."""
        f = self.D["filers"][self.SY.REVERSE]
        self.assertTrue(f["info"]["operating_before"])
        self.assertEqual([p["from"] for p in f["info"]["periods"]], ["0000", "2023-03-03T21:00:00Z"])
        info = {c: x["info"] for c, x in self.D["filers"].items()}
        fx = {c: x["v2"] for c, x in self.D["filers"].items()}
        v1 = self.B.build(self.P, {"facts": self.sec["facts"]}, "v1", log=lambda *a, **k: None, audit={self.SY.REVERSE})
        v2 = self.B.build(self.P, {"facts": fx, "info": info}, "v2", log=lambda *a, **k: None, audit={self.SY.REVERSE})
        before = lambda rows: sorted(r["month"] for r in rows if r["month"] < "2023-03")  # noqa: E731
        self.assertEqual(before(v1["audit"]), before(v2["audit"]))                       # same months as the frozen FB40
        self.assertFalse([r for r in v2["audit"] if "2023-03" <= r["month"] < "2023-06"])  # 3 own months after the closing

    def test_a_later_contradiction_does_not_reach_back(self):
        """Amendment 7: a concept verified in 2018 and contradicted by a filing of 2021 is used from 2018 until 2021, not
        removed from the earlier years by the later filing (the full run's v2.1 had rejected it retroactively)."""
        f = self.D["filers"][self.SY.CONTRA]
        x = f["stale"][0]
        self.assertEqual((x["evidence_public"], x["contradiction_public"]), ("2018-02-20", "2021-02-20"))
        self.assertEqual([p[0] for p in f["v21"]], ["0000", "2021-02-20"])
        before = {e for e, _, _ in f["v21"][0][1]["revenue"]}
        after = {e for e, _, _ in f["v21"][1][1]["revenue"]}
        self.assertIn("2017-12-31", before)
        self.assertNotIn("2017-12-31", after)
        T = self.D["trunc"]["2020-12"][self.SY.CONTRA]
        self.assertNotIn("v21", T)                         # as known in Dec 2020: the same lists as the full run then

    def test_a_zero_shadow_is_replaced_by_the_same_filings_figure(self):
        """B (invalid observation): FB40's merge keeps a 0 tagged under an earlier concept although the same 10-K files
        the revenue under another mapped concept; v2.1 uses that filing's figure; v1 and v2 are untouched."""
        f = self.D["filers"][self.SY.ZERO]
        v1 = {e: v for e, v, _ in f["v1"]["revenue"]}
        v21 = {e: (v, d) for e, v, d in f["v21"]["revenue"]}
        self.assertEqual(v1["2017-12-31"], 0.0)
        self.assertGreater(v21["2017-12-31"][0], 0)
        self.assertEqual(v21["2017-12-31"][1], {e: d for e, _, d in f["v1"]["revenue"]}["2017-12-31"])   # same filing date
        self.assertEqual(len(f["zero_shadows"]), 3)

    def test_a_bank_is_operating_on_its_own_revenue_line(self):
        """Amendment 12: the operating test accepts a sector's own revenue line (bank interest income), public at the
        time; FB40's factor inputs still use only the mapped revenue concepts."""
        f = self.D["filers"][self.SY.BANK]
        self.assertEqual(f["operating"]["op"], "2014-02-20")
        self.assertNotIn("2016-12-31", {e for e, _, _ in f["v2"]["revenue"]})

    def test_partial_share_count_is_dropped_not_estimated(self):
        f = self.D["filers"][self.SY.MULTI]
        dropped = [x for x in f["share_flags"] if x[5].startswith("dropped")]
        self.assertTrue(dropped)
        self.assertTrue(all(abs(x[4] - 0.25) < 1e-9 for x in dropped))
        self.assertNotIn("shares_dei", f["v21"])                                          # no invented total
        from tools.fb691 import facts as FX
        wad = [["2019-12-31", 9308.0, "2020-02-20"]]                                      # an average tagged in thousands
        out, flags, st = FX.check_shares({"shares_dei": [["2020-02-01", 9390730.0, "2020-02-20"]], "shares_wad": wad}, {})
        self.assertEqual(out["shares_dei"], [["2020-02-01", 9390730.0, "2020-02-20"]])     # Data I/O 2025: kept
        self.assertEqual(st["kept: 1,000x scale mismatch"], 1)


class TestTrust(unittest.TestCase):
    """The trust label of one value (standard library only)."""

    def test_labels(self):
        from tools.fb691 import trust as TR
        ok = {"value": 1.0e9, "class": "valid continuous", "form": "10-K", "filed": "2024-02-20", "end": "2023-12-31",
              "concept_status": "mapped"}
        self.assertEqual(TR.label(ok, as_of="2024-06-01")["label"], "VERIFIED")
        self.assertEqual(TR.label({**ok, "class": "shell"}, as_of="2024-06-01")["label"], "INVALID")
        self.assertEqual(TR.label({**ok, "class": "unresolved"}, as_of="2024-06-01")["label"], "UNRESOLVED")
        self.assertEqual(TR.label({**ok, "value": None}, as_of="2024-06-01")["label"], "MISSING")
        self.assertEqual(TR.label({**ok, "concept_status": "verified equivalent"}, as_of="2024-06-01")["label"], "VERIFIED WITH LIMITATIONS")
        self.assertEqual(TR.label({**ok, "end": "2021-12-31"}, as_of="2024-06-01")["label"], "VERIFIED WITH LIMITATIONS")   # stale
        self.assertEqual(TR.label({**ok, "label": "revenue", "value": -5.0}, as_of="2024-06-01")["label"], "INVALID")
        self.assertEqual(TR.label({**ok, "filed": "2024-07-01"}, as_of="2024-06-01")["label"], "MISSING")   # not public yet
        r = TR.label({**ok, "class": "accounting predecessor", "basis": "rename date (weaker)"}, as_of="2024-06-01")
        self.assertEqual(r["label"], "VERIFIED WITH LIMITATIONS")
        self.assertTrue(r["components"])


if __name__ == "__main__":
    unittest.main()
