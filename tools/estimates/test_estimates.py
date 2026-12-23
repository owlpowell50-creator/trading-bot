"""Estimated days stay apart from the record and are drawn as estimates. No network, no live state.
Run by the Estimated days workflow, not by the bots' own self-tests, so a fault here can never stop a trading run:
python -m unittest tools.estimates.test_estimates"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.estimates import chart  # noqa: E402


def raw():
    ses = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10"]
    pre = ["2026-11-16", "2026-11-30"]
    flat = [[d, 100.0] for d in pre + ses]
    return {"sessions": pre + ses, "half_days": [], "real": {"long-term": flat, "day-trader": flat, "themes": flat[-2:]},
            "long_term": {"points": [["2026-12-09", 101.0], ["2026-12-10", 99.0]]}, "orders_off": ["2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10"],
            "day_trader": {"2026-12-01": {"pnl": -10.0}, "2026-12-02": {"pnl": 4.0}, "2026-12-07": {"pnl": 7.0}, "2026-12-08": {"pnl": None}}}


RAN = {"long-term": {"2026-11-16", "2026-11-30", "2026-12-01", "2026-12-03", "2026-12-04", "2026-12-07", "2026-12-08"},
       "day-trader": {"2026-11-16", "2026-11-30", "2026-12-03", "2026-12-04", "2026-12-07", "2026-12-09", "2026-12-10"},
       "themes": {"2026-12-09"}}


class Chart(unittest.TestCase):
    def test_real_values_are_never_changed(self):
        r = raw()
        c = chart.build(r, RAN)
        self.assertEqual([[d, v] for d, v, _ in c["day-trader"]["actual"]], r["real"]["day-trader"])
        self.assertEqual({d for d, _, ok in c["day-trader"]["actual"] if not ok}, {"2026-12-01", "2026-12-02", "2026-12-08"})

    def test_missed_and_orders_off_are_separate_lines_from_the_last_real_value(self):
        e = chart.build(raw(), RAN)["day-trader"]["estimates"]
        self.assertEqual([x["kind"] for x in e], ["missed", "orders-off"])
        self.assertEqual(e[0]["points"], [["2026-11-30", 100.0], ["2026-12-01", 90.0], ["2026-12-02", 94.0]])
        self.assertEqual(e[1]["points"], [["2026-12-04", 100.0], ["2026-12-07", 107.0], ["2026-12-08", 107.0],
                                          ["2026-12-09", 107.0], ["2026-12-10", 107.0]])

    def test_a_day_that_only_held_is_real_not_estimated(self):
        c = chart.build(raw(), RAN)
        self.assertEqual(c["long-term"]["held"], ["2026-12-02"])
        self.assertEqual((c["themes"]["held"], c["themes"]["estimates"]), (["2026-12-10"], []))

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_the_panel_draws_estimates_dashed_and_in_their_own_colour(self):
        js = "const E=require(process.argv[1]);process.stdout.write(E.svg(JSON.parse(process.argv[2])))"
        s = subprocess.run(["node", "-e", js, str(ROOT / "vault-kit" / "home" / "estimates-panel.js"),
                            json.dumps(chart.build(raw(), RAN)["day-trader"])], capture_output=True, text=True, timeout=30)
        self.assertEqual(s.returncode, 0, s.stderr)
        lines = re.findall(r"<polyline[^>]*>", s.stdout)
        self.assertEqual(len(lines), 2)
        self.assertTrue(all("#f59e0b" in x and "stroke-dasharray" in x for x in lines))


class Apart(unittest.TestCase):
    def test_nothing_that_trades_or_scores_reads_the_estimates(self):
        hits = [str(p.relative_to(ROOT)) for d in ("bot", "tools", "firm") for p in (ROOT / d).rglob("*.py")
                if "estimates" not in p.parts and "estimates.json" in p.read_text(encoding="utf-8", errors="ignore")]
        self.assertEqual(hits, ["tools/front_page.py"])        # the owner's front page: shows, never trades or scores

    def test_the_front_page_takes_only_the_real_values(self):
        from tools import front_page
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "state").mkdir()
            (Path(d) / "state" / "estimates.json").write_text(json.dumps(dict(raw(), chart=chart.build(raw(), RAN))))
            row = next(a for a in front_page.accounts(Path(d)) if a["key"] == "day-trader")
        self.assertEqual((row["as_of"], row["broker"]), ("2026-12-10", 100.0))        # the estimate for that day is 107


if __name__ == "__main__":
    unittest.main()
