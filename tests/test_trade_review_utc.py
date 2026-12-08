"""The trade review's timestamp parser must read the broker's timestamps on Python 3.9 as well as 3.11+.

Alpaca writes fractional seconds with a variable number of digits (e.g. '.98856'); Python 3.9's
datetime.fromisoformat accepts only 3 or 6 digits, Python 3.11+ accepts any. The parsed value must be
the same on both."""
from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

from tools.trade_review import core as C  # noqa: E402


class UtcParser(unittest.TestCase):
    def test_five_fraction_digits_as_written_by_the_broker(self):
        self.assertEqual(C._utc("2026-11-19T15:15:19.98856+00:00"),
                         datetime(2026, 11, 19, 15, 15, 19, 988560, tzinfo=timezone.utc))

    def test_one_fraction_digit_with_z_suffix(self):
        self.assertEqual(C._utc("2026-11-19T15:15:19.5Z"),
                         datetime(2026, 11, 19, 15, 15, 19, 500000, tzinfo=timezone.utc))

    def test_six_and_three_digits_and_none_unchanged(self):
        self.assertEqual(C._utc("2026-11-19T15:15:19.123456+00:00").microsecond, 123456)
        self.assertEqual(C._utc("2026-11-19T15:15:19.123Z").microsecond, 123000)
        self.assertEqual(C._utc("2026-11-19T15:15:19Z"),
                         datetime(2026, 11, 19, 15, 15, 19, tzinfo=timezone.utc))

    def test_offset_other_than_utc_is_kept(self):
        d = C._utc("2026-11-19T10:15:19.9-05:00")
        self.assertEqual(d.utcoffset().total_seconds(), -5 * 3600)
        self.assertEqual(d.microsecond, 900000)

    def test_naive_timestamp_without_offset(self):
        self.assertEqual(C._utc("2026-11-19T15:15:19.12"), datetime(2026, 11, 19, 15, 15, 19, 120000))

    def test_more_than_six_fraction_digits_are_cut_to_microseconds_as_python_3_11_does(self):
        self.assertEqual(C._utc("2026-11-19T15:15:19.123456789Z"),
                         datetime(2026, 11, 19, 15, 15, 19, 123456, tzinfo=timezone.utc))
        self.assertEqual(C._utc("2026-11-19T15:15:19.9999999+00:00").microsecond, 999999)   # cut, not rounded up

    def test_a_space_between_date_and_time(self):
        self.assertEqual(C._utc("2026-11-19 15:15:19.98856"), datetime(2026, 11, 19, 15, 15, 19, 988560))

    def test_digits_elsewhere_are_left_alone(self):
        self.assertEqual(C._utc("2026-11-19"), datetime(2026, 11, 19))
        self.assertEqual(C._utc("2026-11-19T15:15:19+05:30").utcoffset().total_seconds(), 5.5 * 3600)

    def test_garbage_still_raises(self):
        with self.assertRaises(ValueError):
            C._utc("yesterday")


if __name__ == "__main__":
    unittest.main()
