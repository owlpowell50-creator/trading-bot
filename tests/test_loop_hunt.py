"""The strategy hunt (tools/loop/catalogue.py, hunt.py) and its 17 strategy modules (PLAYBOOK section 29)."""
import hashlib
import json
import random
import tempfile
import unittest
from pathlib import Path

from tools.loop import backtest as B, catalogue as CAT, data as D, hunt as H, library
from tools.loop.strategies import BUILT_IN, all_ids, load

HUNT_MODULES = [s for s in all_ids() if s not in BUILT_IN and not s.startswith("user_")]


def _market(n=1100, seed=7):
    rng = random.Random(seed)
    days = [f"{2005 + k // 252}-{1 + (k % 252) // 21:02d}-{1 + (k % 252) % 21:02d}" for k in range(n)]
    closes = {}
    syms = set(D.TRADABLE) | {"BIL", "HYG", "CL=F"}
    for s in syms:
        x, col = 100.0, []
        for _ in range(n):
            x *= 1 + (0.00005 if s == "BIL" else rng.gauss(0.0003, 0.012))
            col.append(x)
        closes[s] = col
    for s, base in (("^VIX", 18.0), ("^VIX3M", 19.0), ("^TNX", 3.0), ("^IRX", 1.5)):
        closes[s] = [max(0.1, base + rng.gauss(0, base / 6)) for _ in range(n)]
    sp = closes["SPY"]
    closes["SPY.close"] = list(sp)
    closes["SPY.high"] = [c * (1 + abs(rng.gauss(0, 0.006))) for c in sp]
    closes["SPY.low"] = [c * (1 - abs(rng.gauss(0, 0.006))) for c in sp]
    return days, closes


class HuntStrategies(unittest.TestCase):
    def test_there_are_seventeen_hunt_modules_each_in_the_catalogue(self):
        cat = library.by_id()
        self.assertGreaterEqual(len(HUNT_MODULES), 20, HUNT_MODULES)
        for sid in HUNT_MODULES:
            m = load(sid)
            self.assertIn(m.LIBRARY_ID, cat, sid)
            self.assertEqual(cat[m.LIBRARY_ID]["module"], sid)
            self.assertTrue(set(m.UNIVERSE) <= set(D.TRADABLE) | set(D.stocks()), f"{sid} holds something outside TRADABLE")
            for s in getattr(m, "SIGNALS", ()):
                self.assertNotIn(s, m.UNIVERSE, f"{sid}: a signal series is never held")

    def test_no_look_ahead(self):
        """Targets decided at day i are the same when every later value is removed."""
        days, closes = _market()
        for sid in HUNT_MODULES:
            m = load(sid)
            full = m.targets(closes, days, m.PARAMS)
            self.assertEqual(len(full), len(days))
            for i in (300, 520, 790, 1050):
                cut = {s: c[:i + 1] + [None] for s, c in closes.items()}
                part = m.targets(cut, days[:i + 2], m.PARAMS)
                self.assertEqual(full[i], part[i], f"{sid} day {i}")

    def test_weights_are_long_only_and_unlevered_after_the_lock(self):
        days, closes = _market()
        for sid in HUNT_MODULES:
            m = load(sid)
            bt = B.run(m, m.PARAMS, days, closes)
            for w in bt["weights"]:                       # held weights drift with prices between rebalances
                self.assertTrue(all(x >= 0 for x in w.values()), sid)
                self.assertLessEqual(sum(w.values()), 1.0 + 1e-6, sid)
            for t in bt["trades"]:                        # every order's target respects the per-ETF cap
                self.assertTrue(all(x <= 0.8 + 1e-6 for x in t["to"].values()), f"{sid}: per-ETF cap")

    def test_ibs_buys_near_the_low_and_sells_near_the_high(self):
        m = load("ibs")
        days = ["2020-01-0%d" % k for k in range(1, 6)]
        hi, lo = [10.0] * 5, [9.0] * 5
        cl = [9.95, 9.05, 9.5, 9.95, 9.5]                 # IBS .95 .05 .5 .95 .5
        tg = m.targets({"SPY.high": hi, "SPY.low": lo, "SPY.close": cl, "SPY": cl}, days, m.PARAMS)
        self.assertEqual(tg[1], {"SPY": 1.0})
        self.assertIsNone(tg[2])
        self.assertEqual(tg[3], {})


class SecPointInTime(unittest.TestCase):
    def test_values_are_used_only_from_the_day_after_filing(self):
        import gzip
        from unittest import mock
        from tools.loop import sec
        rows = ["ticker,cik,concept,start,end,val,filed,form,fp",
                "XYZ,1,Assets,,2019-12-31,100,2020-02-20,10-K,FY",
                "XYZ,1,Assets,,2020-12-31,150,2021-02-20,10-K,FY",
                "XYZ,1,GrossProfit,2020-01-01,2020-12-31,30,2021-02-20,10-K,FY"]
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "f.csv.gz"
            with gzip.open(f, "wt") as g:
                g.write("\n".join(rows) + "\n")
            with mock.patch.object(sec, "FACTS", f):
                sec.facts.cache_clear()
                try:
                    self.assertIsNone(sec.asset_growth("XYZ", "2021-02-20"))         # filed that day: not yet known
                    self.assertAlmostEqual(sec.asset_growth("XYZ", "2021-02-21"), 0.5)
                    self.assertAlmostEqual(sec.gross_profitability("XYZ", "2021-02-21"), 0.2)
                    self.assertIsNone(sec.gross_profitability("XYZ", "2021-02-19"))  # 2019 assets, no 2019 GP
                finally:
                    sec.facts.cache_clear()


class Catalogue(unittest.TestCase):
    def test_every_entry_has_the_owner_fields_a_family_and_a_grade(self):
        cat = library.full()
        self.assertGreaterEqual(len(cat), 50)
        for e in cat:
            self.assertFalse(set(CAT.FIELDS) - set(e), e["id"])
            self.assertIn(e["family"], CAT.FAMILIES, e["id"])
            self.assertIn(e["grade"], CAT.GRADES, e["id"])
        self.assertEqual(len({e["id"] for e in cat}), len(cat), "ids are unique")

    def test_no_copied_links_only_identifiers(self):
        txt = Path(CAT.__file__).read_text()
        self.assertNotIn("http://", txt)
        self.assertNotIn("https://", txt)

    def test_social_media_ideas_are_grade_d_and_never_evidence(self):
        for e in library.full():
            if "social media" in str((e.get("source") or {}).get("where", "")):
                self.assertEqual(e["grade"], "D", e["id"])

    def test_shortlist_excludes_tested_and_out_of_scope(self):
        sl = H.shortlist()
        self.assertEqual(len(sl), H.SHORTLIST_N)
        by = library.by_id()
        for r in sl:
            st = by[r["id"]]["status"]
            self.assertFalse(st.startswith(("out of scope", "already tested")), r["id"])
        tot = [r["score"]["total"] for r in sl]
        self.assertEqual(tot, sorted(tot, reverse=True))

    def test_the_frozen_shortlist_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "s.json"
            p.write_text("{}")
            with self.assertRaises(FileExistsError):
                H.freeze(p)


class Watcher(unittest.TestCase):
    def test_parses_atom_and_tags_strategy_titles(self):
        xml = ("<feed><entry><id>http://arxiv.org/abs/2612.00001v2</id><title>Momentum  crashes in\n country ETF returns</title>"
               '<arxiv:primary_category term="q-fin.PM"/></entry><entry><id>http://arxiv.org/abs/2612.00002v1</id>'
               "<title>A stochastic calculus lemma</title></entry></feed>")
        ps = H.parse_arxiv_atom(xml)
        self.assertEqual([p["arxiv"] for p in ps], ["2612.00001", "2612.00002"])
        self.assertEqual(ps[0]["title"], "Momentum crashes in country ETF returns")
        self.assertIsNone(H.tag("A stochastic calculus lemma"))
        self.assertEqual(H.tag("Intraday momentum and the closing auction: a trading strategy"), "momentum")
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "seen.jsonl"
            a = H.record_arxiv(ps, log)
            b = H.record_arxiv(ps, log)
            self.assertEqual((a["new"], a["flagged_to_read"], b["new"]), (2, 1, 0))

    def test_the_watcher_needs_a_grant(self):
        from unittest import mock
        with mock.patch("bot.reality.approvals.valid_grant", return_value=None):
            with self.assertRaises(PermissionError):
                H.fetch_arxiv()

    def test_sources_log_is_a_chain(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "src.jsonl"
            H.log_source("x", "academic", "doi:1", "nothing", 2, p)
            H.log_source("y", "forum", "reddit", "ideas", 1, p)
            self.assertEqual(sum(s["ideas"] for s in H.sources(p)), 3)
            lines = p.read_text().splitlines()
            rec = json.loads(lines[0])
            rec["body"]["ideas"] = 9
            p.write_text(json.dumps(rec) + "\n" + lines[1] + "\n")
            from tools.fb46 import common
            self.assertFalse(common.chain_verify(p)[0])


if __name__ == "__main__":
    unittest.main()
