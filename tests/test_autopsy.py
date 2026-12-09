"""Tests for tools/autopsy (trade autopsy and failure log). They never write inside the repository."""
import json
import tempfile
import unittest
from pathlib import Path

from tools.autopsy import core as A
from tools.autopsy import report as R


def _fixture(tmp: Path, n_days=120, bad_tag_late=False):
    """Synthetic SPY daily rows and ORB-style trades."""
    from datetime import date, timedelta
    import math
    rows, d, i = ["symbol,date,open,close,adjclose"], date(2025, 1, 2), 0
    days = []
    while len(days) < n_days + 60:
        if d.weekday() < 5:
            c = 100 * math.exp(0.001 * i + 0.03 * math.sin(i / 9))
            rows.append(f"SPY,{d.isoformat()},{c * 0.998:.4f},{c:.4f},{c:.4f}")
            days.append(d.isoformat()); i += 1
        d += timedelta(days=1)
    (tmp / "history.csv").write_text("\n".join(rows) + "\n")
    trades, k = [], 0
    for j, day in enumerate(days[60:]):
        for sym, et in (("SPY", "09:50"), ("QQQ", "10:45")):
            k += 1
            late = et >= "10:30"
            r = (-1.0 if (late and bad_tag_late) else (1.2 if (j + k) % 2 else -1.0))
            trades.append({"symbol": sym, "side": "LONG" if j % 3 else "SHORT", "entry_time": et, "exit_time": "11:30",
                           "range_high": 101.0 + (j % 5) * 0.1, "range_low": 100.0, "entry": 101.2, "stop": 100.0, "target": 103.0,
                           "exit": 100.0 if r < 0 else 103.0, "shares": 10, "risk": 12.0, "pnl": 12.0 * r, "r": r,
                           "reason": "Stop" if r < 0 else "Target", "date": day, "n": k})
    (tmp / "trades.json").write_text(json.dumps({"trades": trades}))
    return tmp / "trades.json", tmp / "history.csv"


class Autopsy(unittest.TestCase):
    def test_run_records_losers_and_chain(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            tr, hi = _fixture(t)
            doc = A.run(True, tr, hi, t / "f.jsonl", t / "r.json")
            self.assertEqual(doc["log"]["added"], doc["losers"])
            self.assertTrue(A.verify(t / "f.jsonl")[0])
            again = A.run(True, tr, hi, t / "f.jsonl", t / "r.json")
            self.assertEqual(again["log"]["added"], 0)           # same autopsy twice = no new records
            cols, rows = A.query(path=t / "f.jsonl")
            self.assertEqual(sum(r[1] for r in rows), doc["losers"])

    def test_query_is_read_only(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            tr, hi = _fixture(t)
            A.run(True, tr, hi, t / "f.jsonl", t / "r.json")
            with self.assertRaises(Exception):
                A.query("DELETE FROM failures", t / "f.jsonl")

    def test_real_pattern_becomes_a_proposal_never_adopted(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            tr, hi = _fixture(t, bad_tag_late=True)
            doc = A.run(True, tr, hi, t / "f.jsonl", t / "r.json")
            late = next(s for s in doc["tags"] if s["tag"] == "late_entry")
            self.assertTrue(late["candidate"])
            props = [r for r in A.failure_log(t / "f.jsonl").load() if r["kind"] == "patch_proposal"]
            self.assertTrue(props)
            for p in props:
                self.assertIn(p["data"]["status"], ("HYPOTHESIS PROPOSED", "BLOCKED BY LEDGER"))
                self.assertIn("forward shadow", p["data"]["acceptance"]["data"])

    def test_noise_tag_is_not_a_candidate(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            tr, hi = _fixture(t)
            doc = A.run(False, tr, hi, t / "f.jsonl", t / "r.json")
            self.assertFalse(any(s["candidate"] for s in doc["tags"]))

    def test_tags_use_only_earlier_information(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            tr, hi = _fixture(t)
            trades = A.load_trades(tr)
            ctx = A.market_context(A.load_daily("SPY", hi))
            full = A.tag_trades(trades, ctx)
            cut = A.tag_trades(trades[:150], ctx)      # later trades must not change earlier tags
            self.assertEqual([x["tags"] for x in full[:150]], [x["tags"] for x in cut])

    def test_holm(self):
        adj = A.holm({"a": 0.01, "b": 0.04, "c": 0.5})
        self.assertAlmostEqual(adj["a"], 0.03)
        self.assertAlmostEqual(adj["b"], 0.08)
        self.assertAlmostEqual(adj["c"], 0.5)

    def test_precheck_finds_rsi_in_ledger(self):
        r = A.precheck(R.VIDEO_IDEA)
        self.assertIn("H-029", [m["id"] for m in r["ledger"]])

    def test_no_order_code(self):
        code = "\n".join(p.read_text() for p in Path(A.__file__).parent.glob("*.py"))
        for w in ("submit_order", "place_order", "/v2/orders", "paper-api.alpaca", "strategy_config.set", "halt.json"):
            self.assertNotIn(w, code)


if __name__ == "__main__":
    unittest.main()
