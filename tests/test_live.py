"""Tests for tools/live (the live data updater). No network: every source is faked. They never write in the repo."""
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from tools.live import market, notes, sources
from tools.live import updater as U


class Clock:
    def __init__(self, t=1_797_200_000.0):
        self.t = t

    def __call__(self):
        return self.t


class FakeAlpaca:
    calls = []

    def __init__(self, key, secret, fail=False, clock_open=True):
        self.fail, self.clock_open = fail, clock_open

    def clock(self):
        return {"is_open": self.clock_open, "next_close": "2026-12-14T16:00:00-05:00", "next_open": "2026-12-15T09:30:00-05:00"}

    def snapshot(self, start):
        if self.fail:
            raise sources.HttpError(503, "HTTP 503")
        return sources.shape(
            {"equity": "10100", "last_equity": "10000", "cash": "100", "status": "ACTIVE", "account_number": "PA1234567"},
            [{"symbol": "SPY", "qty": "10", "market_value": "6000", "unrealized_pl": "50", "unrealized_plpc": "0.01", "asset_id": "x"}],
            [{"id": "o1", "symbol": "SPY", "side": "buy", "qty": "1", "status": "new", "submitted_at": "2026-12-14T15:00:00Z"}],
            [{"id": "o1", "symbol": "SPY", "side": "buy", "qty": "1", "status": "new", "submitted_at": "2026-12-14T15:00:00Z"}])


def fake_repo(path: Path, commit="abc1234def", extra=()):
    path.mkdir(parents=True, exist_ok=True)
    (path / "02 - Risk Limits.md").write_text("---\nmode: alpaca-paper   # paper\nmax_single_asset: 0.80  # x\n"
                                               "live_trading_confirmed: false\nregion: us\n---\nbody\n")
    (path / "Research Loop").mkdir(exist_ok=True)
    (path / "Research Loop" / "00 - Research Loop.md").write_text("---\ntype: research-loop\n---\n# Loop\n")
    (path / "Research Loop" / "Research Loop Dashboard.html").write_text("<html>loop</html>")
    for rel in extra:
        (path / rel).parent.mkdir(parents=True, exist_ok=True)
        (path / rel).write_text("x")
    state = {"n": 0, "commit": commit}

    def sync(repo):
        state["n"] += 1
        return {"commit": state["commit"], "commit_time": "2026-12-14T00:00:00+00:00", "changed": state["n"] == 1}
    return sync, state


def gh_ok(url, headers):
    if headers.get("If-None-Match"):
        return 304, {"x-ratelimit-remaining": "50"}, ""
    return 200, {"etag": "e1", "x-ratelimit-remaining": "50", "x-ratelimit-reset": "0"}, json.dumps({"workflow_runs": []})


def gh_down(url, headers):
    raise sources.HttpError(0, "network: down")


class MarketTests(unittest.TestCase):
    def test_open_closed_holiday_early_close(self):
        ny = market.ET
        self.assertTrue(market.clock(datetime(2026, 12, 14, 10, 0, tzinfo=ny))["open"])          # Monday morning
        self.assertFalse(market.clock(datetime(2026, 12, 13, 12, 0, tzinfo=ny))["open"])         # Sunday
        self.assertFalse(market.clock(datetime(2026, 12, 25, 11, 0, tzinfo=ny))["open"])         # Christmas
        self.assertFalse(market.clock(datetime(2026, 12, 24, 13, 30, tzinfo=ny))["open"])        # 1 pm early close
        self.assertTrue(market.clock(datetime(2026, 12, 24, 12, 30, tzinfo=ny))["open"])
        c = market.clock(datetime(2026, 12, 13, 21, 0, tzinfo=timezone.utc))
        self.assertEqual(c["next_change"].isoformat(), "2026-12-14T09:30:00-05:00")


class SourceTests(unittest.TestCase):
    def test_read_only_allow_list(self):
        r = sources.PaperReader("k", "s", get=lambda url, h: (200, {}, "{}"))
        with self.assertRaises(sources.Refused):
            r.read("/v2/account/configurations")
        with self.assertRaises(sources.Refused):
            r.read("/v1/trading/accounts")
        seen = []
        sources.PaperReader("k", "s", get=lambda url, h: seen.append(url) or (200, {}, "[]")).read("/v2/orders", {"status": "open"})
        self.assertTrue(seen[0].startswith("https://paper-api.alpaca.markets/v2/orders"))

    def test_no_order_writing_code(self):
        src = "".join((Path(sources.__file__).parent / f).read_text() for f in ("sources.py", "updater.py", "notes.py"))
        for bad in ('method="POST"', "method='POST'", '"DELETE"', '"PATCH"', "api.alpaca.markets/", "/v2/orders/"):
            self.assertNotIn(bad, src.replace("paper-api.alpaca.markets/", ""))

    def test_shape_drops_ids_and_account_numbers(self):
        s = FakeAlpaca("k", "s").snapshot("x")
        blob = json.dumps(s)
        self.assertNotIn("PA1234567", blob)
        self.assertNotIn('"o1"', blob)
        self.assertNotIn("asset_id", blob)
        self.assertEqual(s["account"]["day_pl"], 100.0)
        self.assertEqual(len(s["orders"]), 1)  # open + recent de-duplicated

    def test_find_keys_never_returns_value_in_reason(self):
        with tempfile.TemporaryDirectory() as d:
            k, s, why = sources.find_keys("long-term", env={}, key_dir=Path(d))
            self.assertIsNone(k)
            self.assertIn("no paper key", why)
            (Path(d) / "alpaca.json").write_text(json.dumps({"key_id": "KEYVALUE", "secret": "SECRETVALUE"}))
            k, s, where = sources.find_keys("long-term", env={}, key_dir=Path(d))
            self.assertEqual((k, s), ("KEYVALUE", "SECRETVALUE"))
            self.assertNotIn("KEYVALUE", where)
            self.assertIsNone(sources.find_keys("day-trader", env={}, key_dir=Path(d))[0])  # a bare key is long-term's
            self.assertEqual(sources.find_keys("day-trader", env={"APCA_DT_KEY_ID": "a", "APCA_DT_SECRET_KEY": "b"}, key_dir=Path(d))[:2], ("a", "b"))

    def test_github_etag_and_failure_keeps_last_good(self):
        cache = {}
        r = sources.gh_refresh(cache, get=gh_ok)
        self.assertTrue(r["changed"])
        self.assertEqual(len(cache), 3)
        r = sources.gh_refresh(cache, get=gh_ok)              # 304s
        self.assertFalse(r["changed"])
        r = sources.gh_refresh(cache, get=gh_down)
        self.assertEqual(len(r["errors"]), 3)
        self.assertTrue(all(c["body"] for c in cache.values()))

    def test_read_limits(self):
        with tempfile.TemporaryDirectory() as d:
            fake_repo(Path(d))
            lim = sources.read_limits(Path(d))
            self.assertEqual(lim, {"mode": "alpaca-paper", "max_single_asset": 0.8, "live_trading_confirmed": False})


class UpdaterTests(unittest.TestCase):
    def make(self, d, alpaca=None, gh=gh_ok, keys=True, extra=()):
        repo_sync, st = fake_repo(Path(d) / "repo", extra=extra)
        env = {"APCA_API_KEY_ID": "k", "APCA_API_SECRET_KEY": "s"} if keys else {}
        clock = Clock()
        u = U.Updater(Path(d), clock=clock, gh_get=gh, alpaca_factory=alpaca or (lambda k, s: FakeAlpaca(k, s)),
                      repo_sync=repo_sync, env=env, key_dir=Path(d) / "nokeys")
        return u, clock, st

    def status(self, d):
        return json.loads((Path(d) / "data" / "status.json").read_text())

    def test_full_pass_writes_status_notes_and_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            u, clock, _ = self.make(d)
            u.step()
            s = self.status(d)
            self.assertEqual(s["state"], "running")
            self.assertTrue(s["market"]["open"])
            self.assertEqual(s["market"]["source"], "alpaca clock")
            self.assertTrue(all(s["sources"][k]["ok"] for k in ("alpaca", "github", "repo")))
            self.assertTrue(s["sources"]["alpaca"]["stale"])          # day trader has no key: said, not hidden
            out = Path(d) / "vault-out"
            acc = (out / "Live" / "Paper Accounts.md").read_text()
            self.assertIn("long_term_equity: 10100.0", acc)
            self.assertIn("day_trader_equity: null", acc)              # unread figure is empty, never 0
            self.assertTrue((out / "Live" / "Positions" / "Long-term bot - SPY.md").exists())
            self.assertIn("```fb-live", (out / "Bot" / "Research Loop" / "00 - Research Loop.md").read_text())
            man = json.loads((Path(d) / "data" / "vault.json").read_text())["files"]
            self.assertIn("Live/Paper Accounts.md", man)
            self.assertIn("Bot/Research Loop/Research Loop Dashboard.html", man)
            tabs = {t["key"]: t for t in s["tabs"]}
            self.assertEqual(tabs["loop"]["state"], "live")
            self.assertEqual(tabs["desk"]["state"], "waiting")
            self.assertEqual(tabs["desk"]["waits_on"], "PR 59 merge")
            for f in (Path(d) / "data").glob("*.json"):
                self.assertNotIn("PA1234567", f.read_text())

    def test_schedule_60s_open_5min_closed(self):
        with tempfile.TemporaryDirectory() as d:
            u, clock, _ = self.make(d)
            u.step()
            self.assertAlmostEqual(u.due["alpaca"] - clock.t, 60)
            self.assertAlmostEqual(u.due["github"] - clock.t, 300)
            u.alpaca_factory = lambda k, s: FakeAlpaca(k, s, clock_open=False)
            clock.t += 60
            u.step()
            self.assertAlmostEqual(u.due["alpaca"] - clock.t, 300)

    def test_quiet_minute_rewrites_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            u, clock, _ = self.make(d)
            u.step()
            p = Path(d) / "vault-out" / "Live" / "Paper Accounts.md"
            m0, g0 = p.stat().st_mtime_ns, self.status(d)["generation"]
            clock.t += 61
            u.step()
            self.assertEqual(p.stat().st_mtime_ns, m0)
            self.assertEqual(self.status(d)["generation"], g0)

    def test_failure_keeps_last_good_and_marks_stale(self):
        with tempfile.TemporaryDirectory() as d:
            u, clock, _ = self.make(d)
            u.step()
            good = json.loads((Path(d) / "data" / "alpaca.json").read_text())["accounts"]["long-term"]["data"]
            u.alpaca_factory = lambda k, s: FakeAlpaca(k, s, fail=True)
            u.gh_get = gh_down
            clock.t += 301
            u.step()
            s = self.status(d)
            self.assertFalse(s["sources"]["alpaca"]["ok"])
            self.assertTrue(s["sources"]["alpaca"]["stale"])
            self.assertIn("503", s["sources"]["alpaca"]["error"])
            self.assertFalse(s["sources"]["github"]["ok"])
            self.assertTrue(s["sources"]["github"]["stale"])
            kept = json.loads((Path(d) / "data" / "alpaca.json").read_text())["accounts"]["long-term"]["data"]
            self.assertEqual(kept, good)
            self.assertTrue(all(c["body"] for c in json.loads((Path(d) / "data" / "gh.json").read_text()).values()))

    def test_no_keys_is_said_not_faked(self):
        with tempfile.TemporaryDirectory() as d:
            u, clock, _ = self.make(d, keys=False)
            u.step()
            s = self.status(d)
            self.assertFalse(s["sources"]["alpaca"]["ok"])
            self.assertIn("no paper key", s["sources"]["alpaca"]["error"])
            self.assertTrue(s["market"]["source"].startswith("NYSE calendar"))
            acc = (Path(d) / "vault-out" / "Live" / "Paper Accounts.md").read_text()
            self.assertIn("long_term_equity: null", acc)
            self.assertIn("no data", acc)

    def test_stop_writes_red_reason(self):
        with tempfile.TemporaryDirectory() as d:
            u, clock, _ = self.make(d)
            u.stop("stop command received (launchctl bootout or logout)")
            u.run()
            s = self.status(d)
            self.assertEqual(s["state"], "stopped")
            self.assertIn("launchctl", s["reason"])

    def test_restart_keeps_last_good_times(self):
        with tempfile.TemporaryDirectory() as d:
            u, clock, _ = self.make(d)
            u.step()
            t = self.status(d)["sources"]["repo"]["last_ok_ms"]
            u2, _, _ = self.make(d, gh=gh_down)
            self.assertEqual(u2.status["sources"]["repo"]["last_ok_ms"], t)

    def test_tab_lights_up_when_pr_lands(self):
        with tempfile.TemporaryDirectory() as d:
            u, clock, st = self.make(d, extra=("Desk/Trading Desk.html",))
            u.step()
            self.assertEqual({t["key"]: t["state"] for t in self.status(d)["tabs"]}["desk"], "live")
            self.assertTrue((Path(d) / "vault-out" / "Bot" / "Desk" / "Trading Desk.html").exists())

    def test_mirror_removes_files_gone_from_repo(self):
        with tempfile.TemporaryDirectory() as d:
            repo, out = Path(d) / "repo", Path(d) / "out"
            fake_repo(repo)
            notes.mirror(repo, out)
            (repo / "Research Loop" / "Research Loop Dashboard.html").unlink()
            r = notes.mirror(repo, out)
            self.assertIn("Research Loop/Research Loop Dashboard.html", r["removed"])


if __name__ == "__main__":
    unittest.main()
