"""tools/macro.py: the recession lights from the publishers themselves (Treasury, BLS). Offline: every
answer here is a small made-up copy of the publisher's format; no test reads the live state files."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
import urllib.error
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import macro as MA  # noqa: E402

TODAY = date(2026, 12, 21)


@lru_cache(maxsize=None)
def treasury_year(y, gap, today):
    d, rows = date(y, 1, 2), []
    while d.year == y and d <= today:
        if d.weekday() == 4 or d == today:                             # one day a week is enough: the job keeps one a week
            rows.append((d.isoformat(), 4.0, 4.0 + (gap if gap is not None and d.isoformat() > "2026-12-01" else 0.5)))
        d += timedelta(days=1)
    return treasury_xml(rows)


def treasury_xml(rows):
    e = "".join(f'<entry><content type="application/xml"><m:properties><d:NEW_DATE m:type="Edm.DateTime">{d}T00:00:00</d:NEW_DATE>'
                + (f'<d:BC_3MONTH m:type="Edm.Double">{a}</d:BC_3MONTH>' if a is not None else '<d:BC_3MONTH m:type="Edm.Double" m:null="true" />')
                + f'<d:BC_10YEAR m:type="Edm.Double">{b}</d:BC_10YEAR></m:properties></content></entry>' for d, a, b in rows)
    return ('<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom" xmlns:d="http://schemas.microsoft.com/ado/2007/08/dataservices" '
            'xmlns:m="http://schemas.microsoft.com/ado/2007/08/dataservices/metadata">' + e + "</feed>").encode()


def bls_json(vals, status="REQUEST_SUCCEEDED", message=()):
    data = [{"year": k[:4], "period": "M" + k[5:7], "value": v} for k, v in sorted(vals.items(), reverse=True)]
    return json.dumps({"status": status, "message": list(message), "Results": {"series": [{"seriesID": "LNS14000000", "data": data}]}}).encode()


def months(a, b):
    y, m = map(int, a.split("-"))
    while f"{y}-{m:02d}" <= b:
        yield f"{y}-{m:02d}"
        y, m = (y, m + 1) if m < 12 else (y + 1, 1)


class Net:
    """A stand-in for macro.http: answers like the two publishers, counts the requests, can refuse one of them."""

    def __init__(self, refuse=(), unemployment=None, gap=None, today=TODAY):
        self.calls, self.refuse, self.gap, self.today = [], refuse, gap, today
        self.u = unemployment or {k: "4.0" for k in months("1998-01", "2026-11")}

    def __call__(self, url, data=None, content_type=None):
        self.calls.append(url)
        for word in self.refuse:
            if word in url:
                raise MA.Refused(f"HTTP 403 from {word}")
        if "treasury" in url:
            return treasury_year(int(url.rsplit("=", 1)[1]), self.gap, self.today)
        if "bls.gov" in url:
            q = json.loads(data)
            return bls_json({k: v for k, v in self.u.items() if q["startyear"] <= k[:4] <= q["endyear"]})
        raise AssertionError("asked an unexpected site: " + url)


def build(net, prev=None, today=TODAY):
    with mock.patch.object(MA, "http", net):
        return MA.build(prev or {}, today)


class Sources(unittest.TestCase):
    def test_no_request_goes_to_fred(self):
        net = Net()
        d = build(net)
        self.assertEqual(sorted(k for k in d["series"]), ["SAHM", "T10Y3M"])
        self.assertTrue(all(any(h in u for h in ("home.treasury.gov", "api.bls.gov")) for u in net.calls))
        self.assertNotIn("stlouisfed", " ".join(net.calls))

    def test_values_are_the_publishers_own(self):
        s = build(Net())["series"]
        self.assertEqual(s["T10Y3M"]["latest"], 0.5)
        self.assertEqual(s["T10Y3M"]["latest_date"], "2026-12-21")
        self.assertEqual(s["SAHM"]["latest"], 0.0)
        self.assertEqual(s["SAHM"]["dates"][0], "2000-01-01")
        self.assertEqual(s["SAHM"]["latest_date"], "2026-11-01")

    def test_lights(self):
        self.assertTrue(build(Net(gap=-0.2))["series"]["T10Y3M"]["warn"])
        u = {k: "4.0" for k in months("1998-01", "2026-11")}
        u.update({"2026-09": "4.6", "2026-10": "4.7", "2026-11": "4.8"})
        d = build(Net(unemployment=u))
        self.assertTrue(d["series"]["SAHM"]["warn"])
        self.assertAlmostEqual(d["series"]["SAHM"]["latest"], 0.7, places=6)
        self.assertEqual((d["lights_on"], d["lights"]), (1, 2))

    def test_a_month_the_bls_never_published_is_skipped(self):
        u = {k: "4.0" for k in months("1998-01", "2026-11")}
        u["2025-10"] = "-"                                             # no household survey in October 2025
        d = build(Net(unemployment=u))
        self.assertNotIn("2025-10-01", d["series"]["SAHM"]["dates"])
        self.assertEqual(d["errors"], {})


class Requests(unittest.TestCase):
    def test_an_ordinary_day_asks_little_and_gives_the_same_series(self):
        full = build(Net())
        net = Net()
        again = build(net, full)
        self.assertEqual(sum("treasury" in u for u in net.calls), 2)   # this year and last year
        self.assertEqual(sum("bls.gov" in u for u in net.calls), 1)
        self.assertEqual(len(net.calls), 3)
        for sid in ("T10Y3M", "SAHM"):
            self.assertEqual(again["series"][sid]["dates"], full["series"][sid]["dates"], sid)
            self.assertEqual(again["series"][sid]["values"], full["series"][sid]["values"], sid)

    def test_history_from_another_source_is_not_mixed_in(self):
        old = {"series": {"T10Y3M": {"name": "10Y-3M curve", "dates": ["2001-01-05"], "values": [9.9], "latest_date": "2001-01-05", "warn": False, "note": ""}}}
        d = build(Net(), old)
        self.assertNotIn(9.9, d["series"]["T10Y3M"]["values"])
        self.assertEqual(d["series"]["T10Y3M"]["dates"][0][:4], "2000")

    def test_a_refusal_is_not_asked_again(self):
        err = urllib.error.HTTPError("https://x", 403, "Forbidden", {}, None)
        with mock.patch.object(MA.urllib.request, "urlopen", side_effect=err) as op, mock.patch.object(MA.time, "sleep"):
            with self.assertRaises(MA.Refused):
                MA.http("https://home.treasury.gov/x")
        self.assertEqual(op.call_count, 1)

    def test_a_busy_server_is_asked_again(self):
        err = urllib.error.HTTPError("https://x", 503, "Unavailable", {}, None)
        with mock.patch.object(MA.urllib.request, "urlopen", side_effect=err) as op, mock.patch.object(MA.time, "sleep"):
            with self.assertRaises(RuntimeError):
                MA.http("https://home.treasury.gov/x")
        self.assertEqual(op.call_count, 3)

    def test_the_bls_daily_limit_is_an_error_not_an_empty_series(self):
        with mock.patch.object(MA, "http", lambda *a, **k: bls_json({}, "REQUEST_NOT_PROCESSED", ["daily threshold reached"])):
            with self.assertRaisesRegex(RuntimeError, "daily threshold"):
                MA.unemployment(2017, 2026)


class Failures(unittest.TestCase):
    def test_a_refused_source_keeps_its_last_values_and_says_so(self):
        full = build(Net())
        later = TODAY + timedelta(days=1)
        d = build(Net(refuse=("treasury",)), full, later)
        self.assertIn("T10Y3M", d["errors"])
        self.assertEqual(d["series"]["T10Y3M"]["values"], full["series"]["T10Y3M"]["values"])
        self.assertIn("not refreshed", d["series"]["T10Y3M"]["note"])
        self.assertNotIn("not refreshed", d["series"]["SAHM"]["note"])
        twice = build(Net(refuse=("treasury",)), d, later)
        self.assertEqual(twice["series"]["T10Y3M"]["note"].count("not refreshed"), 1)

    def test_a_source_that_stops_moving_is_an_error(self):
        full = build(Net())
        d = build(Net(today=TODAY), full, TODAY + timedelta(days=40))
        self.assertIn("days old", d["errors"]["T10Y3M"])

    def test_exit_code_and_file(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "macro.json"
            with mock.patch.object(MA, "OUT", out), mock.patch.object(MA, "today_utc", lambda: TODAY):
                with mock.patch.object(MA, "http", Net()):
                    self.assertEqual(MA.main(), 0)
                good = out.read_text()
                with mock.patch.object(MA, "http", Net(refuse=("bls.gov",))):
                    self.assertEqual(MA.main(), 1)                     # part of it failed: saved, and the run turns red
                self.assertIn("SAHM", json.loads(out.read_text())["errors"])
                out.write_text(good)
                with mock.patch.object(MA, "http", Net(refuse=("treasury", "bls.gov"))):
                    self.assertEqual(MA.main(), 1)
                self.assertEqual(out.read_text(), good)                # nothing downloaded: the last good file stays


class Paused(unittest.TestCase):
    PREV = {"series": {
        "NFCI": {"name": "Chicago Fed financial conditions", "unit": "", "dates": ["2026-12-04", "2026-12-11"], "values": [-0.4, -0.43],
                 "latest": -0.43, "latest_date": "2026-12-11", "warn": True, "note": "looser than average"},
        "ICSA": {"name": "Initial jobless claims", "unit": "", "dates": ["2026-12-12"], "values": [181000.0], "latest": 181000.0,
                 "latest_date": "2026-12-12", "warn": False, "note": "-19% on a year ago"},
        "BAMLH0A0HYM2": {"name": "High-yield credit spread", "unit": "pp", "dates": [], "values": [], "latest_date": "2026-12-16", "warn": False,
                         "note": "over Treasuries · light off", "licensed": "ICE", "bands": [["2026-12-16", "below 5", False]]}}}

    def test_paused_lights_keep_their_history_but_never_count(self):
        net = Net()
        d = build(net, self.PREV)
        self.assertEqual(sorted(d["paused"]), ["BAMLH0A0HYM2", "ICSA", "NFCI"])
        self.assertEqual((d["lights_on"], d["lights"]), (0, 2))
        for sid in d["paused"]:
            self.assertFalse(d["series"][sid]["warn"])
            self.assertTrue(d["series"][sid]["note"].startswith("paused, last data 2026-12-"))
        self.assertEqual(d["series"]["NFCI"]["values"], [-0.4, -0.43])
        self.assertEqual(d["series"]["BAMLH0A0HYM2"]["bands"], [["2026-12-16", "below 5", False]])
        self.assertEqual((d["series"]["BAMLH0A0HYM2"]["dates"], d["series"]["BAMLH0A0HYM2"]["values"]), ([], []))
        self.assertEqual(build(Net(), d)["series"]["NFCI"], d["series"]["NFCI"])


class StaleDataIsNotUsed(unittest.TestCase):
    """A label must never rest on a figure that stopped being refreshed."""

    def data(self):
        from tools.titan import regime as RG
        D = RG.Data.__new__(RG.Data)
        D.fred = {"NFCI": [("2026-12-04", -0.4), ("2026-12-11", -0.43)]}
        D.hy_bands = [["2026-12-16", "below 5", False]]
        D.credit, D.credit_labels = {}, {"2026-10": "calm", "2026-11": "calm"}
        return D

    def test_titan_regime(self):
        D = self.data()
        self.assertEqual(D.fred_at("NFCI", "2026-12-21"), ("2026-12-11", -0.43))
        self.assertIsNone(D.fred_at("NFCI", "2027-02-15"))
        self.assertIsNotNone(D.hy_band_at("2026-12-28"))
        self.assertIsNone(D.hy_band_at("2027-02-15"))
        self.assertEqual(D.credit_label_at("2026-12-21"), ("2026-11", "calm"))
        self.assertIsNone(D.credit_label_at("2027-02-15"))

    def test_learning_regime(self):
        from bot.learn import regime as LR
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "state").mkdir()
            (Path(t) / "state" / "macro.json").write_text(json.dumps({"series": {"BAMLH0A0HYM2": {"bands": [["2026-12-16", "below 5", False]]}}}))
            with mock.patch.object(LR, "ROOT", Path(t)):
                self.assertEqual(LR._hy_spread("2026-12-22"), ("2026-12-16", "below 5"))
                self.assertIsNone(LR._hy_spread("2027-02-15"))


class CreditHistory(unittest.TestCase):
    def test_a_refusal_never_wipes_the_saved_labels(self):
        """18 Dec 2026: FRED refused, and 492 months of saved labels were overwritten with an empty file."""
        from tools.titan import data as DT
        with tempfile.TemporaryDirectory() as t:
            st = Path(t)
            old = {"generated": "2026-12-18T01:47:49Z", "source": "s", "license": "l", "errors": [],
                   "series": {"BAA10Y": {"last_complete_month": "2026-11", "labels": {"2026-10": "calm", "2026-11": "calm"}}}}
            (st / "credit_history.json").write_text(json.dumps(old))
            with mock.patch.object(DT, "STATE", st), mock.patch.object(DT, "CREDIT_RUN_ONLY", st / "full.json"), \
                    mock.patch("urllib.request.urlopen", side_effect=AssertionError("no download is allowed")):
                res = DT.credit_history()
            saved = json.loads((st / "credit_history.json").read_text())
            self.assertEqual(saved["series"], old["series"])
            self.assertEqual(saved["generated"], old["generated"])     # the date stays the date of the data
            self.assertIn("St. Louis Fed", saved["paused"])
            self.assertFalse(res.get("errors"))


if __name__ == "__main__":
    unittest.main()
