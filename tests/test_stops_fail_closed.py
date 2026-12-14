"""A stop file that exists but cannot be read counts as a stop (owner's decision, 8 Dec 2026).

Before this, a damaged state/halt.json or state/fb46/kill.json read as "not stopped": the one failure that could
lift a halt without anyone deciding to. No file at all still means "not stopped", and no limit is changed here.

Two places are covered: the day trader's own kill switch (bot/killswitch.py) and the gate both bots call before every
paper order (bot/cro_gate.py). The risk officer's own file, tools/fb46/cro.py, is frozen decision code under
FB64-PROTOCOL-1 and is not changed; what that leaves open is written down as expected failures at the end.

SYNTHETIC TEST DATA ONLY: invented files in temporary folders. Nothing here reads or writes the real halt file, the
real risk-officer stop or the owner's off switch, and no request leaves the machine.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "tests"))

from bot import cro_gate as G  # noqa: E402
from bot import killswitch as KS  # noqa: E402
from tools.fb46 import common as K, cro  # noqa: E402

DAMAGED = ['{"halted": tr', "", "   ", "[]", "null", '"halted"', "0"]      # cut-off write, empty, and JSON that is not a record
PAPER = {"paper_only": True, "bots": {"day-trader": {"mode": "paper", "active": ["orb-pair@v1", "skill-pack@v1"], "shadow": []},
                                      "long-term": {"mode": "paper", "active": ["core@v1"], "shadow": []}}}
# SYNTHETIC orders that pass every other check, so a refusal below can only come from a stop.
DAY = {"bot": "day-trader", "mode": "paper", "strategy": "orb-pair@v1", "symbol": "SPY", "side": "buy", "qty": 1,
       "price": 100.0, "stop": 99.0, "equity": 100000.0, "held_qty": 0, "time": "2026-12-08T15:00:00Z",
       "data_as_of": "2026-12-08T14:55:00Z"}
LONG = {"bot": "long-term", "mode": "paper", "strategy": "core@v1", "symbol": "SPY", "side": "buy", "notional": 1000.0,
        "held_qty": 0, "cash_equivalent": False, "equity": 100000.0, "weight_after": 0.30, "gross_after": 0.90,
        "time": "2026-12-08T15:00:00Z", "data_as_of": "2026-12-07"}
CLOSING = {"side": "sell", "qty": 1, "held_qty": 5}                         # sells part of a position the bot holds



_GUARD = None


def setUpModule():
    """The locked risk layer (bot/risk_guard.pre_order, owner request 14 Dec 2026) runs before the risk officer and needs
    its own sealed records and approvals; it is tested in tests/test_risk_guard.py. It is set aside here, as in
    tests/test_cro_gate.py, so what is tested is how the gate reads a damaged stop file."""
    global _GUARD
    from bot import risk_guard
    _GUARD = unittest.mock.patch.object(risk_guard, "pre_order", return_value=(True, ""))
    _GUARD.start()


def tearDownModule():
    _GUARD.stop()


class Tmp(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.addCleanup(self._d.cleanup)
        self.d = Path(self._d.name)
        (self.d / "fb46").mkdir()
        self.halt = self.d / "halt.json"
        self.kill = self.d / "fb46" / "kill.json"


class KillSwitchHaltFile(Tmp):
    def test_no_file_means_not_halted(self):
        self.assertIsNone(KS.halted(self.halt))

    def test_a_halt_record_is_returned(self):
        self.halt.write_text(json.dumps({"halted": True, "reason": "daily loss limit hit", "at": "2026-12-03T15:40:00+00:00"}))
        self.assertEqual(KS.halted(self.halt)["reason"], "daily loss limit hit")

    def test_a_cleared_record_means_not_halted(self):
        self.halt.write_text(json.dumps({"halted": False}))
        self.assertIsNone(KS.halted(self.halt))

    def test_a_file_that_cannot_be_read_counts_as_halted(self):
        for text in DAMAGED:
            with self.subTest(text=text):
                self.halt.write_text(text)
                h = KS.halted(self.halt)
                self.assertTrue(h and h.get("halted"), f"{text!r} read as not halted")
                self.assertIn("cannot be read", h["reason"])
                self.assertIn("at", h)                           # callers print h['at'] and h['reason']

    def test_guard_allows_an_order_when_there_is_no_file(self):
        self.assertEqual(KS.guard(100.0, 100000.0, 100000.0, 100000.0, self.halt), (True, ""))

    def test_guard_refuses_an_order_when_the_file_cannot_be_read(self):
        self.halt.write_text('{"halted": tr')
        ok, why = KS.guard(100.0, 100000.0, 100000.0, 100000.0, self.halt)
        self.assertFalse(ok)
        self.assertIn("cannot be read", why)

    def test_guard_leaves_a_damaged_file_as_it_is(self):
        self.halt.write_text('{"halted": tr')
        KS.guard(100.0, 100000.0, 100000.0, 100000.0, self.halt)         # healthy account: no limit is hit
        KS.guard(100.0, 80000.0, 100000.0, 100000.0, self.halt)          # an account past both limits
        self.assertEqual(self.halt.read_text(), '{"halted": tr')         # the evidence is for the person who reviews it


class TheGateBeforeEveryOrder(Tmp):
    """The path both bots take: bot/cro_gate.check immediately before every paper order."""

    def setUp(self):
        super().setUp()
        (self.d / "strategy_config.json").write_text(json.dumps(PAPER))
        self.paths = {"config": self.d / "strategy_config.json", "halt": self.halt, "kill": self.kill, "off": self.d / "off_switch.json"}

    def gate(self, order, log=False, paths=None):
        return G.check(order, self.d, self.paths if paths is None else paths, True, log=log)

    # ---- what was already true, and must stay true
    def test_a_new_order_passes_when_no_stop_file_exists(self):
        for order in (DAY, LONG):
            with self.subTest(bot=order["bot"]):
                ok, why, _ = self.gate(order)
                self.assertTrue(ok, why)

    def test_a_new_order_passes_when_the_stop_files_are_readable_and_clear(self):
        self.kill.write_text(json.dumps({"tripped": False}))
        self.halt.write_text(json.dumps({"halted": False}))
        for order in (DAY, LONG):
            with self.subTest(bot=order["bot"]):
                ok, why, _ = self.gate(order)
                self.assertTrue(ok, why)

    def test_a_tripped_stop_refuses_a_new_order(self):
        self.kill.write_text(json.dumps({"tripped": True, "reason": "SYNTHETIC", "at": "2026-12-03T22:13:00Z"}))
        for order in (DAY, LONG):
            with self.subTest(bot=order["bot"]):
                self.assertFalse(self.gate(order)[0])

    # ---- the change
    def test_a_new_order_is_refused_when_the_kill_file_cannot_be_read(self):
        for text in DAMAGED:
            for order in (DAY, LONG):
                with self.subTest(text=text, bot=order["bot"]):
                    self.kill.write_text(text)
                    ok, why, _ = self.gate(order)
                    self.assertFalse(ok, f"{text!r} read as not tripped")
                    self.assertIn("state/fb46/kill.json exists but cannot be read", why)

    def test_a_new_day_trade_is_refused_when_the_halt_file_cannot_be_read(self):
        for text in DAMAGED:
            with self.subTest(text=text):
                self.halt.write_text(text)
                ok, why, _ = self.gate(DAY)
                self.assertFalse(ok, f"{text!r} read as not halted")
                self.assertIn("state/halt.json exists but cannot be read", why)

    def test_a_stop_file_that_is_a_folder_cannot_be_read_either(self):
        self.kill.mkdir()
        ok, why, _ = self.gate(DAY)
        self.assertFalse(ok)
        self.assertIn("cannot be read", why)

    def test_the_day_traders_halt_file_never_stopped_the_long_term_bot_and_still_does_not(self):
        self.halt.write_text("{")
        ok, why, _ = self.gate(LONG)
        self.assertTrue(ok, why)

    def test_an_order_that_only_reduces_risk_still_goes(self):
        self.kill.write_text("{")                                 # never trap the account in a position
        self.halt.write_text("")
        for order in (DAY, LONG):
            with self.subTest(bot=order["bot"]):
                ok, why, _ = self.gate({**order, **CLOSING})
                self.assertTrue(ok, why)

    def test_the_usual_file_locations_are_checked_when_the_caller_names_none(self):
        only_config = {"config": self.paths["config"]}
        self.kill.write_text("{")                                 # <state>/fb46/kill.json, the risk officer's own default
        ok, why, _ = self.gate(LONG, paths=only_config)
        self.assertFalse(ok)
        self.assertIn("cannot be read", why)
        self.kill.unlink()
        self.halt.write_text("{")                                 # <state>/halt.json
        ok, why, _ = self.gate(DAY, paths=only_config)
        self.assertFalse(ok)
        self.assertIn("cannot be read", why)

    def test_the_refusal_and_its_reason_are_in_the_gate_log(self):
        self.kill.write_text("{")
        self.gate(DAY, log=True)
        log = self.d / "fb46" / "gate_day-trader.jsonl"
        last = K.chain_read(log)[-1]["body"]
        self.assertEqual(last["decision"], "REJECT")
        self.assertTrue(any("cannot be read" in c["detail"] for c in last["checks"] if c["result"] == "FAIL"), last["checks"])
        self.assertTrue(K.chain_verify(log)[0])

    def test_the_gate_leaves_damaged_files_as_they_are(self):
        self.kill.write_text('{"tripped": tr')
        self.halt.write_text('{"halted": tr')
        self.gate(DAY)
        self.gate({**DAY, **CLOSING})
        self.assertEqual(self.kill.read_text(), '{"tripped": tr')     # the evidence is for the person who reviews it
        self.assertEqual(self.halt.read_text(), '{"halted": tr')


class KnownGapTheRiskOfficersOwnReports(Tmp):
    """NOT FIXED HERE. tools/fb46/cro.py is frozen decision code under FB64-PROTOCOL-1: tools/fb64/protocol.py fails its
    check on any change to that file and refuses an amendment for it. So kill_status() and recover(), which the daily
    check, the health monitor and the recovery command call directly, still read a damaged kill file as "not tripped".
    No order depends on them: the bots go through bot/cro_gate.py, covered above.

    Each test states what we want and is marked as an expected failure. When the protocol is re-versioned and the fix
    is applied, these report "unexpected success" and the marks come off."""

    @unittest.expectedFailure
    def test_the_status_report_shows_a_kill_file_that_cannot_be_read_as_a_stop(self):
        self.kill.write_text("{")
        self.assertTrue(cro.kill_status(state=self.d, root=self.d)["stopped"])

    @unittest.expectedFailure
    def test_the_recovery_command_can_clear_a_kill_file_that_cannot_be_read(self):
        self.kill.write_text("{")
        r = cro.recover("SYNTHETIC: file was cut off by a failed save; account reviewed", "test", confirm=True,
                        state=self.d, root=self.d, triggers=[])
        self.assertTrue(r["ok"], r)


if __name__ == "__main__":
    unittest.main()
