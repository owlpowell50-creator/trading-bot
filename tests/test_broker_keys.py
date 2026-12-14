"""The long-term bot fails clearly when Alpaca refuses or never gets the paper keys (14 Dec 2026)."""
import io
import os
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bot import broker  # noqa: E402

CFG = {"mode": "alpaca-paper"}
INSTR = {"US": {"symbol": "VOO"}}


def _refused(code):
    def urlopen(req, timeout=30):
        raise urllib.error.HTTPError(req.full_url, code, "Unauthorized", {}, io.BytesIO(b'{"message": "unauthorized."}'))
    return urlopen


class KeysRefused(unittest.TestCase):
    def _broker(self):
        with mock.patch.dict(os.environ, {"APCA_API_KEY_ID": "PKTEST", "APCA_API_SECRET_KEY": "s"}):
            return broker.AlpacaBroker(CFG, INSTR)

    def test_401_and_403_raise_keys_refused_without_echoing_the_key(self):
        b = self._broker()
        self.assertIn("paper-api", b.base)
        for code in (401, 403):
            with mock.patch("urllib.request.urlopen", _refused(code)):
                with self.assertRaises(broker.BrokerKeysRefused) as cm:
                    b.positions()
            self.assertIn(f"HTTP {code}", str(cm.exception))
            self.assertIn("paper host refused", str(cm.exception))
            self.assertNotIn("PKTEST", str(cm.exception))

    def test_other_http_errors_stay_plain_runtime_errors(self):
        b = self._broker()
        with mock.patch("urllib.request.urlopen", _refused(500)):
            with self.assertRaises(RuntimeError) as cm:
                b.positions()
        self.assertNotIsInstance(cm.exception, broker.BrokerKeysRefused)

    def test_missing_keys_raise_keys_refused(self):
        with mock.patch.dict(os.environ, {"APCA_API_KEY_ID": "", "APCA_API_SECRET_KEY": ""}), \
                mock.patch.object(broker.AlpacaBroker, "KEYFILE", Path("/nonexistent/alpaca.json")):
            with self.assertRaises(broker.BrokerKeysRefused):
                broker.AlpacaBroker(CFG, INSTR)

    def test_run_py_exits_3_on_refused_keys_and_2_on_other_crashes(self):
        import run
        for exc, want in ((broker.BrokerKeysRefused("Alpaca GET /v2/account: HTTP 401"), 3), (ValueError("x"), 2)):
            def boom(args, exc=exc):
                raise exc
            with mock.patch.object(run, "cmd_status", boom), mock.patch.object(sys, "argv", ["run.py", "status"]), \
                    mock.patch("sys.stderr", io.StringIO()):
                self.assertEqual(run.main(), want)

    def test_daily_workflow_turns_code_3_into_a_plain_alert(self):
        wf = (ROOT / ".github/workflows/daily.yml").read_text()
        self.assertIn("if [ $code -eq 3 ]", wf)
        self.assertIn("Alpaca paper keys refused", wf)


if __name__ == "__main__":
    unittest.main()
