"""Tests for bot/learn (Financial Brain 39.0). Standard library only; every log lives in a temporary folder."""
import json
import math
import random
import tempfile
import unittest
from pathlib import Path

from bot.learn import core as C
from bot.learn import demo as DM
from bot.learn import evaluate as E
from bot.learn import forecast as F
from bot.learn import review as RV
from bot.learn import training as T


class Tmp(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.dir = Path(self._d.name)

    def tearDown(self):
        self._d.cleanup()

    def log(self, name="j.jsonl"):
        return C.Log(self.dir / name)


class Journal(Tmp):
    def test_chain_and_idempotent_append(self):
        J = self.log()
        a, new1 = J.append("decision", "D-1", {"x": 1}, "test")
        b, new2 = J.append("decision", "D-1", {"x": 2}, "test")
        self.assertTrue(new1)
        self.assertFalse(new2)
        self.assertEqual(b["data"], {"x": 1})                 # the first record stands
        J.append("outcome", "D-1~OUT", {"r": 1.0}, "test", ref="D-1")
        self.assertEqual(J.load()[1]["prev"], a["hash"])
        self.assertTrue(J.verify()[0])

    def test_edit_is_detected(self):
        J = self.log()
        for i in range(3):
            J.append("decision", f"D-{i}", {"x": i}, "test")
        lines = J.path.read_text().splitlines()
        rec = json.loads(lines[1])
        rec["data"]["x"] = 99
        lines[1] = json.dumps(rec)
        J.path.write_text("\n".join(lines) + "\n")
        ok, probs = C.Log(J.path).verify()
        self.assertFalse(ok)
        self.assertTrue(any("edited" in p for p in probs))

    def test_deletion_is_detected(self):
        J = self.log()
        for i in range(3):
            J.append("decision", f"D-{i}", {"x": i}, "test")
        lines = J.path.read_text().splitlines()
        J.path.write_text("\n".join([lines[0], lines[2]]) + "\n")
        ok, probs = C.Log(J.path).verify()
        self.assertFalse(ok)
        self.assertTrue(any("removed" in p or "broken" in p for p in probs))

    def test_amendment_keeps_the_original(self):
        J = self.log()
        J.append("decision", "LT-1", {"equity": 100.0}, "test")
        J.amend("LT-1", {"equity_with_payouts": 105.0}, "payout omitted", "test")
        v = J.view("LT-1")
        self.assertEqual(v["original"], {"equity": 100.0})
        self.assertEqual(v["data"]["equity_with_payouts"], 105.0)
        self.assertEqual(len(v["amendments"]), 1)
        self.assertEqual(J.get("LT-1")["data"], {"equity": 100.0})
        self.assertTrue(J.verify()[0])
        with self.assertRaises(KeyError):
            J.amend("nope", {}, "x", "test")

    def test_torn_last_line_is_moved_aside(self):
        J = self.log()
        J.append("decision", "D-1", {"x": 1}, "test")
        with J.path.open("a") as f:
            f.write('{"seq": 2, "id": "D-2", "kind": "deci')        # a crash mid-write
        J2 = C.Log(J.path)
        self.assertEqual(len(J2.load()), 1)
        self.assertFalse(J2.verify()[0])
        with self.assertRaises(RuntimeError):
            J2.append("decision", "D-3", {}, "test")
        aside = J2.repair()
        self.assertTrue((self.dir / aside).exists())
        J2.append("decision", "D-3", {}, "test")
        self.assertTrue(C.Log(J.path).verify()[0])

    def test_a_bad_line_in_the_middle_is_not_a_torn_write(self):
        J = self.log()
        J.append("decision", "D-1", {}, "test")
        J.append("decision", "D-2", {}, "test")
        lines = J.path.read_text().splitlines()
        J.path.write_text("\n".join([lines[0], "garbage", lines[1]]) + "\n")
        with self.assertRaises(ValueError):
            C.Log(J.path).load()


class Lessons(Tmp):
    def test_status_rules_and_owner_approval(self):
        L = self.log("l.jsonl")
        with self.assertRaises(ValueError):
            C.add_lesson(L, "L-X", title="x", status="APPROVED")
        C.add_lesson(L, "L-1", title="x", category="process", status="HYPOTHESIS PROPOSED")
        with self.assertRaises(ValueError):
            C.set_status(L, "L-1", "APPROVED", "skip the tests")            # not an allowed step
        C.set_status(L, "L-1", "PAPER VALIDATED", "worked")
        with self.assertRaises(PermissionError):
            C.set_status(L, "L-1", "APPROVED", "no owner")
        with self.assertRaises(PermissionError):
            C.set_status(L, "L-1", "APPROVED", "wrong person", approval={"by": "bot", "ref": "x"})
        C.set_status(L, "L-1", "APPROVED", "owner said yes", approval={"by": "owner", "ref": "chat 4 Dec"})
        self.assertEqual(C.fold_lessons(L)["L-1"]["status"], "APPROVED")
        self.assertEqual(len(C.fold_lessons(L)["L-1"]["history"]), 3)

    def test_unknown_category_refused(self):
        with self.assertRaises(ValueError):
            C.add_lesson(self.log("l.jsonl"), "L-1", title="x", category="vibes")

    def test_transfer_needs_validation(self):
        L = self.log("l.jsonl")
        C.add_lesson(L, "L-1", title="x", category="process", bots=["day-trader"], status="DISCOVERED")
        self.assertEqual(C.relevant_lessons(L, bot="long-term"), [])
        C.request_transfer(L, "L-1", "long-term", "different horizon", None, "candidate only")
        self.assertEqual(C.relevant_lessons(L, bot="long-term"), [])           # unvalidated: not shared
        C.add_lesson(L, "L-2", title="y", category="process", bots=["day-trader"], status="DISCOVERED")
        C.request_transfer(L, "L-2", "long-term", "same mechanism", True, "tested separately")
        self.assertEqual([x["lesson"] for x in C.relevant_lessons(L, bot="long-term")], ["L-2"])
        self.assertEqual(len(C.relevant_lessons(L, bot="day-trader")), 2)

    def test_negative_knowledge_is_kept(self):
        L = self.log("l.jsonl")
        C.add_lesson(L, "L-1", title="MACD loses", category="strategy", status="BACKTESTED", negative_knowledge=True)
        C.set_status(L, "L-1", "REJECTED", "the idea is dead")
        self.assertEqual([x["lesson"] for x in C.relevant_lessons(L)], ["L-1"])


class Versions(Tmp):
    def test_immutable_and_owner_only_champion(self):
        V = self.log("v.jsonl")
        C.add_version(V, "rule", "v1", family="f", role="challenger", params={"a": 1})
        with self.assertRaises(ValueError):
            C.add_version(V, "rule", "v1", family="f", params={"a": 2})
        with self.assertRaises(PermissionError):
            C.add_version(V, "rule", "v2", family="f", role="champion", params={"a": 2})
        with self.assertRaises(PermissionError):
            C.set_role(V, "rule@v1", "champion", "looks good")
        C.set_role(V, "rule@v1", "champion", "approved", approval={"by": "owner", "ref": "chat"})
        self.assertEqual(C.champion(V, "f")["id"], "rule@v1")
        self.assertEqual(C.versions(V)["rule@v1"]["params"], {"a": 1})
        C.add_version(V, "rule", "v2", family="f", params={"a": 2, "b": 1})
        self.assertEqual(C.diff_versions(C.versions(V)["rule@v1"], C.versions(V)["rule@v2"]), {"a": (1, 2), "b": (None, 1)})


def decision(**kw):
    d = {"bot": "day-trader", "strategy": "orb-pair", "version": "orb-pair@v1", "action": "enter", "side": "LONG",
         "instrument": {"ticker": "SPY", "asset_class": "ETF"}, "planned": {"risk_usd": 500.0, "stop": 1, "target": 2},
         "portfolio": {"same_direction_before": 0}, "thesis": "t", "evidence": {}}
    d.update(kw)
    return {"id": "DT-2026-12-01-orb-pair-SPY-1005", "data": d}


def outcome(**kw):
    o = {"exit_ts": "2026-12-01T20:55:00Z", "exit_date": "2026-12-01", "how": "stopped out", "r": -1.0, "pnl_usd": -500.0,
         "carried_overnight": False, "costs": {"entry_bp": 1.0, "exit_bp": 1.0}}
    o.update(kw)
    return {"id": "DT-2026-12-01-orb-pair-SPY-1005~OUT", "data": o}


class Reviews(unittest.TestCase):
    def test_compliant_loss_is_not_a_mistake(self):
        rv = RV.review(decision(), outcome())
        self.assertEqual(rv["mistakes"], [])
        self.assertEqual(rv["non_error"]["kind"], "valid thesis, unfavourable outcome")
        self.assertEqual(len(rv["questions"]), 15)
        self.assertEqual(rv["grid"], "sound decision / bad outcome")

    def test_win_carried_overnight_is_a_mistake(self):
        rv = RV.review(decision(), outcome(r=1.5, how=None, exit_date="2026-12-02", exit_ts="2026-12-02T14:31:00Z",
                                           carried_overnight=True))
        self.assertIn("position carried overnight", [m["kind"] for m in rv["mistakes"]])
        self.assertEqual(rv["execution_quality"], "flawed")

    def test_slippage_and_size_and_loss_beyond_plan(self):
        kinds = [m["kind"] for m in RV.review(decision(), outcome(costs={"entry_bp": 9.0, "exit_bp": 1.0}))["mistakes"]]
        self.assertEqual(kinds, ["slippage"])
        big = decision(planned={"risk_usd": 700.0})
        self.assertIn("excessive position size", [m["kind"] for m in RV.review(big, outcome())["mistakes"]])
        self.assertIn("risk-limit violation", [m["kind"] for m in RV.review(decision(), outcome(r=-2.5))["mistakes"]])

    def test_recurring(self):
        rows = [{"trade": t, "mistakes": [{"category": "execution", "kind": "slippage"}]} for t in ("a", "b")]
        self.assertEqual(RV.recurring(rows)[0]["count"], 2)
        self.assertEqual(RV.recurring(rows[:1]), [])


class Regime(unittest.TestCase):
    def test_point_in_time(self):
        from bot.learn import regime as RG

        class S:
            pass
        rng = random.Random(1)
        dates = [f"D{i:04d}" for i in range(400)]
        lv = [100.0]
        for _ in range(399):
            lv.append(lv[-1] * math.exp(rng.gauss(0.0003, 0.01)))
        s = S()
        s.dates, s.levels = dates, {"US": list(lv), "BONDS": [100.0] * 400}
        a = RG.classify("D0350", s)
        s.levels["US"][350:] = [x * 0.5 for x in s.levels["US"][350:]]       # a crash ON and after the day
        b = RG.classify("D0350", s)
        self.assertEqual(a, b)                                               # only earlier closes are used
        self.assertEqual(a["as_of"], "D0349")


class Evaluation(Tmp):
    def series(self, n, mu, sd=0.01, seed=0):
        rng = random.Random(seed)
        return [rng.gauss(mu, sd) for _ in range(n)]

    def dates(self, n):
        from datetime import date, timedelta
        d, out = date(2016, 1, 4), []
        while len(out) < n:
            if d.weekday() < 5:
                out.append(d.isoformat())
            d += timedelta(days=1)
        return out

    def test_splits_purge_and_embargo(self):
        ds = self.dates(1500)
        sp = E.splits(ds, "2018-12-31", "2019-12-31", horizon=5, embargo=3)
        self.assertLess(max(sp["dev"]) + 5, min(sp["validation"]))
        self.assertLess(max(sp["validation"]) + 3, min(sp["test"]))
        self.assertTrue(all(ds[i] <= "2018-12-31" for i in sp["dev"]))
        self.assertTrue(all(ds[i] > "2019-12-31" for i in sp["test"]))
        self.assertGreater(sp["purged_and_embargoed"], 0)

    def test_walk_forward_folds_never_train_on_the_future(self):
        ds = self.dates(1500)
        for f in E.walk_forward_folds(ds, "2016-12-31", "2020-12-31", horizon=2, embargo=5):
            self.assertLess(max(f["train"]) + 5, min(f["test"]))
            self.assertTrue(all(ds[i][:4] == f["year"] for i in f["test"]))

    def test_criteria_first_and_holdout_only_after_validation(self):
        ds = self.dates(1500)
        sp = E.splits(ds, "2018-12-31", "2019-12-31")
        Cl, H = self.log("c.jsonl"), self.log("h.jsonl")
        champ = self.series(1500, 0.0004, seed=1)
        worse = self.series(1500, -0.0004, seed=2)
        out = E.evaluate(Cl, H, "worse", "fam", champ, worse, ds, sp, dataset="t")
        self.assertEqual(out["decision"], "REJECT")
        self.assertEqual(len(H.load()), 0)                                   # the holdout was not touched
        kinds = [r["kind"] for r in Cl.load()]
        self.assertEqual(kinds, ["criteria", "evaluation"])                  # criteria written first
        self.assertEqual(Cl.load()[1]["ref"], Cl.load()[0]["id"])

    def test_second_look_at_the_holdout_is_not_independent(self):
        ds = self.dates(1500)
        sp = E.splits(ds, "2018-12-31", "2019-12-31")
        Cl, H = self.log("c.jsonl"), self.log("h.jsonl")
        champ = [0.0] * 1500
        better = self.series(1500, 0.002, sd=0.01, seed=3)
        meta = {"symbols": ["SPY"], "selection": "predefined", "declared_changes": [], "actual_changes": [],
                "extra_cost_series": [0.0] * 1500, "n_trials": 1}
        first = E.evaluate(Cl, H, "b1", "fam", champ, better, ds, sp, meta=meta, dataset="t")
        self.assertEqual(first["prior_test_touches"], 0)
        second = E.evaluate(Cl, H, "b2", "fam", champ, better, ds, sp, meta=meta, dataset="t")
        self.assertEqual(second["prior_test_touches"], 1)
        self.assertFalse(second["decision"].startswith("RECOMMEND"))
        self.assertIn("not independent", second["reason"])

    def test_deflated_sharpe_falls_with_more_trials(self):
        r = self.series(1000, 0.0008, seed=4)
        self.assertGreater(E.deflated_sharpe(r, 1), E.deflated_sharpe(r, 1000))

    def test_bootstrap(self):
        a = self.series(800, 0.003, seed=5)
        self.assertLess(E.block_bootstrap_p(a, [0.0] * 800), 0.05)
        self.assertGreater(E.block_bootstrap_p(a, a), 0.4)

    def test_risk_review_flags_leakage_and_undeclared_changes(self):
        ds = self.dates(1500)
        sp = E.splits(ds, "2018-12-31", "2019-12-31")
        r = self.series(1500, 0.0005, seed=6)
        rr = E.risk_review(r, r, ds, sp, {"symbols": ["SPY"], "selected_through": "2020-06-30", "declared_changes": ["a"],
                                          "actual_changes": ["a", "b"], "extra_cost_series": [0.0] * 1500})
        failed = {c["check"] for c in rr["checks"] if not c["pass"]}
        self.assertIn("data leakage", failed)
        self.assertIn("unintended changes", failed)
        self.assertFalse(rr["pass"])

    def test_stability_flags_a_fading_rule(self):
        ds = self.dates(1500)
        r = self.series(750, 0.002, seed=7) + self.series(750, -0.001, seed=8)
        st = E.stability(r, ds)
        self.assertTrue(st["unstable"])
        self.assertTrue(st["why"])

    def test_stability_flags_a_candidate_that_fades_after_selection(self):
        ds = self.dates(1000)
        r = self.series(700, 0.0015, seed=9) + self.series(300, 0.0, seed=10)
        st = E.stability(r, ds, selected_through=ds[699])
        self.assertTrue(st["unstable"])
        self.assertTrue(any("after it was chosen" in w for w in st["why"]))

    def test_prospective_check_waits_for_its_review_point(self):
        self.assertTrue(E.prospective_check([1.0, -1.0, 2.0], 0.03)["verdict"].startswith("collecting"))
        bad = E.prospective_check([-1.0] * 60 + [1.0] * 40, 0.03, reviews_at=(100,))
        self.assertIn("INCONSISTENT", bad["verdict"])


class Forecasts(Tmp):
    def test_brier(self):
        self.assertEqual(F.brier({"target": 1.0, "stop": 0.0, "neither": 0.0}, "target"), 0.0)
        self.assertAlmostEqual(F.brier({"target": 0.0, "stop": 1.0, "neither": 0.0}, "target"), 2.0)

    def test_score_needs_outcomes(self):
        J = self.log()
        J.append("forecast", "FC-1", {"probabilities": {"target": 0.4, "stop": 0.5, "neither": 0.1}}, "t")
        self.assertEqual(F.score(J)["scored"], 0)
        J.append("forecast_outcome", "FC-1~OUT", {"outcome": "stop"}, "t", ref="FC-1")
        s = F.score(J)
        self.assertEqual(s["scored"], 1)
        self.assertEqual(s["verdict"], "too few scored forecasts to judge")

    def test_replay(self):
        bars = [{"hm": "10:00", "o": 100, "h": 101, "l": 99.5, "c": 100.5}, {"hm": "10:05", "o": 100.5, "h": 104.5, "l": 98.9, "c": 104}]
        self.assertEqual(F.replay(bars, "10:00", 99.0, 104.0)["outcome"], "stop")       # both in one bar: stop first
        gap = [{"hm": "10:00", "o": 100, "h": 100.2, "l": 99.8, "c": 100}, {"hm": "10:05", "o": 105, "h": 106, "l": 104.5, "c": 105}]
        self.assertEqual(F.replay(gap, "10:00", 99.0, 104.0)["exit"], 105)                # gapped through: the open
        late = [{"hm": "15:50", "o": 100, "h": 100.5, "l": 99.8, "c": 100.2}, {"hm": "15:55", "o": 100.3, "h": 100.4, "l": 100, "c": 100.1}]
        res = F.replay(late, "15:50", 99.0, 104.0)
        self.assertEqual((res["outcome"], res["exit_hm"]), ("neither", "15:55"))
        self.assertEqual(F.replay([], "10:00", 99, 104)["outcome"], "unknown")


class OrbDecisionLog(Tmp):
    def bars(self, base, path):
        hms = ["09:30", "09:35", "09:40", "09:45", "09:50", "09:55"]
        return [{"hm": h, "o": base + a, "h": base + a + 0.2, "l": base + a - 0.2, "c": base + a + 0.1} for h, a in zip(hms, path)]

    def test_evidence_and_log(self):
        from datetime import date
        from bot import daytrade_live as dl
        bars = {"SPY": self.bars(600, [0, 0.1, 0, 0.5, 1.0, 1.2]), "QQQ": self.bars(500, [0, 0.1, 0, 0.2, 0.9, 1.0])}
        ev = dl.orb_evidence(bars, "SPY", {"SPY": 590.0})
        self.assertEqual(ev["mine"]["range"], [599.8, 600.3])
        self.assertEqual(ev["mine"]["break"]["side"], "buy")
        self.assertEqual(ev["other"]["symbol"], "QQQ")
        self.assertEqual(ev["sma20"], 590.0)
        self.assertIn("error", dl.orb_evidence({"SPY": [{"hm": "09:30"}] * 4}, "SPY", None))   # malformed bars: no exception
        old = dl.STATE
        try:
            dl.STATE = self.dir / "dt.json"
            dl.orb_log(date(2026, 12, 7), "SPY", "skip", "test", ev)
            dl.orb_log(date(2026, 12, 7), "QQQ", "enter", "test", ev, {"side": "buy", "ref": 501.0})
            st = json.loads(dl.STATE.read_text())
            self.assertEqual([x["decision"] for x in st["orb_log"]], ["skip", "enter"])
            self.assertEqual(st["orb_log"][1]["plan"]["ref"], 501.0)
            dl.STATE = self.dir                                        # a directory: the write fails
            msgs = []
            dl.orb_log(date(2026, 12, 7), "SPY", "skip", "test", ev, log=msgs.append)   # must not raise
            self.assertTrue(msgs and "not written" in msgs[0])
        finally:
            dl.STATE = old

    def test_orb_pair_entry_is_checked_when_the_evidence_exists(self):
        ev = {"mine": {"range": [599.8, 600.3], "break": {"bar": "09:45", "side": "buy"}},
              "other": {"range": [499.8, 500.3], "break": {"bar": "09:50", "side": "buy"}}, "sma20": 590.0}
        good = decision(evidence={"orb": {"evidence": ev, "plan": {"bar": "09:50", "ref": 601.1}}})
        self.assertEqual(RV.review(good, outcome())["mistakes"], [])
        against = dict(ev, sma20=610.0)
        bad = decision(evidence={"orb": {"evidence": against, "plan": {"bar": "09:50", "ref": 601.1}}})
        self.assertIn("incorrect entry condition", [m["kind"] for m in RV.review(bad, outcome())["mistakes"]])


class PointInTimeAndTraining(unittest.TestCase):
    def test_facts_are_hidden_until_public(self):
        v = DM.visible(DM.NVDA, "2026-05-21")
        self.assertIn(("revenue", "2026-04-26"), v)
        self.assertNotIn(("revenue", "2026-07-26"), v)                       # published 26 Aug 2026
        self.assertTrue(all(x["public"] <= "2026-05-21" for x in v.values()))

    def test_type_c_is_not_pretended(self):
        self.assertFalse(T.available())
        with self.assertRaises(NotImplementedError):
            T.train()


if __name__ == "__main__":
    unittest.main()
