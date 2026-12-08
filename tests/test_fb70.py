"""Tests for Financial Brain 70.0 PROJECT DISCOVERY (tools/fb70). SYNTHETIC DATA ONLY: every company, filing and price
below is invented to exercise one rule."""
from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import numpy as np
except ImportError:                                    # the bare-Python daily run: these tests need numpy
    raise unittest.SkipTest("numpy is not installed")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from tools.fb70 import causal as CA            # noqa: E402
from tools.fb70 import crossmarket as XM       # noqa: E402
from tools.fb70 import detectors as DT         # noqa: E402
from tools.fb70 import evidence as EV          # noqa: E402
from tools.fb70 import generate as GN          # noqa: E402
from tools.fb70 import handoff as HO           # noqa: E402
from tools.fb70 import panel as PN             # noqa: E402
from tools.fb70 import prioritize as PZ        # noqa: E402
from tools.fb70 import protocol as PR          # noqa: E402
from tools.fb70 import registry as R           # noqa: E402

MONTHS = [f"{y:04d}-{m:02d}" for y in range(2015, 2027) for m in range(1, 13)][:143]   # 2015-01 .. 2026-11


def prices(series: dict, split_at: dict = None) -> dict:
    """symbol -> (cik, monthly total-return path); split_at: {symbol: (month, ratio)} for a forward split."""
    syms = sorted(series)
    S, T = len(syms), len(MONTHS)
    raw = np.full((S, T), np.nan)
    for i, s in enumerate(syms):
        raw[i] = series[s][1]
    spl = raw.copy()
    for s, (m, ratio) in (split_at or {}).items():
        i, k = syms.index(s), MONTHS.index(m)
        raw[i, :k] = raw[i, :k] * ratio            # before the split the traded price was `ratio` times higher
    meta = {s: {"cik": series[s][0], "status": "active", "how": "ticker", "name": s} for s in syms}
    return {"symbols": np.array(syms), "months": np.array(MONTHS), "meta": json.dumps(meta), "raw": raw, "split": spl,
            "all": spl.copy(), "vol": np.full((S, T), 1e6), "vwap": spl.copy()}


def path(start=50.0, monthly=0.01, last12=None):
    p = [start * (1 + monthly) ** k for k in range(len(MONTHS))]
    if last12 is not None:                          # force the last 12 months' return
        base = p[-13]
        for k in range(12):
            p[-12 + k] = base * (1 + last12) ** ((k + 1) / 12)
    return p


def annual(years: dict, filed_month: str = "02-20") -> dict:
    """{label: [[end, value, filed]]} from {year: {label: value}} (fiscal years end 31 Dec, filed the next February)."""
    out = {}
    for y, row in sorted(years.items()):
        for lab, v in row.items():
            out.setdefault(lab, []).append([f"{y}-12-31", float(v), f"{y + 1}-{filed_month}"])
    return out


def company_rec(lists: dict, sic: str = "3600", name: str = "TEST CO") -> dict:
    return {"v21": lists, "v2": lists, "v1": lists, "info": {"kind": "continuous", "periods": [{"from": "0000", "frm": None, "op": "2010-01-01"}]},
            "ident": {"name": name, "sic": sic}}


def scan(recs: dict, P: dict, month: str = "2026-11", prev: bool = False) -> dict:
    D = {"filers": recs}
    px = PN.Prices(P)
    panel = PN.build_panel(px, D, month, list(recs))
    pp = PN.build_panel(px, D, "2025-11", list(recs)) if prev else None
    return DT.run(panel, pp), panel


GOOD = {2022: {"revenue": 1000, "net_income": 100, "ocf": 120, "capex": 50, "assets": 2000, "liabilities": 1000, "gross_profit": 400,
               "shares_wad": 100},
        2023: {"revenue": 1050, "net_income": 105, "ocf": 125, "capex": 52, "assets": 2050, "liabilities": 1010, "gross_profit": 420,
               "shares_wad": 100},
        2024: {"revenue": 1100, "net_income": 110, "ocf": 130, "capex": 55, "assets": 2100, "liabilities": 1020, "gross_profit": 440,
               "shares_wad": 100},
        2025: {"revenue": 1150, "net_income": 115, "ocf": 135, "capex": 57, "assets": 2150, "liabilities": 1030, "gross_profit": 460,
               "shares_wad": 100}}


def years_with(**changes) -> dict:
    y = {k: dict(v) for k, v in GOOD.items()}
    for key, v in changes.items():
        lab, yr = key.rsplit("_", 1)
        y[int(yr)][lab] = v
    return y


class TestDetectors(unittest.TestCase):
    def test_revenue_acceleration_with_weak_stock(self):
        recs = {str(1000 + i): company_rec(annual(GOOD)) for i in range(10)}
        recs["2000"] = company_rec(annual(years_with(revenue_2025=1500)))       # +36% after +5%
        series = {f"S{i}": (str(1000 + i), path(monthly=0.01 + i * 0.001)) for i in range(10)}
        series["WEAK"] = ("2000", path(last12=-0.4))
        res, _ = scan(recs, prices(series))
        self.assertEqual([a["cik"] for a in res["anomalies"] if a["detector"] == "A01"], ["2000"])
        a = next(a for a in res["anomalies"] if a["detector"] == "A01")
        self.assertTrue(all(x["available_at"] < "2026-11-29" for x in a["evidence"] if x["class"] == "VERIFIED FINANCIAL FACT"))

    def test_missing_and_stale_data_are_reported_not_scanned(self):
        old = annual({2021: GOOD[2022], 2022: GOOD[2023]})                       # last report ended Dec 2022: stale in Nov 2026
        recs = {"1": company_rec(old), "2": company_rec({"revenue": [["2025-12-31", 5.0, "2026-02-20"]]})}
        res, panel = scan(recs, prices({"A": ("1", path()), "B": ("2", path())}))
        self.assertEqual(panel["companies"]["1"]["status"], "STALE")
        self.assertEqual(panel["companies"]["2"]["status"], "MISSING")
        self.assertEqual(res["anomalies"], [])
        self.assertEqual(res["status_counts"], {"OK": 0, "STALE": 1, "MISSING": 1})

    def test_a_value_filed_after_the_cutoff_is_not_used(self):
        y = years_with(revenue_2025=1500)
        lists = annual(y)
        lists["revenue"][-1][2] = "2026-12-15"                                   # FY2025 revenue filed after Nov 2026
        res, panel = scan({"1": company_rec(lists)}, prices({"A": ("1", path(last12=-0.4))}))
        self.assertNotIn(0, panel["companies"]["1"]["inputs"].get("revenue", {}))

    def test_a_fiscal_year_change_is_not_a_comparable_year(self):
        lists = annual(GOOD)
        for lab in lists:
            lists[lab][-1][0] = "2025-09-30"                                     # a 9-month 'year'
        _, panel = scan({"1": company_rec(lists)}, prices({"A": ("1", path())}))
        x = panel["companies"]["1"]
        self.assertEqual(x["comparable_years"], 0)
        self.assertTrue(any("not a comparable year" in i for i in x["issues"]))

    def test_a_split_is_not_dilution(self):
        y = years_with(shares_wad_2025=200)                                       # 2-for-1 split in 2025: count doubles
        P = prices({"A": ("1", path())}, split_at={"A": ("2025-06", 2.0)})
        res, panel = scan({"1": company_rec(annual(y))}, P)
        self.assertAlmostEqual(panel["companies"]["1"]["metrics"]["diluted_shares_growth"], 0.0, places=6)
        self.assertFalse([a for a in res["anomalies"] if a["detector"] == "A06"])
        res2, _ = scan({"1": company_rec(annual(years_with(shares_wad_2025=130)))}, prices({"A": ("1", path())}))
        self.assertTrue([a for a in res2["anomalies"] if a["detector"] == "A06"])  # without a split, +30% is dilution

    def test_identity_a_filer_without_a_matched_symbol_has_no_price_evidence(self):
        res, panel = scan({"1": company_rec(annual(GOOD))}, prices({"A": ("999", path())}))
        self.assertIsNone(panel["companies"]["1"]["symbol"])
        self.assertIsNone(panel["companies"]["1"]["metrics"]["ret12"])

    def test_financial_companies_are_not_scored_on_margins(self):
        res, _ = scan({"1": company_rec(annual(years_with(gross_profit_2025=800)), sic="6022")}, prices({"A": ("1", path())}))
        self.assertFalse([a for a in res["anomalies"] if a["detector"] in ("A07", "A18")])
        self.assertIn("financial company", json.dumps(res["blocked"]))

    def test_accruals_rise_is_a_quality_warning(self):
        res, _ = scan({"1": company_rec(annual(years_with(net_income_2025=300, ocf_2025=100)))}, prices({"A": ("1", path())}))
        self.assertTrue([a for a in res["anomalies"] if a["detector"] == "A03"])

    def test_a_share_count_scale_mismatch_is_not_dilution(self):
        # one 10-K tags the diluted average in millions (149.5), the next in shares (151,800,000): amendment 1
        res, _ = scan({"1": company_rec(annual(years_with(shares_wad_2024=149.5, shares_wad_2025=151.8e6)))}, prices({"A": ("1", path())}))
        self.assertFalse([a for a in res["anomalies"] if a["detector"] == "A06"])
        self.assertIn("implausible share change", json.dumps(res["blocked"]))

    def test_capex_from_the_fallback_concept_or_a_changed_concept_is_not_compared(self):
        lists = annual(years_with(capex_2025=500))
        P = prices({"A": ("1", path())})
        rec = company_rec(lists)
        rec["p21"] = {"capex": [(r[0], ["acc", "PaymentsToAcquireProductiveAssets", "10-K", r[2]]) for r in lists["capex"]]}
        res, _ = scan({"1": rec}, P)
        self.assertFalse([a for a in res["anomalies"] if a["detector"] == "A04"])
        rec["p21"] = {"capex": [(r[0], ["acc", "PaymentsToAcquirePropertyPlantAndEquipment" if r[0] < "2025" else "CapitalExpenditure", "10-K", r[2]])
                                for r in lists["capex"]]}
        res, _ = scan({"1": rec}, P)
        self.assertFalse([a for a in res["anomalies"] if a["detector"] == "A04"])
        self.assertIn("concept changed", json.dumps(res["blocked"]))
        rec["p21"] = {"capex": [(r[0], ["acc", "PaymentsToAcquirePropertyPlantAndEquipment", "10-K", r[2]]) for r in lists["capex"]]}
        res, _ = scan({"1": rec}, P)
        self.assertTrue([a for a in res["anomalies"] if a["detector"] == "A04"])


class TestSpacContamination(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import fb691_synth as SY
        from tools.fb691 import classify as CL
        from tools.fb691 import secdata as SD
        from tools.fb70 import scan as S
        cls.P, sec, cfs, subs = SY.inputs()
        meta = json.loads(str(cls.P["meta"]))
        ciks = {str(v["cik"]) for v in meta.values()}
        cls.D = SD.process(ciks, {c: CL.identity(s) for c, s in subs.items()},
                           ((cf, f"CIK{int(c):010d}.json") for c, cf in cfs.items()), log=lambda *a, **k: None)
        cls.sel = S.selection(cls.P, cls.D)
        cls.S, cls.SY = S, SY

    def test_the_shell_is_not_in_the_universe_before_its_combination_is_public(self):
        before = [m for m in self.sel if m < self.SY.KNOWN[:7]]
        self.assertTrue(before)
        self.assertTrue(all(int(self.SY.SPAC) not in self.sel[m]["U"] and self.SY.SPAC not in map(str, self.sel[m]["U"]) for m in before))

    def test_no_shell_value_reaches_the_panel(self):
        px = PN.Prices(self.P)
        m = "2021-06"
        panel = PN.build_panel(px, self.D, m, [self.SY.SPAC])
        x = panel["companies"][self.SY.SPAC]
        shell = {a for a, v in (self.D["filers"][self.SY.SPAC]["ident"].get("report_dates") or {}).items() if v[1] < self.SY.CLOSING}
        used = {r["accession"] for lab in x.get("inputs", {}).values() if isinstance(lab, dict) for r in lab.values()
                if isinstance(r, dict) and r.get("accession")}
        self.assertFalse(used & shell)

    def test_truncation_gives_the_same_anomalies(self):
        px = PN.Prices(self.P)
        full = {m: self.S.scan_month(px, self.D, self.sel, m)["result"] for m in PR.HISTORY_MONTHS}
        tr = self.S.truncation(self.P, self.D, self.sel, px, full, log=lambda *a, **k: None)
        self.assertTrue(tr["all_identical"])
        self.assertTrue(all(v["universe_identical"] for v in tr["months"].values()))

    def test_the_latest_month_has_a_universe(self):
        self.assertIn(PR.SCAN_MONTH, self.sel)


class TestEvidence(unittest.TestCase):
    def test_look_ahead_and_missing_sources_are_refused(self):
        ok = EV.item("VERIFIED FINANCIAL FACT", "revenue", source="10-K x", available_at="2026-02-20")
        late = EV.item("VERIFIED FINANCIAL FACT", "revenue", source="10-K x", available_at="2026-12-01")
        nosrc = EV.item("VERIFIED MARKET OBSERVATION", "return", available_at="2026-01-01")
        self.assertEqual(EV.problems(ok, "2026-11-29"), [])
        self.assertTrue(any("look-ahead" in p for p in EV.problems(late, "2026-11-29")))
        self.assertIn("no source", EV.problems(nosrc, "2026-11-29"))

    def test_a_post_release_estimate_is_not_pre_event_information(self):
        x = EV.item("PUBLISHED FORECAST", "consensus", source="provider", available_at="2026-05-29T10:00:00Z", event_at="2026-05-28T20:20:00Z")
        self.assertTrue(any("post-release" in p for p in EV.problems(x, "2026-06-30")))

    def test_missing_evidence_stays_missing(self):
        self.assertTrue(EV.problems(EV.item("MISSING EVIDENCE", "split ratio", value=2), "2026-11-29"))


class TestRegistryAndBudget(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()) / "reg.jsonl"

    def test_duplicates_and_rediscovery_without_new_evidence_are_refused(self):
        known = {}
        idea = {"idea_id": "D70-0001", "detector": "A01", "subject_id": "1", "newest_input_fiscal_year": "2025-12-31"}
        e, why = R.register_idea(dict(idea), known, self.tmp)
        self.assertIsNotNone(e)
        e2, why2 = R.register_idea(dict(idea, idea_id="D70-0002"), known, self.tmp)
        self.assertIsNone(e2)
        self.assertIn("duplicate", why2)
        R.set_status("D70-0001", "REJECTED", "explained by an acquisition", path=self.tmp)
        known = R.ideas(self.tmp)
        same = dict(idea, idea_id="D70-0003", relationship_id="x")
        self.assertIn("rediscovery", R.admit(same, known)[1])
        newer = dict(idea, idea_id="D70-0004", newest_input_fiscal_year="2026-12-31")
        self.assertTrue(R.admit(newer, known)[0])
        ok, _ = __import__("tools.fb46.common", fromlist=["x"]).chain_verify(self.tmp)
        self.assertTrue(ok)

    def test_the_budget_caps_generation(self):
        cands = [{"detector": f"A0{1 + i % 7}", "subject_id": str(i % 40), "priority": {"score": 100 - i}} for i in range(200)]
        kept, parked = PZ.apply_budget(cands)
        self.assertLessEqual(len(kept), PR.BUDGET["candidates_per_run"])
        per_det, per_co = {}, {}
        for c in kept:
            per_det[c["detector"]] = per_det.get(c["detector"], 0) + 1
            per_co[c["subject_id"]] = per_co.get(c["subject_id"], 0) + 1
        self.assertLessEqual(max(per_det.values()), PR.BUDGET["per_detector"])
        self.assertLessEqual(max(per_co.values()), PR.BUDGET["per_company"])
        self.assertEqual(len(kept) + len(parked), 200)

    def test_the_budget_is_per_formation_month_across_runs(self):
        cands = [{"detector": "A01", "subject_id": str(i), "priority": {"score": 10}} for i in range(10)]
        kept, parked = PZ.apply_budget(cands, cap=PR.BUDGET["candidates_per_run"] - 30)
        self.assertEqual(kept, [])
        self.assertEqual(len(parked), 10)

    def test_margins_of_a_company_with_tiny_revenue_are_not_compared(self):
        res, _ = scan({"1": company_rec(annual(years_with(net_income_2024=-3000, net_income_2025=-500)))}, prices({"A": ("1", path())}))
        self.assertFalse([a for a in res["anomalies"] if a["detector"] == "A07"])
        self.assertIn("revenue too small", json.dumps(res["blocked"]))


class TestCandidatesAndContract(unittest.TestCase):
    def _anomaly(self, src="SEC EDGAR 10-K 0000000001-26-000001 (Revenues)"):
        return {"detector": "A01", "detector_name": "x", "cik": "1", "symbol": "AAA", "name": "A Co", "industry_sic2": "36",
                "month": "2026-11", "cutoff": "2026-11-29", "observation": "revenue accelerated", "magnitude": 0.3,
                "metrics": {"ret12": -0.3}, "fiscal_years": ["2025-12-31"],
                "evidence": [EV.item("VERIFIED FINANCIAL FACT", "revenue for the fiscal year ended 2025-12-31", source=src,
                                     available_at="2026-02-20", value=1.0, end="2025-12-31"),
                             EV.item("VERIFIED MARKET OBSERVATION", "12-month return", source="bars", available_at="2026-11-30",
                                     value=-0.3, same_day_ok=True)],
                "alternatives": [], "identity": None, "subject_type": "company", "discovery_check_at": "2026-12-01"}

    def test_a_candidate_meets_the_contract_and_carries_no_recommendation(self):
        g = GN.candidates([self._anomaly()], "2026-12-07T00:00:00Z", {}, set())
        self.assertEqual(len(g["kept"]), 1)
        c = dict(g["kept"][0], idea_id="D70-0001")
        self.assertEqual(HO.validate(c), [])
        self.assertEqual(c["status"], "TO BOT 2")
        self.assertIn("not a signal", c["recommendation"])
        self.assertTrue(HO.validate(dict(c, recommendation="buy")))
        self.assertTrue(HO.validate({k: v for k, v in c.items() if k != "observation"}))

    def test_an_unsupported_claim_is_refused(self):
        g = GN.candidates([self._anomaly(src=None)], "2026-12-07T00:00:00Z", {}, set())
        self.assertEqual(g["kept"], [])
        self.assertEqual(len(g["refused"]), 1)


class TestCausalAndCrossMarket(unittest.TestCase):
    def test_a_correlation_is_never_labelled_causal(self):
        rec = dict(CA.CHAINS[0], status="DEMONSTRATED CAUSAL", evidence=[{"x": 1}])
        self.assertTrue(any("identification design" in p for p in CA.validate(rec)))
        self.assertNotEqual(CA.status_from_tests([{"class": "OBSERVED ASSOCIATION, STABLE"}]), "DEMONSTRATED CAUSAL")
        for r in CA.records({}):
            self.assertEqual(r["status"], "HYPOTHESIS")
            self.assertEqual(r["problems"], [])

    def test_noise_is_not_detected_and_a_real_slope_is(self):
        import random
        rnd = random.Random(1)
        ms = MONTHS[:120]
        x = {m: rnd.gauss(0, 1) for m in ms}
        noise = {m: rnd.gauss(0, 1) for m in ms}
        tied = {m: -0.5 * x[m] + rnd.gauss(0, 0.3) for m in ms}
        r0 = XM.run_one("X1", "IGV-SPY", 0, x, noise, {}, "synthetic", 7)
        r1 = XM.run_one("X1", "IGV-SPY", 0, x, tied, {}, "synthetic", 7)
        self.assertEqual(r0["class_before_holm"], "NOT DETECTED")
        self.assertTrue(r1["class_before_holm"].startswith("OBSERVED ASSOCIATION"))
        rows = XM.holm([dict(r1), dict(r0)])
        self.assertTrue(rows[0]["class"].startswith("OBSERVED"))

    def test_holm_removes_a_marginal_result_among_many(self):
        rows = [{"p": 0.04, "class_before_holm": "OBSERVED ASSOCIATION, STABLE"}] + \
               [{"p": 0.5, "class_before_holm": "NOT DETECTED"} for _ in range(20)]
        XM.holm(rows)
        self.assertEqual(rows[0]["class"], "NOT DETECTED")

    def test_a_sign_change_across_regimes_is_regime_dependent(self):
        full = {"n": 100, "slope": -1.0, "ci": (-1.5, -0.5)}
        reg = {"period": {"a": {"n": 50, "slope": -2.0, "ci": (-2.5, -1.5)}, "b": {"n": 50, "slope": 0.5, "ci": (0.1, 0.9)}}}
        self.assertEqual(XM.classify(full, reg, -1), "OBSERVED ASSOCIATION, REGIME-DEPENDENT")
        self.assertEqual(XM.classify(full, {}, 1), "OBSERVED ASSOCIATION, OPPOSITE TO EXPECTED")


class TestCoverageDetectors(unittest.TestCase):
    """Amendment 3: detectors on FB69.2's coverage extract."""

    def cov(self, rows: dict) -> dict:
        # {concept: {year: value}} -> FB69.2 coverage row (fiscal years end 31 Dec, filed the next February)
        return {c: {"first": [[f"{y}-12-31", float(v), f"{y + 1}-02-20", f"acc-{y}", "10-K"] for y, v in sorted(ys.items())],
                    "revisions": []} for c, ys in rows.items()}

    def run_cov(self, years, cov_rows, sic="3600", series=None):
        recs = {"1": company_rec(annual(years), sic=sic)}
        D = {"filers": recs, "coverage": {"1": self.cov(cov_rows)}}
        px = PN.Prices(prices(series or {"A": ("1", path())}))
        panel = PN.build_panel(px, D, "2026-11", ["1"])
        return DT.run(panel), panel

    def test_receivables_building_without_sales(self):
        y = years_with(cogs_2024=600, cogs_2025=620)
        res, panel = self.run_cov(y, {"AccountsReceivableNetCurrent": {2024: 150, 2025: 260}, "InventoryNet": {2024: 100, 2025: 105},
                                      "AccountsPayableCurrent": {2024: 80, 2025: 82}})
        a = [x for x in res["anomalies"] if x["detector"] == "A08"]
        self.assertTrue(a)
        self.assertTrue(any(e.get("source", "").endswith("(AccountsReceivableNetCurrent)") for e in a[0]["evidence"]))

    def test_a_missing_concept_stays_missing(self):
        res, panel = self.run_cov(GOOD, {"AccountsReceivableNetCurrent": {2024: 150, 2025: 260}})
        self.assertIsNone(panel["companies"]["1"]["cov"]["ccc_0"])
        self.assertFalse([x for x in res["anomalies"] if x["detector"] == "A08" and "cash conversion" in x["observation"]])

    def test_maturity_wall_stock_comp_and_buybacks(self):
        y = years_with(shares_wad_2025=104, ocf_2025=200, capex_2025=57, revenue_2025=1150)
        res, _ = self.run_cov(y, {"LongTermDebt": {2025: 800}, "LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths": {2025: 300},
                                  "LongTermDebtMaturitiesRepaymentsOfPrincipalInYearTwo": {2025: 100},
                                  "ShareBasedCompensation": {2025: 160}, "PaymentsForRepurchaseOfCommonStock": {2025: 60}})
        dets = {x["detector"] for x in res["anomalies"]}
        self.assertTrue({"A19", "A20", "A21"} <= dets, dets)

    def test_a_value_filed_after_the_cutoff_is_not_used(self):
        rows = self.cov({"ShareBasedCompensation": {2025: 160}})
        rows["ShareBasedCompensation"]["first"][0][2] = "2026-12-15"
        D = {"filers": {"1": company_rec(annual(GOOD))}, "coverage": {"1": rows}}
        panel = PN.build_panel(PN.Prices(prices({"A": ("1", path())})), D, "2026-11", ["1"])
        self.assertIsNone(panel["companies"]["1"]["cov"]["sbc"])

    def test_acquired_growth_is_an_alternative_that_routes_to_evidence(self):
        y = years_with(revenue_2025=1500)
        res, _ = self.run_cov(y, {"PaymentsToAcquireBusinessesNetOfCashAcquired": {2025: 400}},
                              series={"A": ("1", path(last12=-0.4)), **{f"S{i}": (str(10 + i), path()) for i in range(5)}})
        a = next(x for x in res["anomalies"] if x["detector"] == "A01")
        self.assertIn("acquired growth", [k["kind"] for k in a["alternatives"]])
        c = GN.candidates([dict(a, subject_type="company", discovery_check_at="2026-12-01")], "2026-12-07T00:00:00Z", {}, set())
        self.assertEqual(c["kept"][0]["status"], "GATHER EVIDENCE")

    def test_new_detectors_have_their_own_cap(self):
        cands = [{"detector": "A01", "subject_id": str(i), "priority": {"score": 9}} for i in range(5)] + \
                [{"detector": "A08", "subject_id": str(100 + i), "priority": {"score": 9}} for i in range(5)]
        kept, parked = PZ.apply_budget_split(cands, cap=0)
        self.assertEqual({c["detector"] for c in kept}, {"A08"})
        self.assertEqual(len(parked), 5)


class TestHygiene(unittest.TestCase):
    def test_fb70_never_reads_reserved_cohorts(self):
        for p in (ROOT / "tools" / "fb70").glob("*.py"):
            t = p.read_text()
            if p.name == "protocol.py":
                continue
            for bad in ("cohort_c", "cohort_b", "data/fb64"):
                self.assertNotIn(bad, t, f"{p.name} mentions {bad}")

    def test_fb70_places_no_orders(self):
        for p in (ROOT / "tools" / "fb70").glob("*.py"):
            t = p.read_text()
            for bad in ("/v2/orders", "submit_order", "place_order", "live_trading_confirmed"):
                self.assertNotIn(bad, t)

    def test_the_command_center_links_resolve(self):
        from tools.fb70 import note as N
        with tempfile.TemporaryDirectory() as d:
            old_note, old_cp = N.NOTE, N.CHECKPOINT
            N.NOTE, N.CHECKPOINT = Path(d) / "n.md", Path(d) / "c.json"
            try:
                g = {"scan": {}, "cand": {}, "xm": {}, "causal": {}, "fam": {}, "demos": {}, "hand": {}, "found": {}, "tests": {},
                     "ideas": {}, "check": {}, "runs": 0}
                N.write_note(g)
                N.write_checkpoint(g)
                text = N.NOTE.read_text()
            finally:
                N.NOTE, N.CHECKPOINT = old_note, old_cp
        names = {p.stem for p in ROOT.rglob("*.md") if ".git" not in p.parts}
        for link in re.findall(r"\[\[([^\]|#]+)", text):
            if link in ("Research", "Bot docs"):
                continue
            self.assertIn(link, names, f"broken link [[{link}]]")


if __name__ == "__main__":
    unittest.main()
