"""tools/watch.py: the bots' day between the fixed jobs. It reads, notes and starts research; it cannot trade."""
import json
import re
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from bot.reality import brokers as BR
from tools import daily_start as DS
from tools import day_report as R
from tools import watch as W

DAY = "2026-12-22"


def utc(s):
    return datetime.fromisoformat(f"{DAY}T{s}").replace(tzinfo=timezone.utc)


class Broker:
    """An account behind the real read-only client: anything but a GET would raise."""
    def __init__(self, equity=100000.0, last=100000.0, positions=(), orders=(), fail=False):
        self.equity, self.last, self.pos, self.orders, self.fail, self.seen = equity, last, list(positions), list(orders), fail, []

    def __call__(self, method, url):
        self.seen.append((method, url))
        if self.fail:
            raise RuntimeError("HTTP 500")
        path = url.split(".markets", 1)[1].split("?")[0]
        if path == "/v2/account":
            return {"equity": str(self.equity), "last_equity": str(self.last), "account_number": "PA1234567"}
        if path == "/v2/positions":
            return self.pos
        if path == "/v2/orders":
            return self.orders
        if path == "/v2/stocks/snapshots":
            return {s: {"dailyBar": {"t": f"{DAY}T05:00:00Z", "c": 101}, "prevDailyBar": {"c": 100}, "latestTrade": {"p": 101}} for s in ("SPY", "QQQ")}
        return {"news": [{"symbols": ["GEV", "OTHER"], "headline": "x"}]}


def client(name, b):
    return BR.ReadOnlyAlpaca("day-trader" if name == "day-trader" else "long-term", http=b)


BRACKET = {"symbol": "SPY", "type": "market", "status": "filled", "filled_at": f"{DAY}T15:00:03.1Z",
           "legs": [{"symbol": "SPY", "type": "limit", "status": "new"}, {"symbol": "SPY", "type": "stop", "status": "held"}]}


class Sandbox(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.root = Path(t.name); (self.root / "state/reality").mkdir(parents=True)
        self.put("state/daytrade_live.json", {"start_equity": 100000, "days": [{"date": "2026-12-14", "equity": 100000}], "last_morning": DAY})
        self.put("state/last_run.json", {"date": DAY})
        self.put("state/firm/themes_live.json", {"history": [{"date": DAY}]})

    def put(self, rel, obj):
        p = self.root / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(obj))

    def three(self, **kw):
        b = {"long-term": Broker(positions=[{"symbol": "SGOV", "change_today": "0.0001"}]), "day-trader": Broker(),
             "themes": Broker(positions=[{"symbol": "GEV", "change_today": "0.02"}])}
        b.update(kw)
        self.brokers = b
        return {n: client(n, x) for n, x in b.items()}

    def check(self, at="16:00", **kw):
        return W.check(utc(at), self.three(**kw), self.root)


class Checks(Sandbox):
    def test_a_quiet_check_reads_everything_flags_nothing_and_keeps_account_values_out(self):
        r = self.check()
        self.assertEqual(r["flags"], [])
        self.assertEqual((r["market"], r["news"]), ({"SPY": 0.01, "QQQ": 0.01}, {"GEV": 1}))
        self.assertNotRegex(json.dumps(r), r"100000|PA1234567|equity")
        W.last_worked(r, self.root)
        self.assertNotRegex((self.root / "state/last_worked.json").read_text(), r"100000|PA1234567|equity")

    def test_only_get_requests_leave(self):
        self.check()
        self.assertEqual({m for b in self.brokers.values() for m, _ in b.seen}, {"GET"})
        code = (W.ROOT / "tools/watch.py").read_text()
        self.assertIsNone(re.search(r"POST|DELETE|PATCH|daytrade_live import|theme_trader|run\.py|\bcurl\b", code))
        self.assertEqual({wf for _, wf, _ in W.STARTS}, {"news.yml", "opportunity.yml"})         # research jobs only
        for f in ("news.yml", "opportunity.yml"):
            self.assertNotIn("run.py", (W.ROOT / ".github/workflows" / f).read_text())

    def test_a_day_trade_needs_a_stop_and_must_be_gone_after_the_close(self):
        pos = [{"symbol": "SPY", "change_today": "0"}]
        self.assertEqual(self.check(**{"day-trader": Broker(positions=pos, orders=[BRACKET])})["flags"], [])
        bare = dict(BRACKET, legs=[dict(BRACKET["legs"][1], status="canceled")])
        self.assertIn("SPY without a stop order", self.check(**{"day-trader": Broker(positions=pos, orders=[bare])})["flags"][0])
        self.assertIn("still holds SPY", self.check("21:00", **{"day-trader": Broker(positions=pos, orders=[BRACKET])})["flags"][0])

    def test_losses_near_a_limit_are_flagged_before_the_limit(self):
        ok = lambda e, l: self.check(**{"day-trader": Broker(e, l)})["flags"]                    # noqa: E731
        self.assertEqual(ok(98600, 100000), [])
        self.assertIn("down 1.6% today; it stops itself at 2%", ok(98400, 100000)[0])
        self.assertIn("6.5% below its best; it stops itself at 8%", ok(93500, 93500)[0])

    def test_an_unread_account_and_a_missed_session_are_said(self):
        self.put("state/daytrade_live.json", {"days": [], "last_morning": "2026-12-21"})
        f = self.check("16:30", themes=Broker(fail=True))["flags"]
        self.assertTrue(any("couldn't read the theme baskets" in x for x in f))
        self.assertIn("The day trader's morning session did not run", f)
        self.assertNotIn("The day trader's morning session did not run", self.check("15:00")["flags"])   # still in time


class Day(Sandbox):
    def day(self, begin, minutes=W.LONGEST, **kw):
        t = [utc(begin)]
        started = []
        W.run(self.three(), lambda: t[0], lambda s: t.__setitem__(0, t[0] + timedelta(seconds=s)), self.root,
              lambda: None, lambda now, day: True, lambda wf, arg: started.append((t[0].strftime("%H:%M"), wf)) or True,
              lambda: ["SYY looks like it moved"])
        return t[0], started

    def test_two_jobs_cover_the_whole_day_and_start_each_research_job_once(self):
        end, s1 = self.day("13:30")
        end2, s2 = self.day(end.strftime("%H:%M"))
        c = json.loads((self.root / f"state/watch/{DAY}.json").read_text())["checks"]
        self.assertEqual((c[0]["at"][11:16], c[-1]["at"][11:16]), ("13:30", "23:00"))            # 7:30 AM to 5 PM in Chicago
        at = [datetime.fromisoformat(x["at"].replace("Z", "+00:00")) for x in c]
        self.assertLessEqual(max(b - a for a, b in zip(at, at[1:])), timedelta(minutes=15))
        self.assertEqual([i for i, x in enumerate(c) if x["flags"]][0], 0)                        # said once per job
        self.assertEqual([x for x, _ in s1 + s2], ["16:00", "17:00", "18:00", "19:00", "20:00", "22:00"])
        self.assertIn("from 7:30 AM to 5:00 PM", W.summary(DAY, self.root)[0])
        lw = json.loads((self.root / "state/last_worked.json").read_text())
        self.assertEqual(lw["bots"]["day-trader"]["last_worked"], f"{DAY}T23:00:00Z")
        self.assertEqual((lw["hours"]["start"], lw["hours"]["end"]), ("07:30", "17:00"))

    def test_breaks_are_said_and_a_day_without_checks_too(self):
        self.assertIn("No checks ran", W.summary(DAY, self.root)[0])
        for t in ("13:30", "13:45", "17:00"):
            W.add({"at": f"{DAY}T{t}:00Z", "flags": [f"The day trader is down 1.{t[-1]}% today; it stops itself at 2%"]}, DAY, self.root)
        s = W.summary(DAY, self.root)
        self.assertIn("with a break from 7:45 to 11:00 AM", s[0])
        self.assertEqual(len(s), 2)                                                              # one flag, said once
        self.assertIn("**Watched**", R.build(DAY, {}, None, [], [], self.root)["text"])

    def test_nothing_on_a_holiday(self):
        t = datetime(2026, 12, 25, 14, tzinfo=timezone.utc)
        self.assertEqual(W.run(self.three(), lambda: t, None, W.ROOT, None, None, None), 0)
        self.assertTrue(all(not b.seen for b in self.brokers.values()))


class Schedule(unittest.TestCase):
    WF = (W.ROOT / ".github/workflows/watch.yml").read_text()

    def coverage(self, day, late):
        """Share of 7:30 AM-5 PM Chicago watched when every start of the day comes `late` minutes late."""
        d0 = datetime.fromisoformat(day).replace(tzinfo=timezone.utc)
        starts = sorted(d0 + timedelta(days=-1 if d == "0-4" else 0, hours=h, minutes=int(m) + late)
                        for m, a, b, d in re.findall(r'cron: "(\d+) (\d+)-(\d+) \* \* (0-4|1-5)"', self.WF) for h in range(int(a), int(b) + 1))
        lo = d0.astimezone(W.NY).replace(year=d0.year, month=d0.month, day=d0.day, hour=8, minute=30)
        hi, free, seen = lo.replace(hour=18), lo, timedelta()
        for s in starts:
            if s.astimezone(W.NY).date().isoformat() != day:
                continue
            wait, why = DS.plan(s, "watch")
            if why:
                continue
            a = max(s + timedelta(seconds=wait), free)
            if a >= hi:
                break
            free = min(hi, a + timedelta(minutes=W.LONGEST))
            seen += free - a
        return seen / (hi - lo)

    def test_any_steady_delay_seen_in_december_still_covers_the_day(self):
        for day in ("2026-12-22", "2027-07-13"):
            for late in range(0, 14 * 60 + 1, 20):
                self.assertGreater(self.coverage(day, late), 0.97, (day, late))

    def test_the_job_ends_before_github_stops_it(self):
        run = self.WF[self.WF.index("\n  run:"):]
        self.assertLess(W.LONGEST + W.EVERY, int(re.search(r"timeout-minutes: (\d+)", run).group(1)))
        self.assertLess(run.index("daily_start.py gate watch"), run.index("python -m tools.watch"))


if __name__ == "__main__":
    unittest.main()
