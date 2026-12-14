"""bot.daytrade.fetch_bars: the request window it sends to Alpaca."""
from __future__ import annotations

import sys
import unittest
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bot import daytrade as DT  # noqa: E402


def _end(feed, day_to, now):
    seen = []

    def http(method, path):
        seen.append(dict(urllib.parse.parse_qsl(path.split("?", 1)[1])))
        return {"bars": {}}
    DT.fetch_bars(http, "2026-12-07", day_to, feed=feed, now=now)
    return seen[0]["end"]


class SipWindow(unittest.TestCase):
    def test_sip_end_after_midnight_is_capped_16_minutes_before_now(self):
        # The Sunday research job started at 00:09 UTC on 14 Dec 2026 and asked for bars up to 02:00 UTC: HTTP 403.
        now = datetime(2026, 12, 14, 0, 9, 48, tzinfo=timezone.utc)
        self.assertEqual(_end("sip", "2026-12-13", now), "2026-12-13T23:53:48Z")

    def test_sip_end_already_in_the_past_is_unchanged(self):
        now = datetime(2026, 12, 14, 23, 15, tzinfo=timezone.utc)
        self.assertEqual(_end("sip", "2026-12-13", now), "2026-12-14T02:00:00Z")

    def test_iex_end_is_never_capped(self):
        now = datetime(2026, 12, 14, 0, 9, 48, tzinfo=timezone.utc)
        self.assertEqual(_end("iex", "2026-12-13", now), "2026-12-14T02:00:00Z")


if __name__ == "__main__":
    unittest.main()
