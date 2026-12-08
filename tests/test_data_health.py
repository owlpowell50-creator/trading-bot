"""The data-health stop: the long-term bot must not trade on price data it cannot trust, and a bad download must not
destroy the history it already has.

Two rules are held here (bot/data.py):
  1. sanity_check looks at every series a live signal is built from. The list comes from SPLICE, so a new asset cannot
     be left out; before this the commodity series (DBC) was not checked at all.
  2. update_history refuses a download that would lose history (empty, or far fewer days than we have) and keeps what
     it had; before this an empty answer replaced the whole series.

No limit is changed: the age limit and the 25% one-day rule are the ones already in the code and in 02 - Risk Limits.

SYNTHETIC TEST DATA ONLY: invented price histories in temporary files; the download is a stand-in. Nothing here reads
or writes data/history.csv, and no request leaves the machine.
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

from bot import data  # noqa: E402

TODAY = date(2026, 12, 8)                                   # a Tuesday
LIVE = sorted({legs[-1][0] for legs in data.SPLICE.values()} | {data.CASH_SYMBOL})       # the series live signals use


def days(n, end=TODAY):
    """The last n weekdays up to and including `end`, oldest first, as ISO dates."""
    out, d = [], end
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d -= timedelta(days=1)
    return out[::-1]


def series(n=300, end=TODAY, px=100.0):
    return {d: (px, px, px) for d in days(n, end)}


def healthy():
    return {s: series() for s in data.DOWNLOAD_SYMBOLS}


class EveryLiveSeriesIsChecked(unittest.TestCase):
    def test_a_healthy_history_has_no_problems(self):
        self.assertEqual(data.sanity_check(healthy(), 4, TODAY), [])

    def test_the_list_covers_all_eight_assets(self):
        self.assertEqual(LIVE, ["DBC", "EFA", "GLD", "IEF", "SPY", "TLT", "VNQ", "^IRX"])

    def test_a_missing_series_is_a_problem_for_every_live_series(self):
        for sym in LIVE:
            with self.subTest(symbol=sym):
                hist = healthy()
                del hist[sym]
                self.assertIn(f"{sym}: no data", data.sanity_check(hist, 4, TODAY))

    def test_an_empty_series_is_a_problem_for_every_live_series(self):
        for sym in LIVE:
            with self.subTest(symbol=sym):
                hist = healthy()
                hist[sym] = {}
                self.assertIn(f"{sym}: no data", data.sanity_check(hist, 4, TODAY))

    def test_a_stale_series_is_a_problem_for_every_live_series(self):
        for sym in LIVE:
            with self.subTest(symbol=sym):
                hist = healthy()
                hist[sym] = series(end=TODAY - timedelta(days=7))
                self.assertTrue(any(p.startswith(f"{sym}: last bar") and "stale" in p for p in data.sanity_check(hist, 4, TODAY)))

    def test_the_age_limit_itself_is_unchanged(self):
        hist = healthy()
        hist["DBC"] = series(end=TODAY - timedelta(days=4))       # 4 calendar days old: inside the limit, as for SPY
        self.assertEqual(data.sanity_check(hist, 4, TODAY), [])

    def test_a_one_day_move_over_a_quarter_is_a_problem_for_every_priced_series(self):
        for sym in LIVE:
            if sym == data.CASH_SYMBOL:
                continue                                           # an interest rate, not a price
            with self.subTest(symbol=sym):
                hist = healthy()
                last = max(hist[sym])
                hist[sym][last] = (70.0, 70.0, 70.0)               # -30% in one day
                self.assertTrue(any(p.startswith(f"{sym}: {last} moved") for p in data.sanity_check(hist, 4, TODAY)))

    def test_the_old_fund_series_used_only_for_early_history_are_not_required_to_be_fresh(self):
        hist = healthy()
        for sym in ("VFINX", "VGTSX", "VFITX", "VUSTX", "VGSIX"):
            hist[sym] = series(end=TODAY - timedelta(days=30))
        self.assertEqual(data.sanity_check(hist, 4, TODAY), [])


class ADownloadCannotDestroyHistory(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.addCleanup(self._d.cleanup)
        self.path = Path(self._d.name) / "history.csv"
        data.save_history(healthy(), self.path)
        self._fetch = data._fetch_yahoo
        self.addCleanup(lambda: setattr(data, "_fetch_yahoo", self._fetch))
        self.answers = {}                                          # symbol -> rows, or an exception to raise

    def update(self):
        def fetch(symbol, period1, retries=3):
            a = self.answers.get(symbol, series(301, TODAY + timedelta(days=1)))     # by default: one more day than we have
            if isinstance(a, Exception):
                raise a
            return dict(a)
        data._fetch_yahoo = fetch
        log = []
        report = data.update_history(self.path, log=log.append)
        return report, data.load_history(self.path), log

    def test_a_normal_download_replaces_the_series(self):
        report, hist, _ = self.update()
        self.assertEqual(len(hist["SPY"]), 301)
        self.assertEqual(report["SPY"], max(hist["SPY"]))

    def test_an_empty_download_keeps_the_history_and_says_so(self):
        self.answers["DBC"] = {}
        report, hist, log = self.update()
        self.assertEqual(len(hist["DBC"]), 300)                    # still there
        self.assertTrue(report["DBC"].startswith("REJECTED"), report["DBC"])
        self.assertTrue(any("DBC" in line and "REJECTED" in line for line in log))
        self.assertEqual(len(hist["SPY"]), 301)                    # the other symbols are still updated

    def test_a_download_with_far_fewer_days_keeps_the_history(self):
        self.answers["SPY"] = series(60, TODAY + timedelta(days=1))                  # the last 60 days only
        report, hist, _ = self.update()
        self.assertEqual(len(hist["SPY"]), 300)
        self.assertIn("REJECTED", report["SPY"])
        self.assertIn("60", report["SPY"])                         # how many days came back
        self.assertIn("300", report["SPY"])                        # how many we have

    def test_a_download_a_few_days_shorter_is_accepted(self):
        self.answers["SPY"] = series(298, TODAY)                   # the provider dropped two days: not a loss of history
        report, hist, _ = self.update()
        self.assertEqual(len(hist["SPY"]), 298)
        self.assertNotIn("REJECTED", report["SPY"])

    def test_a_first_download_is_accepted_and_an_empty_first_download_stores_nothing(self):
        hist = healthy()
        del hist["GLD"], hist["DBC"]
        data.save_history(hist, self.path)
        self.answers["DBC"] = {}
        report, hist, _ = self.update()
        self.assertEqual(len(hist["GLD"]), 301)
        self.assertNotIn("DBC", hist)
        self.assertIn("REJECTED", report["DBC"])

    def test_a_failed_download_still_keeps_the_history(self):
        self.answers["TLT"] = RuntimeError("download failed for TLT: SYNTHETIC")
        report, hist, _ = self.update()
        self.assertEqual(len(hist["TLT"]), 300)
        self.assertTrue(report["TLT"].startswith("FAILED"))

    def test_a_refused_download_then_shows_up_as_stale_once_the_limit_passes(self):
        self.answers["DBC"] = {}
        _, hist, _ = self.update()
        later = TODAY + timedelta(days=6)
        self.assertTrue(any(p.startswith("DBC: last bar") for p in data.sanity_check(hist, 4, later)))


if __name__ == "__main__":
    unittest.main()
