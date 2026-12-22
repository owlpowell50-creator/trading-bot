"""Financial Brain 66.0 (BOT 2): shared contracts, point-in-time research retrieval, cross-bot integration."""
from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from tools.fb66 import contracts as K

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "data" / "fb631" / "cases" / "FB631-2022-03-31-S1"
PIT = sorted((ROOT / "state" / "reality" / "pit").glob("*.json"))


class Contracts(unittest.TestCase):
    """Each contract accepts the bots' real outputs and rejects broken ones."""

    @classmethod
    def setUpClass(cls):
        cls.report = K.check_all(save=False, per_source=60)

    def test_every_contract_passes_on_the_real_outputs(self):
        bad = {c: [s for s in r["sources"] if not s["ok"]] for c, r in self.report["contracts"].items()}
        self.assertEqual({c: v for c, v in bad.items() if v}, {})
        self.assertTrue(all(r["sources"] for r in self.report["contracts"].values()), "a contract with no real data proves nothing")

        for t, why in self.report["set_aside"].items():                 # one stock on a new SEC number: said, not fatal
            print(f"::warning title=Ticker set aside::{why}. Add a row to tools/cik_changes.tsv once the move is confirmed.")

    def test_one_moved_ticker_is_set_aside_but_a_traded_fund_or_many_at_once_is_an_error(self):
        moved = lambda *ts: [f"{t} on 2026-12-21: CIK 2 (bot 1) but the SEC ticker file says [1]" for t in ts]  # noqa: E731
        self.assertEqual(K.set_aside([]), ([], {}))
        hard, aside = K.set_aside(moved("SYY", "SYY", "CDLR"))
        self.assertEqual((hard, sorted(aside)), ([], ["CDLR", "SYY"]))
        hard, aside = K.set_aside(moved("VNQ", "SYY"))
        self.assertEqual((len(hard), list(aside)), (1, ["SYY"]))
        many = moved(*[f"T{i}" for i in range(K.SET_ASIDE_MAX + 1)])
        self.assertEqual(K.set_aside(many), (many, {}))

    def test_identity_rejects_a_ticker_without_a_date_and_a_wrong_issuer_id(self):
        x = K.identity(1045810, "NVDA", "2026-12-04", "NVIDIA", "test")
        self.assertEqual(K.check_identity(x), [])
        y = dict(x, as_of="")
        self.assertTrue(K.check_identity(y))
        z = dict(x, issuer_id="CIK1045810")
        self.assertTrue(K.check_identity(z))

    def test_one_ticker_one_company_per_day(self):
        a = K.identity(1, "ABC", "2020-01-02", "A", "bot 1")
        b = K.identity(2, "ABC", "2020-01-02", "B", "bot 3")
        c = K.identity(2, "ABC", "2023-05-01", "B", "bot 3")             # the ticker moved later: allowed
        self.assertTrue(K.cross_identity([a, b], ticker_file=Path("/nonexistent")))
        self.assertEqual(K.cross_identity([a, c], ticker_file=Path("/nonexistent")), [])

    def test_a_recorded_ticker_change_is_accepted_only_from_its_day(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            tf, cf = Path(d) / "ciks.tsv", Path(d) / "changes.tsv"
            tf.write_text("0000000001\tABC\n")
            cf.write_text("# ticker\told\tnew\tfrom\tsource\nABC\t1\t2\t2026-12-08\ttest\n")
            run = lambda x: K.cross_identity([x], ticker_file=tf, changes_file=cf)  # noqa: E731
            self.assertEqual(run(K.identity(2, "ABC", "2026-12-08", "B", "bot 1")), [])   # new registrant, on its day
            self.assertTrue(run(K.identity(2, "ABC", "2026-12-07", "B", "bot 1")))        # before the change: still an error
            self.assertTrue(run(K.identity(3, "ABC", "2026-12-09", "C", "bot 1")))        # a third CIK: still an error
            self.assertEqual(run(K.identity(1, "ABC", "2026-12-09", "A", "bot 1")), [])   # the old CIK still matches the file
            # two bots disagreeing on the same day is never excused by a change record
            self.assertTrue(K.cross_identity([K.identity(1, "ABC", "2026-12-09", "A", "bot 1"),
                                              K.identity(2, "ABC", "2026-12-09", "B", "bot 3")], ticker_file=tf, changes_file=cf))

    def test_financial_record_rejects_a_value_available_before_its_filing(self):
        r = json.loads(PIT[0].read_text())["records"][0]
        self.assertEqual(K.check_financial(r), [])
        bad = dict(r, available_at=r["filed"] + "T00:00:00Z")
        bad["available_at"] = (K._day(r["filed"]).replace(year=K._day(r["filed"]).year - 1)).isoformat() + "T12:00:00Z"
        self.assertIn("available before it was filed", K.check_financial(bad))
        self.assertTrue(K.check_financial(dict(r, available_at=r["filed"])))              # a bare date has no zone (AT-1)
        self.assertTrue(K.check_financial(dict(r, accession="123")))

    def test_availability_needs_a_zone(self):
        self.assertIsNone(K.parse_time("2022-03-31"))
        self.assertIsNone(K.parse_time("2022-03-31T20:30:00"))
        self.assertTrue(K.known_by("2022-03-31T20:00:00Z", "2022-03-31T16:30:00-04:00"))
        self.assertFalse(K.known_by("2022-03-31T20:31:00Z", "2022-03-31T16:30:00-04:00"))
        with self.assertRaises(ValueError):
            K.known_by("2022-03-31", "2022-03-31T20:30:00Z")

    def test_price_bars_reject_disorder_and_impossible_ranges(self):
        rows = K.bars_from_fb631_csv(CASE / "snapshot" / "prices_JNJ.csv")
        self.assertEqual(K.check_bars(rows), [])
        swapped = rows[:5] + [rows[3]] + rows[6:10]
        self.assertTrue(K.check_bars(swapped))
        broken = copy.deepcopy(rows[:3])
        broken[1]["high"] = broken[1]["low"] - 1
        self.assertTrue(K.check_bars(broken))
        broken = copy.deepcopy(rows[:3])
        broken[2]["close"] = -1
        self.assertTrue(K.check_bars(broken))

    def test_three_price_formats_meet_in_one_shape(self):
        a = K.bars_from_fb631_csv(CASE / "snapshot" / "prices_SPY.csv")
        b = K.bars_from_history_csv(ROOT / "data" / "history.csv", "SPY")
        common = sorted({x["date"] for x in a} & {x["date"] for x in b})
        self.assertGreater(len(common), 500)
        A, B = {x["date"]: x for x in a}, {x["date"]: x for x in b}
        # both are Yahoo raw closes: they must agree to the cent on every shared day
        diffs = [d for d in common if abs(A[d]["close"] - B[d]["close"]) > 0.011]
        self.assertLess(len(diffs) / len(common), 0.01, diffs[:5])

    def test_strategy_input_catches_a_leaked_price_and_a_late_news_item(self):
        from tools.fb631 import cohort as CO
        c = CO.load_case(CASE / "snapshot")
        cut = json.loads((CASE / "decision" / "decision.json").read_text())["decision_timestamp"]
        self.assertEqual(K.check_strategy_input(c, cut), [])
        leaked = dict(c, rows=c["rows"] + [dict(c["rows"][-1], date="2023-01-03")])
        self.assertTrue(any("after the decision day" in m for m in K.check_strategy_input(leaked, cut)))
        late = dict(c, news={"items": [{"headline": "x", "published_at": "2023-01-03T12:00:00Z"}]})
        self.assertTrue(any(m.startswith("leak:") for m in K.check_strategy_input(late, cut)))

    def test_risk_review_cannot_approve_over_a_failed_check(self):
        rr = json.loads((CASE / "decision" / "decision.json").read_text())["decision"]["risk_review"]
        self.assertEqual(K.check_risk(rr), [])
        bad = copy.deepcopy(rr)
        bad["checks"][0]["result"] = "FAIL"
        bad["decision"] = "APPROVE (paper only)"
        self.assertTrue(any("approved with failed checks" in m for m in K.check_risk(bad)))
        self.assertTrue(K.check_risk(dict(rr, checks=[])))

    def test_audit_verdict_is_never_better_than_its_worst_check(self):
        a = K.audit("x", [{"check": "a", "result": "MATCH"}, {"check": "b", "result": "DISCREPANCY"}], "t", "s")
        self.assertEqual(a["verdict"], "FAIL")
        self.assertEqual(K.check_audit(a), [])
        self.assertTrue(K.check_audit(dict(a, verdict="PASS")))
        u = K.audit("x", [{"check": "a", "result": "LOOKS FINE"}], "t", "s")
        self.assertEqual(u["verdict"], "FAIL")                               # an unknown word is never read as a pass

    def test_record_ids_and_note_names(self):
        self.assertEqual(K.check_record_id("hypothesis", "H-046"), [])
        self.assertTrue(K.check_record_id("hypothesis", "H46"))
        self.assertTrue(K.check_note_names({"A": ["Wiki/A.md", "Company/A.md"]}))
        self.assertTrue(K.check_note_names({"a|b": ["Wiki/a|b.md"]}))

    def test_checkpoint_needs_a_label_and_a_time(self):
        self.assertEqual(K.check_checkpoint({"project": "X", "updated": "2026-12-06"}), [])
        self.assertTrue(K.check_checkpoint({"updated": "2026-12-06"}))
        self.assertTrue(K.check_checkpoint({"version": "1"}))


if __name__ == "__main__":
    unittest.main()


class Research(unittest.TestCase):
    """BOT 2's point-in-time research retrieval."""

    def test_nothing_after_the_cutoff_and_the_filter_is_visible(self):
        from tools.fb66 import research as R
        for q, t in (("200406", "2022-01-20T00:00:00Z"), ("NVDA", "2026-12-04T00:00:00Z"), ("NVDA", "2026-12-06T12:00:00Z")):
            d = R.dossier(q, t)
            cut = K.parse_time(t)
            self.assertTrue(all(K.parse_time(x["available_at"]) <= cut for x in d["items"]), q)
            for v in (d.get("sec") or {}).get("values", {}).values():
                self.assertLessEqual(K.parse_time(v["available_at"]), cut)
        early = R.dossier("200406", "2022-01-20T00:00:00Z")
        self.assertGreater(sum(early["excluded_after_cutoff"].values()), 0)

    def test_a_decision_computed_later_is_not_known_on_its_simulated_date(self):
        # BOT 3 computed its 2022 JNJ decision on 5 Dec 2026: a dossier dated 2022 must not contain it (hindsight)
        from tools.fb66 import research as R
        d = R.dossier("200406", "2022-03-31T20:30:00Z")
        self.assertFalse([x for x in d["items"] if x["category"].startswith("investment decision")])
        self.assertIn("investment decision (BOT 3, FB63.1)", d["excluded_after_cutoff"])
        later = R.dossier("200406", "2026-12-06T00:00:00Z")
        self.assertTrue([x for x in later["items"] if x["category"].startswith("investment decision")])

    def test_sec_values_agree_with_bot3_on_every_case(self):
        # BOT 2's own selection, BOT 3's concept map: the same revenue, net income and cash flow at each cutoff
        from tools.fb66 import research as R
        n = 0
        for dec in sorted((ROOT / "data" / "fb631" / "cases").glob("*/decision/decision.json")):
            d = json.loads(dec.read_text())
            ft = d["decision"].get("fundamental_table") or {}
            if not ft.get("years"):
                continue
            last = ft["years"][-1]
            sv = R.sec_values(int(d["company"]["cik"]), d["decision_timestamp"])["values"]
            for mine, theirs in (("revenue", "revenue"), ("net_income", "net_income"), ("operating_cash_flow", "ocf")):
                if last.get(theirs) is None:
                    continue
                self.assertEqual(sv[mine]["period_end"], last["fiscal_year_end"], (d["case"], mine))
                self.assertAlmostEqual(sv[mine]["value"], last[theirs], delta=0.5, msg=(d["case"], mine))
                n += 1
        self.assertGreaterEqual(n, 90)

    def test_a_later_restatement_is_invisible_before_it_was_filed(self):
        from tools.fb66 import research as R
        recs, _, _ = R._pit_records(200406, "2022-03-31T20:30:00Z")
        later = [r for r in recs if (r.get("revision") or 1) > 1]
        self.assertTrue(later, "JNJ has restated values in its filings")
        r = later[0]
        before = K.parse_time(r["available_at"]).replace(microsecond=0)
        from datetime import timedelta
        t = (before - timedelta(minutes=1)).isoformat()
        from bot.reality import pit as P
        seen = P.as_of(recs, t.replace("+00:00", "Z"))
        self.assertNotIn(r["source_id"], {x["source_id"] for x in seen.values() if x.get("revision") == r["revision"]})

    def test_identity_resolution_and_determinism(self):
        from tools.fb66 import research as R
        self.assertEqual(R.resolve("ZZZZQ", "2026-12-01T00:00:00Z")["status"], "UNRESOLVED")
        self.assertEqual(R.resolve("NVDA", "2026-12-04T00:00:00Z")["cik"], 1045810)
        self.assertEqual(R.resolve("SMR", "2023-06-30T20:00:00Z")["status"], "RESOLVED WITH CAVEAT")      # current ticker file, old date
        a, b = R.dossier("200406", "2022-03-31T20:30:00Z"), R.dossier("200406", "2022-03-31T20:30:00Z")
        self.assertEqual(a["sha256"], b["sha256"])
        self.assertEqual(K.check_record_id("dossier", a["id"]), [])
        with self.assertRaises(ValueError):
            R.dossier("NVDA", "2026-12-04")                                  # a bare date has no zone (AT-1)


class CrossBot(unittest.TestCase):
    """The independent execution and accounting, and the whole chain on the development case."""

    def _bars(self, closes, lows=None, vols=None, opens=None):
        out = []
        for i, c in enumerate(closes):
            o = (opens or closes)[i]
            out.append({"date": f"2025-10-{i + 1:02d}", "open": o, "high": max(o, c) + 1, "low": (lows or [min(o, c) - 1] * len(closes))[i],
                        "close": c, "volume": (vols or [1e7] * len(closes))[i]})
        return out

    def test_bot2_simulation_matches_bot3_rule_on_edge_cases(self):
        from tools.fb66 import crossbot as X
        from tools.fb631 import strategy as ST
        order = {"qty": 100, "stop": 85.0, "equity": 100000.0}
        cases = [
            (self._bars([100, 101, 102, 103]), {}),                                          # held to the horizon
            (self._bars([100, 95, 90, 99], lows=[99, 94, 84, 98]), {}),                       # stopped on day 3
            (self._bars([100, 101, 102, 103]), {"2025-10-03": 1.5}),                         # a dividend while held
            (self._bars([100, 101, 102, 103]), {"2025-10-01": 9.0}),                         # ex date on the entry day: not earned
            (self._bars([100, 101, 102], vols=[5000, 1e7, 1e7]), {}),                        # 1% volume cap: 50 shares
            (self._bars([100, 98, 97], lows=[80, 97, 96]), {}),                               # stop on the entry day
        ]
        for rows, divs in cases:
            a = ST.trade(rows, order, "2025-10-31", divs)
            b = X.simulate(rows, order, "2025-10-31", divs)
            self.assertTrue(b["filled"])
            for k in ("entry", "exit", "qty", "reason"):
                self.assertEqual(a[k], b[k], (k, divs))
            for k in ("fill", "exit_price", "return", "dividends"):
                self.assertAlmostEqual(a[k], b[k], places=9)
            self.assertTrue(X.reconcile(b, 100000.0)["ok"])

    def test_reconcile_catches_a_missing_event(self):
        from tools.fb66 import crossbot as X
        b = X.simulate(self._bars([100, 101, 102]), {"qty": 10, "stop": 50.0, "equity": 1000.0}, "2025-10-31", {})
        b["ledger"] = b["ledger"][:-1]                                                        # drop the sale
        self.assertFalse(X.reconcile(b, 1000.0)["ok"])

    @unittest.skipUnless(__import__("importlib.util").util.find_spec("numpy"), "numpy not installed: BOT 3's engine (tools/fb46/cio -> tools/factor_data) needs it")
    def test_the_chain_runs_on_the_development_case_only(self):
        from tools.fb66 import crossbot as X
        r = X.run(save=False)
        self.assertEqual(r["summary"]["result"], "PASS WITH BLOCKERS")
        res = {s["stage"]: s["result"] for s in r["stages"]}
        self.assertEqual([k for k, v in res.items() if v not in ("PASS", "NOT RUN")], [])
        self.assertIn("development", r["case"])
        self.assertTrue(r["blockers"])                    # a live hand-off between sessions is not claimed
        # the preserved 63.0 case is read, never written
        import hashlib
        man = (ROOT / "data" / "fb63" / "snapshot" / "MANIFEST.json")
        self.assertEqual(hashlib.sha256(man.read_bytes()).hexdigest(), X.load_case63()["_manifest_sha"])

    def test_memory_is_found_only_after_it_was_written(self):
        from tools.fb46.common import chain_read, chain_verify
        p = ROOT / "state" / "fb66" / "research_memory.jsonl"
        if not p.exists():
            self.skipTest("no memory journal yet (python -m tools.fb66 crossbot --save)")
        self.assertTrue(chain_verify(p)[0])
        from tools.fb66 import research as R
        first = chain_read(p)[0]
        cik = first["body"]["company"]["cik"]
        before = R.dossier(str(cik), "2025-09-30T20:30:00Z")
        after = R.dossier(str(cik), first["recorded_at"])
        self.assertFalse([x for x in before["items"] if x["category"] == "research memory (FB66)"])
        self.assertTrue([x for x in after["items"] if x["category"] == "research memory (FB66)"])


class IndependentAudit(unittest.TestCase):
    """BOT 2's audit of the FB63.1 cases passes them as they are and catches tampering."""

    def test_a_real_case_passes_and_a_tampered_one_fails(self):
        import shutil
        import tempfile
        from tools.fb66 import audit631 as A
        from tools.fb631 import strategy as ST
        ST.env_dir()
        ST.sessions()
        a = A.audit_case(CASE)
        self.assertEqual(a["verdict"], "PASS", a["checks"])
        tmp = Path(tempfile.mkdtemp()) / CASE.name
        shutil.copytree(CASE, tmp)
        try:
            d = json.loads((tmp / "decision" / "decision.json").read_text())
            d["protocol_decision"] = "BUY CANDIDATE APPROVED FOR HISTORICAL SIMULATION"        # rewrite history
            (tmp / "decision" / "decision.json").write_text(json.dumps(d))
            b = A.audit_case(tmp)
            self.assertEqual(b["verdict"], "FAIL")
            self.assertEqual(next(c for c in b["checks"] if c["check"].startswith("S1"))["result"], "FAIL")
            (tmp / "snapshot" / "prices_JNJ.csv").write_text((tmp / "snapshot" / "prices_JNJ.csv").read_text() + "2023-01-03,1,1,1,1,1,1\n")
            c = A.audit_case(tmp)
            self.assertIn("FAIL", [x["result"] for x in c["checks"] if x["check"][:2] in ("S1", "S2")])
        finally:
            shutil.rmtree(tmp.parent)


class Dashboard(unittest.TestCase):
    """The Validation Command Center shows only what files say."""

    def test_missing_sources_are_said_not_filled_in(self):
        from tools.fb66 import dashboard as D
        g = D.gather()
        g["fb64"] = {"found": []}
        g["fb64_report"], g["fb64_improve"], g["fb64_protocol"] = None, None, None
        g["indep"], g["crossbot"], g["gate"], g["contracts"] = None, None, None, None
        txt = D.note(g)
        self.assertIn("NOT STARTED", txt)
        self.assertNotIn("Readiness: READY", txt)
        self.assertNotIn("independent audit** (", txt)
        self.assertIn("Approved historical investments: 0", txt)
        self.assertNotIn("Sharpe", txt)

    def test_checkpoint_meets_the_checkpoint_contract(self):
        from tools.fb66 import dashboard as D
        cp = D.checkpoint(D.gather())
        self.assertEqual(K.check_checkpoint(cp), [])
        self.assertFalse(cp["status"]["FB67"]["started"])
        self.assertTrue(cp["not_done"])
