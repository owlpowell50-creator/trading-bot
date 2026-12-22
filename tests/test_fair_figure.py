"""The long-term bot's two pages show the figure with fund payouts counted first, the broker's own second (owner, 22 Dec 2026)."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from bot import live, vault
from bot import distributions as DIST

LED = {"entries": [{"symbol": "PDBC", "ex_date": "2026-12-03", "amount": 5000.0}]}
RUN = {"date": "2026-12-08", "time": "16:09", "status": "HOLD", "headline": "Nothing to do.", "mode": "alpaca-paper", "strategy": "CORE", "data_through": "2026-12-08",
       "equity": 92000.0, "start_capital": 100000.0, "peak": 100000.0, "drawdown": -0.08, "halt_at": 0.25, "weights_after": {"CASH": 1.0}}
SNAP = {"account": {"equity": "92000", "last_equity": "92000"}, "history": {"timestamp": [], "equity": []}, "positions": [], "orders": [],
        "environment": "ALPACA-PAPER", "taken_at": "2026-12-08T16:09:00"}


class FairFigureFirst(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        for m in (vault, live):
            p = mock.patch.object(m, "ROOT", self.root); p.start(); self.addCleanup(p.stop)

    def test_the_dashboard(self):
        for led, first in ((LED, "| **Worth now, fund payouts counted** | **97,000** |"), ({"entries": []}, "| Equity | 92,000 |")):
            with mock.patch.object(DIST, "load", lambda *a, **k: led):
                vault.write_dashboard(RUN, [("2026-12-07", 92100.0), ("2026-12-08", 92000.0)], [])
            t = (self.root / "00 - Bot Dashboard.md").read_text()
            self.assertIn("|---|---|\n" + first, t)
        self.assertNotIn("payouts", t)

    def test_the_account_page(self):
        live.write_live_account(SNAP, {}, 100000.0, [], "2026-12-08", 5000.0)
        t = (self.root / "10 - Live Paper Account.md").read_text()
        self.assertLess(t.index("**$97,000.00**"), t.index("$92,000.00"))
        self.assertIn("**-3,000.00 (-3.00%)**", t); self.assertIn("-8,000.00 (-8.00%)", t)
        live.write_live_account(SNAP, {}, 100000.0, [], "2026-12-08", 0.0)
        t = (self.root / "10 - Live Paper Account.md").read_text()
        self.assertIn("| **Equity now** | **$92,000.00** |", t); self.assertNotIn("payouts counted", t)


if __name__ == "__main__":
    unittest.main()
