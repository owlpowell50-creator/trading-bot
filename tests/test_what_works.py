"""tools/what_works.py: the vault page 'What works / what we have disproven', written from the research index only."""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from tests.test_research_index import Repo, tamper
from tools import research_index as RI
from tools import what_works as WW


class Page(Repo):
    ELIGIBLE: list = []                          # as in the real registries: no competition lists an eligible track

    def setUp(self):
        super().setUp()
        (self.root / "Hypotheses").mkdir()
        for hid in ("H-901", "H-902", "H-903"):
            (self.root / "Hypotheses" / f"{hid}.md").write_text("x")
        (self.root / "19 - Scoreboard.md").write_text("x")

    def page(self):
        return WW.render(RI.build(self.root), self.root)

    def section(self, title):
        m = re.search(r"^## %s.*?(?=^## |\Z)" % re.escape(title), self.page(), re.S | re.M)
        self.assertIsNotNone(m, f"no section '{title}'")
        return m.group(0)


class NothingPassed(Page):
    def test_it_says_plainly_that_nothing_has_passed(self):
        p = self.page()
        self.assertIn("> [!failure] Nothing has passed the evidence bar", p)
        self.assertIn("Nothing.", self.section("What has passed the evidence bar"))

    def test_it_says_both_bots_are_in_cash_because_no_candidate_met_the_bar(self):
        p = self.page()
        self.assertIn("Both bots are in cash because no candidate met the bar", p)
        self.assertIn("day-trader `no-trade`", p)
        self.assertIn("long-term `cash`", p)
        self.assertIn("since 4 Dec 2026", p)
        self.assertIn("no long-term candidate met the standard", p)          # the policy record's own reason

    def test_the_bar_is_quoted_from_the_protocol_record(self):
        self.assertIn(">= 0.95 against cash", self.page())
        self.assertIn("FB40-PROTOCOL", self.page())

    def test_alive_is_shown_as_the_owners_mark_not_as_a_pass(self):
        s = self.section("What has passed the evidence bar")
        self.assertIn("[[H-903]]", s)
        self.assertIn("the owner's mark", s)
        self.assertNotIn("H-903 passed", s)

    def test_no_cash_sentence_when_a_bot_is_not_in_cash(self):
        p = self.root / "state/strategy_config.json"
        d = json.loads(p.read_text()); d["bots"]["long-term"]["mode"] = "paper"; p.write_text(json.dumps(d))
        page = self.page()
        self.assertNotIn("Both bots are in cash", page)
        self.assertIn("long-term `paper`", page)


class SomethingPassed(Page):
    ELIGIBLE = ["F9 quality + value"]

    def test_passed_mirrors_the_registry_and_the_cash_sentence_is_gone(self):
        p = self.page()
        self.assertNotIn("Nothing has passed", p)
        self.assertNotIn("because no candidate met the bar", p)
        s = self.section("What has passed the evidence bar")
        self.assertIn("FB40-FACTORS@2026-11", s)
        self.assertIn("F9 quality + value", s)
        self.assertIn("recorded by the registry", s)


class Sections(Page):
    def test_closest_candidates_carry_their_own_numbers_and_the_bar_they_missed(self):
        s = self.section("Closest candidates")
        row = next(l for l in s.splitlines() if "tech (family walk-forward)" in l)
        self.assertIn("0.87", row); self.assertIn("0.95", row); self.assertIn("0.08", row); self.assertIn("FB40-LT@2026-12-01", row)
        self.assertLess(s.index("tech (family walk-forward)"), s.index("RSI (walk-forward)"))      # nearest first
        self.assertIn("in-sample", next(l for l in s.splitlines() if "B2 live ORB pair rule" in l))  # a replay of the live rule is labelled

    def test_a_track_over_this_one_test_but_not_eligible_is_not_shown_as_a_negative_gap(self):
        row = next(l for l in self.section("Closest candidates").splitlines() if "F9 quality + value" in l and "FB40-FACTORS@2026-11" in l)
        self.assertNotIn("-0.02", row)
        self.assertIn("met this test, not eligible", row)

    def test_the_rest_of_the_standard_is_the_protocol_s_own_words(self):
        s = self.section("Closest candidates")
        self.assertIn("E4 risk limits: worst out-of-sample fall inside the bot's existing limit", s)
        self.assertIn("E2 luck adjusted: deflated Sharpe ratio (probability the true Sharpe beats the best of N pure-luck tracks)", s)

    def test_a_clipped_or_finished_sentence_gets_no_second_full_stop(self):
        e = dict(RI.build(self.root)["entries"][0], title="A title", reason="x" * 900, evidence="It ended here.", evidence_at="")
        line = WW._line(e, set())
        self.assertNotIn("….", line)
        self.assertNotIn("here..", line)
        self.assertTrue(line.endswith("It ended here."), line[-40:])

    def test_a_data_record_as_evidence_is_shown_as_code_not_as_prose(self):
        e = dict(RI.build(self.root)["entries"][0], title="An audit", reason="DOES NOT HOLD", source_status="DOES NOT HOLD",
                 evidence='{"agents": {"A": {"same": false}}, "mismatches": ["A"]}', evidence_at="")
        line = WW._line(e, set())
        self.assertIn('**Recorded data:** `{"agents": {"A": {"same": false}}, "mismatches": ["A"]}`', line)
        self.assertNotIn("**Why:** DOES NOT HOLD", line)          # the verdict is not a reason
        self.assertIn("**Verdict:** DOES NOT HOLD", line)

    def test_disproven_says_what_a_rejection_does_and_does_not_show(self):
        s = self.section("What is disproven")
        self.assertIn("failed the test its registry set", s)
        self.assertIn("did not clear a bar", s)                      # failing a bar is weaker than being shown false
        self.assertIn("Neither is traded", s)

    def test_disproven_is_grouped_by_family_with_the_sources_reasons(self):
        s = self.section("What is disproven")
        self.assertIn("Long-term", s); self.assertIn("Day-trading", s); self.assertIn("Company research", s); self.assertIn("Mechanism", s)
        self.assertIn("[[H-901]]", s)
        self.assertIn("no edge after costs", s)
        self.assertIn("412 windows: +0.1 bp a day", s)
        self.assertIn("data artifact: AEP capex read from the fallback concept", s)
        self.assertIn("state/fb70/registry.jsonl record 7", s)
        self.assertLess(s.index("Long-term"), s.index("[[H-901]]"))
        self.assertLess(s.index("[[H-901]]"), s.index("Day-trading"))

    def test_a_hypothesis_without_a_note_is_not_linked(self):
        p = self.page()
        self.assertIn("H-904", p)
        self.assertNotIn("[[H-904]]", p)

    def test_ideas_never_tested_are_listed(self):
        s = self.section("Ideas never tested")
        for x in ("D70-0001", "F70-0001", "LAB-46-002", "TX-002", "T2", "PC-orb@v1"):
            self.assertIn(x, s)
        self.assertNotIn("D70-0002", s)                                       # rejected, so not here

    def test_contradictions_are_listed_with_both_sides_and_left_open(self):
        s = self.section("Contradictions to resolve")
        self.assertIn("not resolved here", s)
        self.assertIn("status against its own text", s)
        self.assertIn("[[H-902]]", s)
        self.assertIn("adopted, but a later competition found nothing eligible", s)
        self.assertIn("FB40-LT@2026-12-01", s)
        self.assertIn("the same count stated differently", s)

    def test_the_trial_count_is_the_index_s_with_family_and_source(self):
        ix = RI.build(self.root)
        s = self.section("How much has been tried")
        self.assertIn(f"{ix['trials']['total']:,}", s)
        for fam, n in ix["trials"]["by_family"].items():
            self.assertIn(f"{n:,}", s)
        self.assertIn(f"{ix['trials']['by_unit']['bot']:,} simulated bots", s)
        self.assertIn("at least", s)                                          # a registry named in the records is not in the checkout
        self.assertIn("FB72", s)
        for name in ix["sources"]:
            self.assertIn(f"`{ix['sources'][name]}`", s)

    def test_integrity_status_is_shown_per_source(self):
        s = self.section("Integrity")
        self.assertIn("| `state/fb70/registry.jsonl` | ok |", s)
        self.assertIn("| `state/hypotheses.json` | not chained |", s)
        self.assertNotIn("[!danger]", self.page())

    def test_a_broken_chain_is_announced_at_the_top_and_in_the_table(self):
        tamper(self.root / "state/fb70/registry.jsonl", 7, "data artifact", "real effect")
        p = self.page()
        self.assertIn("> [!danger] A registry does not match its hash chain", p)
        self.assertLess(p.index("[!danger]"), p.index("## What has passed"))
        self.assertIn("broken at record 7", self.section("Integrity"))
        self.assertIn("INCOMPLETE", self.section("How much has been tried"))

    def test_how_to_check_a_new_idea_gives_the_command_and_what_it_was_measured_to_catch(self):
        s = self.section("Before testing a new idea")
        self.assertIn('python -m tools.research_index check "', s)
        self.assertIn("exits 1", s)
        self.assertIn("ledger.check", s)
        self.assertRegex(s, r"caught \d+ of \d+")


class Conventions(Page):
    def test_frontmatter_follows_the_repo_s_generated_notes(self):
        p = self.page()
        self.assertTrue(p.startswith('---\ntype: research\ncategories:\n  - "[[Research]]"\n  - "[[Decisions]]"\nupdated: 2026-12-08\n'), p[:200])
        head = p.split("---")[1]
        self.assertIn("generated: tools/what_works.py", head)
        self.assertIn("tags:\n  - trading-bot\n  - research", head)
        self.assertIn("# 24 - What Works and What We Have Disproven", p)

    def test_every_wikilink_points_at_a_file_that_exists(self):
        names = {f.stem for f in self.root.rglob("*.md")}
        links = set(re.findall(r"\[\[([^\]|#]+)", self.page().split("---", 2)[2]))
        self.assertTrue(links)
        self.assertEqual(sorted(l for l in links if l not in names), [])

    def test_every_row_of_a_table_has_its_header_s_columns(self):
        width = None
        for line in self.page().splitlines():
            if not line.startswith("|"):
                width = None
                continue
            n = line.replace("\\|", "").count("|")
            width = width or n
            self.assertEqual(n, width, line)

    def test_it_is_written_from_the_index_and_the_same_every_time(self):
        path = WW.write(self.root)
        self.assertEqual(path, self.root / "24 - What Works and What We Have Disproven.md")
        first = path.read_text()
        WW.write(self.root)
        self.assertEqual(first, path.read_text())
        self.assertEqual(first, WW.render(RI.build(self.root), self.root))
        self.assertFalse((self.root / "state" / "research_index.json").exists())   # the page does not leave an index file behind


class TheRealPage(unittest.TestCase):
    """The committed note is regenerated by hand (python -m tools.what_works), so it may trail the registries: only its form is checked."""

    def test_the_committed_note_is_generated_and_every_wikilink_resolves(self):
        note = RI.ROOT / WW.NOTE
        self.assertTrue(note.exists(), "run: python -m tools.what_works")
        text = note.read_text()
        self.assertIn("generated: tools/what_works.py", text.split("---")[1])
        names = {f.stem for f in RI.ROOT.rglob("*.md") if ".git" not in f.parts}
        self.assertEqual(sorted({l for l in re.findall(r"\[\[([^\]|#]+)", text.split("---", 2)[2]) if l not in names}), [])

    def test_today_s_page_renders_from_this_repository(self):
        page = WW.render(RI.build(RI.ROOT), RI.ROOT)
        self.assertIn("## What is disproven", page)
        self.assertNotIn("[!danger]", page)                                   # every chain here is intact
        self.assertNotIn("….", page)


if __name__ == "__main__":
    unittest.main()
