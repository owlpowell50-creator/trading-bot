"""Financial Brain 63.1: preservation of 63.0, point-in-time safeguards and the repaired engines.

SYNTHETIC TEST DATA ONLY except where a test says it reads the frozen 63.0 snapshot (read-only). Nothing here places an
order or touches the paper bots.
"""
from __future__ import annotations

import hashlib
import json
import random
import sys
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

UTC = timezone.utc
TS = datetime(2025, 9, 30, 20, 30, tzinfo=UTC)          # 16:30 New York


def fy(year, val, accn, filed, form="10-K"):
    return {"start": f"{year}-01-01", "end": f"{year}-12-31", "val": val, "accn": accn, "filed": filed, "form": form}


def doc(rev=(), ni=()):
    return {"cik": 1, "facts": {"us-gaap": {"Revenues": {"units": {"USD": list(rev)}}, "NetIncomeLoss": {"units": {"USD": list(ni)}}}}}


def sub(filings, former=None, name="SYNTHETIC CO"):
    keys = ("accessionNumber", "acceptanceDateTime", "form", "filingDate", "reportDate", "items", "primaryDocument")
    return {"name": name, "formerNames": former or [], "filings": {"recent": {k: [f.get(k) for f in filings] for k in keys}}}


def filing(accn, accepted, form="10-K", items=""):
    return {"accessionNumber": accn, "acceptanceDateTime": accepted, "form": form, "filingDate": accepted[:10], "items": items}


def pit_table(cf, sb, at=TS):
    from bot.reality import pit as P
    from tools.fb631 import pitfund as PF
    return PF.fundamentals(cf, sb, at, ingested_at="2026-12-05T00:00:00Z", cal=P.Calendar(sessions=[]), clock="utc")


BASE_REV = [fy(2022, 100.0, "a22", "2023-02-20"), fy(2023, 110.0, "a23", "2024-02-20"), fy(2024, 121.0, "a24", "2025-02-20")]
BASE_NI = [fy(2022, 10.0, "a22", "2023-02-20"), fy(2023, 11.0, "a23", "2024-02-20"), fy(2024, 12.0, "a24", "2025-02-20")]
BASE_FILINGS = [filing("a22", "2023-02-20T21:00:00.000Z"), filing("a23", "2024-02-20T21:00:00.000Z"), filing("a24", "2025-02-20T21:00:00.000Z")]


class Preserve630(unittest.TestCase):
    def test_every_frozen_63_0_file_is_unchanged(self):
        m = json.loads((HERE / "data" / "fb631" / "fb63_frozen_manifest.json").read_text())
        bad = [p for p, h in m["files"].items() if hashlib.sha256((HERE / p).read_bytes()).hexdigest() != h]
        self.assertEqual(bad, [])
        self.assertGreaterEqual(len(m["files"]), 30)

    def test_63_0_decision_is_still_no_trade(self):
        d = json.loads((HERE / "data" / "fb63" / "decision" / "decision.json").read_text())
        self.assertEqual(d["spec_decision"], "NO TRADE")
        self.assertEqual(d["risk_review"]["decision"], "REJECT")


class Investigation630Filter(unittest.TestCase):
    """What the 63.0 repair (tools/fb46/cio.py entity_breaks) actually read: proven on synthetic filings."""

    def run630(self, cf, cut):
        from tools.fb46 import cio
        from tools.factor_data import extract
        pit = {k: [v for v in vals if v[2] <= cut] for k, vals in extract(cf).items()}      # 63.0: '<=' a DATE
        return cio.entity_breaks(cf, pit, cut)

    def test_it_never_reads_a_filing_dated_after_the_cutoff(self):
        clean = doc(BASE_REV, BASE_NI)
        later = doc(BASE_REV, BASE_NI + [fy(2023, -50.0, "r26", "2026-03-01")])      # a big restatement in 2026
        self.assertEqual(self.run630(clean, "2025-09-30"), self.run630(later, "2025-09-30"))

    def test_but_a_same_day_filing_counts_even_if_made_after_the_decision_time(self):
        cf = doc(BASE_REV, BASE_NI + [fy(2023, -50.0, "r", "2025-09-30")])              # filed on the decision DAY
        self.assertIn("2023-12-31", self.run630(cf, "2025-09-30"))                       # '<=' lets it in, whatever the hour

    def test_and_it_drops_a_legitimate_restatement_investors_knew(self):
        cf = doc(BASE_REV, BASE_NI + [fy(2023, 5.0, "r25", "2025-02-20")])              # restated in the 2024 10-K
        self.assertIn("2023-12-31", self.run630(cf, "2025-09-30"))                       # the whole year is thrown away


class PointInTime631(unittest.TestCase):
    def test_a_restatement_after_the_decision_is_invisible(self):
        sb = sub(BASE_FILINGS + [filing("r26", "2026-03-01T21:00:00.000Z")])
        a = pit_table(doc(BASE_REV, BASE_NI), sub(BASE_FILINGS))
        b = pit_table(doc(BASE_REV, BASE_NI + [fy(2023, -50.0, "r26", "2026-03-01")]), sb)
        self.assertEqual([y["net_income"] for y in a["years"]], [y["net_income"] for y in b["years"]])
        self.assertTrue(b["leak_check"]["ok"])

    def test_same_day_filing_counts_only_if_public_before_the_decision_time(self):
        early = doc(BASE_REV, BASE_NI + [fy(2023, 9.0, "e", "2025-09-30")])
        late = doc(BASE_REV, BASE_NI + [fy(2023, 9.0, "l", "2025-09-30")])
        te = pit_table(early, sub(BASE_FILINGS + [filing("e", "2025-09-30T19:00:00.000Z")]))   # 15:00 New York
        tl = pit_table(late, sub(BASE_FILINGS + [filing("l", "2025-09-30T20:45:00.000Z")]))    # 16:45 New York, after 16:30
        self.assertEqual(te["years"][1]["net_income"], 9.0)
        self.assertEqual(tl["years"][1]["net_income"], 11.0)

    def test_after_hours_filing_is_known_only_the_next_morning(self):
        cf = doc(BASE_REV, BASE_NI + [fy(2023, 9.0, "x", "2025-09-29")])
        sb = sub(BASE_FILINGS + [filing("x", "2025-09-29T22:00:00.000Z")])            # 18:00 New York the day before
        t0 = pit_table(cf, sb, datetime(2025, 9, 30, 9, 0, tzinfo=UTC))                  # 05:00 New York
        t1 = pit_table(cf, sb, datetime(2025, 9, 30, 11, 0, tzinfo=UTC))                 # 07:00 New York
        self.assertEqual(t0["years"][1]["net_income"], 11.0)
        self.assertEqual(t1["years"][1]["net_income"], 9.0)

    def test_a_restatement_public_before_the_decision_is_used_with_its_history(self):
        cf = doc(BASE_REV, BASE_NI + [fy(2023, 5.0, "a24", "2025-02-20")])
        t = pit_table(cf, sub(BASE_FILINGS))
        y = [y for y in t["years"] if y["fiscal_year_end"] == "2023-12-31"][0]
        self.assertEqual(y["net_income"], 5.0)                                            # kept, not dropped
        self.assertEqual(y["provenance"]["net_income"]["first_reported"], 11.0)
        self.assertTrue(any(r["fiscal_year_end"] == "2023-12-31" for r in t["revised_since_first_report"]))

    def test_no_future_filing_can_change_the_table_randomised(self):
        """Oracle: the table at t from all filings equals the table at t from only the filings public before t."""
        rng = random.Random(631)
        for trial in range(25):
            rev, ni, fl = [], [], []
            for i in range(12):
                y = rng.choice([2020, 2021, 2022, 2023, 2024])
                when = datetime(2021, 1, 1, tzinfo=UTC) + timedelta(days=rng.randrange(0, 2200), hours=rng.randrange(0, 24))
                accn = f"t{trial}-{i}"
                rev.append(fy(y, rng.uniform(50, 150), accn, when.date().isoformat()))
                ni.append(fy(y, rng.uniform(-20, 20), accn, when.date().isoformat()))
                fl.append(filing(accn, when.strftime("%Y-%m-%dT%H:%M:%S.000Z")))
            full = pit_table(doc(rev, ni), sub(fl))
            keep = {f["accessionNumber"] for f in fl if datetime.fromisoformat(f["acceptanceDateTime"].replace("Z", "+00:00")) < TS - timedelta(days=1)}
            cut = pit_table(doc([r for r in rev if r["accn"] in keep], [r for r in ni if r["accn"] in keep]), sub([f for f in fl if f["accessionNumber"] in keep]))
            gap = [f for f in fl if f["accessionNumber"] not in keep and datetime.fromisoformat(f["acceptanceDateTime"].replace("Z", "+00:00")) < TS]
            if gap:          # filings in the last day before the decision: availability rules decide, skip the oracle
                continue
            self.assertEqual([(y["fiscal_year_end"], y["revenue"], y["net_income"]) for y in full["years"]],
                             [(y["fiscal_year_end"], y["revenue"], y["net_income"]) for y in cut["years"]], f"trial {trial}")
            self.assertTrue(full["leak_check"]["ok"])


class SpacContinuity(unittest.TestCase):
    FORMER = [{"name": "SYNTH ACQUISITION CORP", "from": "2020-06-01T00:00:00.000Z", "to": "2022-05-02T00:00:00.000Z"}]

    def shell_doc(self, with_registrant_presentation=True):
        ni = [fy(2021, 3.2, "s21", "2022-03-01")]                                         # the shell's own 10-K
        rev = [fy(2022, 11.0, "o22", "2023-03-16")]
        ni += [fy(2022, -26.0, "o22", "2023-03-16")]
        fl = [filing("s21", "2022-03-01T21:00:00.000Z"), filing("m", "2022-05-03T20:00:00.000Z", "8-K", "2.01,5.06,9.01"),
              filing("o22", "2023-03-16T21:00:00.000Z")]
        if with_registrant_presentation:                                                  # the company's later comparatives
            rev += [fy(2021, 2.9, "o23", "2024-03-15"), fy(2023, 22.8, "o23", "2024-03-15")]
            ni += [fy(2021, -102.0, "o23", "2024-03-15"), fy(2023, -58.0, "o23", "2024-03-15")]
            fl += [filing("o23", "2024-03-15T21:00:00.000Z")]
        return doc(rev, ni), sub(fl, self.FORMER, "SYNTH POWER CORP")

    def test_shell_values_never_describe_the_operating_company(self):
        cf, sb = self.shell_doc()
        t = pit_table(cf, sb)
        self.assertEqual(t["continuity"]["entity_type"], "POST-COMBINATION REGISTRANT")
        self.assertEqual(t["continuity"]["combination_basis"], "8-K 5.06")
        y21 = [y for y in t["years"] if y["fiscal_year_end"] == "2021-12-31"][0]
        self.assertEqual(y21["net_income"], -102.0)
        self.assertIn("accounting predecessor", y21["provenance"]["net_income"]["class"])
        self.assertTrue(any(x["value"] == 3.2 for x in t["excluded_shell_values"]))

    def test_shell_only_period_is_unresolved_not_merged(self):
        cf, sb = self.shell_doc(with_registrant_presentation=False)
        t = pit_table(cf, sb, datetime(2023, 6, 30, 20, 30, tzinfo=UTC))
        self.assertEqual([y["fiscal_year_end"] for y in t["years"]], ["2022-12-31"])
        self.assertIn("2021-12-31", t["unresolved_periods"])

    def test_rename_date_is_the_fallback_when_the_8k_is_not_in_the_list(self):
        cf, sb = self.shell_doc()
        rec = sb["filings"]["recent"]
        keep = [i for i, a in enumerate(rec["accessionNumber"]) if a != "m"]
        sb["filings"]["recent"] = {k: [v[i] for i in keep] for k, v in rec.items()}
        t = pit_table(cf, sb)
        self.assertEqual(t["continuity"]["combination_basis"], "rename date")
        self.assertEqual([y for y in t["years"] if y["fiscal_year_end"] == "2021-12-31"][0]["net_income"], -102.0)

    def test_an_ordinary_company_is_untouched(self):
        t = pit_table(doc(BASE_REV, BASE_NI), sub(BASE_FILINGS))
        self.assertEqual(t["continuity"]["entity_type"], "OPERATING COMPANY")
        self.assertEqual(t["excluded_shell_values"], [])
        self.assertEqual([y["net_income"] for y in t["years"]], [10.0, 11.0, 12.0])

    def test_nuscale_frozen_snapshot_read_only(self):
        import gzip
        snap = HERE / "data" / "fb63" / "snapshot"
        cf = json.loads(gzip.open(snap / "sec_companyfacts.json.gz", "rt").read())
        fl = json.loads((snap / "sec_filings.json").read_text())["filings"]
        ident = json.loads((snap / "identity.json").read_text())
        sb = sub(fl, ident["former_names_until_decision"], "NUSCALE POWER Corp")
        t = pit_table(cf, sb)
        y21 = [y for y in t["years"] if y["fiscal_year_end"] == "2021-12-31"][0]
        self.assertEqual(y21["net_income"], -102493000.0)
        self.assertEqual(y21["provenance"]["net_income"]["accession"], "0001822966-24-000039")
        self.assertEqual(y21["provenance"]["net_income"]["first_reported"], 3202748)
        self.assertTrue(t["leak_check"]["ok"])


if __name__ == "__main__":
    unittest.main()


def bars(n=40, px=100.0, vol=1e6, start="2025-01-02", flat=False):
    out, d = [], date.fromisoformat(start)
    while len(out) < n:
        if d.weekday() < 5:
            p = px if flat else px * (1 + 0.002 * ((len(out) % 5) - 2))
            out.append({"date": d.isoformat(), "open": p, "high": p * 1.01, "low": p * 0.99, "close": p, "volume": vol})
        d += timedelta(days=1)
    return out


def jump(rows, i, factor, vol=None):
    for r in rows[i:]:
        for k in ("open", "high", "low", "close"):
            r[k] *= factor
    if vol is not None:
        rows[i]["volume"] = vol
    return rows


class PriceCheck(unittest.TestCase):
    def c(self, rows, **kw):
        from tools.fb631 import pricecheck as PC
        return PC.classify(rows, "SYNT", **kw)

    def test_valid_extreme_move_is_confirmed_not_an_error(self):
        rows = jump(bars(), 30, 1.4, vol=5e6)
        f = self.c(rows, adjusted=False, second={r["date"]: r["close"] for r in rows}, second_label="SIP")
        self.assertEqual(f[0]["classification"], "CONFIRMED MARKET MOVE")

    def test_unapplied_split_in_an_adjusted_series_is_an_error(self):
        rows = jump(bars(), 30, 0.5)
        f = self.c(rows, adjusted=True, splits=[{"date": rows[30]["date"], "ratio": 2.0}])
        self.assertEqual(f[0]["classification"], "LIKELY DATA ERROR")

    def test_recorded_split_in_an_as_traded_series_is_a_valid_observation(self):
        rows = jump(bars(), 30, 0.5)
        f = self.c(rows, adjusted=False, splits=[{"date": rows[30]["date"], "ratio": 2.0}])
        self.assertEqual(f[0]["classification"], "CONFIRMED MARKET MOVE")
        self.assertIn("split", f[0]["cause"][0])

    def test_unrecorded_split_ratio_without_confirmation_is_an_error(self):
        rows = jump(bars(), 30, 1 / 3)
        self.assertEqual(self.c(rows, adjusted=True)[0]["classification"], "LIKELY DATA ERROR")

    def test_bad_tick_that_reverses_on_low_volume(self):
        rows = bars()
        rows[30].update(close=150.0, high=151.0, volume=2e5)
        rows[31].update(volume=2e5)
        f = self.c(rows, adjusted=False)
        self.assertEqual(f[0]["classification"], "LIKELY DATA ERROR")

    def test_second_source_disagreement_is_an_error(self):
        rows = jump(bars(), 30, 0.7, vol=3e6)
        second = {r["date"]: (r["close"] if i < 30 else r["close"] / 0.7) for i, r in enumerate(rows)}
        self.assertEqual(self.c(rows, adjusted=True, second=second, second_label="SIP")[0]["classification"], "LIKELY DATA ERROR")

    def test_stale_prices_then_catch_up_stay_unresolved(self):
        rows = jump(bars(flat=True), 30, 1.3)
        f = self.c(rows, adjusted=False, second={r["date"]: r["close"] for r in rows}, second_label="SIP")
        self.assertEqual(f[0]["classification"], "UNRESOLVED")              # flat history = stale-looking, nothing corroborates

    def test_no_second_source_and_no_evidence_is_unresolved_and_blocks_a_buy(self):
        from tools.fb631 import pricecheck as PC
        rows = jump(bars(), 30, 1.3)
        f = self.c(rows, adjusted=False)
        self.assertEqual(f[0]["classification"], "UNRESOLVED")
        self.assertEqual(len(PC.blocks_buy(f, rows[0]["date"])), 1)

    def test_reopening_after_a_halt_with_volume_is_confirmed(self):
        rows = bars()
        del rows[25:28]                                                       # three sessions missing: a halt
        rows = jump(rows, 25, 0.6, vol=8e6)
        f = self.c(rows, adjusted=False, second={r["date"]: r["close"] for r in rows}, second_label="SIP")
        self.assertEqual(f[0]["classification"], "CONFIRMED MARKET MOVE")
        self.assertIn("yes", f[0]["stages"]["7 halt / reopening"])

    def test_the_three_real_cases(self):
        v = json.loads((HERE / "data" / "fb631" / "pricecheck_validation.json").read_text())
        got = {(c["symbol"], c["date"]): c["classification"] for c in v["cases"]}
        self.assertEqual(got, {("SMR", "2024-10-16"): "CONFIRMED MARKET MOVE", ("SMR", "2025-01-27"): "CONFIRMED MARKET MOVE",
                               ("PDBC", "2026-12-03"): "LIKELY DATA ERROR"})
