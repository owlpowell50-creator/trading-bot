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
try:
    import numpy  # noqa: F401
    HAVE_NP = True
except ImportError:          # the bots' bare Python 3.11 environment: the research engines need numpy (tools/factor_data.py)
    HAVE_NP = False
NEEDS_NP = unittest.skipUnless(HAVE_NP, "needs numpy (tools/factor_data.py, the research environment)")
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


@NEEDS_NP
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


# ================================================================================================ phase 6 onward
sys.path.insert(0, str(HERE / "tests"))
_SHARED = {}


def nuscale_case():
    """The 63.0 snapshot as a strategy case (read-only)."""
    from tools.fb63 import research as R
    L = R.load()
    ident = L["identity"]
    return {"symbol": "SMR", "cik": ident["cik"], "name": ident["name_at_decision"], "sic": ident.get("sic"), "date": "2025-09-30",
            "rows": L["prices"]["SMR"], "spy_rows": L["prices"]["SPY"], "sector_rows": L["prices"].get("XLI"), "cf": L["cf"],
            "filings": L["filings"]["filings"], "former_names": ident["former_names_until_decision"], "news": L["news"],
            "macro": L["macro"]}, L


def synth_backtest():
    """The synthetic world run once through the whole backtest (shared by several tests)."""
    if "bt" not in _SHARED:
        import gzip
        import tempfile
        import fb631_synth as W
        from tools.fb631 import backtest as BT
        BT.yahoo_index = lambda s: {}
        BT.log = lambda *a: None
        L, SEC, B, U = W.world()
        out = Path(tempfile.mkdtemp())
        BT.run(L=L, SEC=SEC, B=B, out=out, universe=U)
        _SHARED["bt"] = {"out": out, "res": json.loads((out / "backtest.json").read_text()),
                         "trades": [json.loads(l) for l in gzip.open(out / "trades.jsonl.gz", "rt")], "world": (L, SEC, B, U)}
    return _SHARED["bt"]


def synth_case(ds="2017-03-31"):
    """A strategy case for the synthetic growth company AAA on day ds (approved when the quant line is assumed)."""
    from tools.fb631 import backtest as BT, strategy as ST
    L, SEC, B, U = synth_backtest()["world"]
    d = date.fromisoformat(ds)
    at = ST.decision_time(d)
    sec = SEC.get(1001)
    fu = BT.Fund(sec["cf"], sec["sub"])
    k = B["dates"].index(ds)
    rows = BT.rows_asof(B, 0, k)
    return BT.case_for("AAA", 1001, fu, sec, rows, BT.rows_asof(B, 2, k), d, at, fu.filings_before(at))


@NEEDS_NP
class StrategyExact(unittest.TestCase):
    """cio-630 is exactly the engine that decided 63.0."""

    def test_frozen_engine_hash(self):
        from tools.fb631 import strategy as ST
        self.assertEqual(hashlib.sha256(ST.FROZEN_CIO.read_bytes()).hexdigest(), ST.FROZEN_CIO_SHA)
        rec = json.loads((HERE / "data/fb63/decision/decision.json").read_text())
        self.assertEqual(rec["integrity"]["engine_source_sha256"]["tools/fb46/cio.py"], ST.FROZEN_CIO_SHA)
        self.assertTrue(all(v["same"] for v in ST.engine_hashes().values()))

    def test_cio_630_reproduces_the_nuscale_decision(self):
        from tools.fb631 import strategy as ST
        C, L = nuscale_case()
        r = ST.decide("cio-630", C, quant=L["quant"])
        rec = json.loads((HERE / "data/fb63/decision/decision.json").read_text())
        self.assertEqual((r["final"], r["spec_decision"], r["why"]), (rec["final_engine_decision"], rec["spec_decision"], rec["why"]))
        self.assertEqual(r["stances"], rec["stances"])
        self.assertEqual((r["risk"]["decision"], r["risk"]["failed"]), (rec["risk_review"]["decision"], rec["risk_review"]["failed"]))
        self.assertEqual([(c["check"], c["result"], c["severity"]) for c in r["challenges"]],
                         [(c["check"], c["result"], c["severity"]) for c in rec["challenges"]])
        self.assertEqual([y["net_income"] for y in r["fundamental_table"]["years"]], [y["net_income"] for y in rec["fundamental_table_cio"]["years"]])

    def test_cio_631_uses_point_in_time_values_on_nuscale(self):
        from tools.fb631 import strategy as ST
        C, L = nuscale_case()
        r = ST.decide("cio-631", C, quant={"validated_edge": False, "verdict": "test"})
        y21 = [y for y in r["fundamental_table"]["years"] if y["fiscal_year_end"] == "2021-12-31"][0]
        self.assertEqual(y21["net_income"], -102493000.0)
        self.assertEqual(r["final"], "NO TRADE")


@NEEDS_NP
class FastPaths(unittest.TestCase):
    """The backtest's per-filer shortcuts equal the engine paths."""

    def test_fund_cache_equals_engine_on_nuscale(self):
        from tools.fb631 import backtest as BT, strategy as ST
        C, L = nuscale_case()
        sub = ST.submissions_doc(C["filings"], C["former_names"], C["name"])
        fu = BT.Fund(C["cf"], sub)
        for ds in ("2025-09-30", "2024-03-28", "2023-03-31"):
            d = date.fromisoformat(ds)
            at = ST.decision_time(d)
            self.assertEqual(fu.fd("cio-630", d, at)["years"], ST.fd_630(C["cf"], d)["years"])
            self.assertEqual(fu.fd("cio-631", d, at)["years"], ST.fd_631(C["cf"], C["filings"], C["former_names"], C["name"], at)["years"])

    def test_technical_on_the_last_600_bars_equals_all_bars(self):
        from tools.fb631 import strategy as ST
        C, L = nuscale_case()
        at = ST.decision_time(date(2025, 9, 30))
        self.assertEqual(ST.technical("SMR", C["rows"], at)["stance"], ST.technical("SMR", C["rows"][-600:], at)["stance"])

    def test_rows_are_rescaled_to_the_decision_day_share_basis(self):
        from tools.fb631 import backtest as BT
        L, SEC, B, U = synth_backtest()["world"]
        k = B["dates"].index("2019-12-31")                      # before AAA's 2-for-1 split of 2020-06-01
        rows = BT.rows_asof(B, 0, k)
        self.assertAlmostEqual(rows[-1]["close"], B["raw"][0, k], places=6)
        after, _ = BT.rows_after(B, 0, k, "2020-12-31")
        j = [r["date"] for r in after].index(next(r["date"] for r in after if r["date"] >= "2020-06-01"))
        self.assertAlmostEqual(after[j]["close"] / after[j - 1]["close"], B["c"][0, B["dates"].index(after[j]["date"])] /
                               B["c"][0, B["dates"].index(after[j - 1]["date"])], places=9)   # no fake -50% at the split

    def test_dividends_are_inferred_on_spy(self):
        from tools.fb631 import backtest as BT
        L, SEC, B, U = synth_backtest()["world"]
        k = B["dates"].index("2019-01-31")
        _, divs = BT.rows_after(B, 2, k, "2019-12-31")
        self.assertEqual(len(divs), 4)
        self.assertTrue(all(0 < v < 2 for v in divs.values()))


@NEEDS_NP
class Bot1Handoff(unittest.TestCase):
    def test_shell_first_filed_values_are_listed_with_the_months_used(self):
        from tools.fb631 import backtest as BT
        cf, sb = SpacContinuity().shell_doc()
        fu = BT.Fund(cf, sb)
        rows, spac = BT.affected_rows(1, fu, ["2022-04", "2022-06", "2023-01"], ["SYN"])
        self.assertEqual(spac["entity_type"], "POST-COMBINATION REGISTRANT")
        r = [x for x in rows if x["label"] == "net_income" and x["fiscal_year_end"] == "2021-12-31"][0]
        self.assertEqual((r["first_filed_value"], r["accession"]), (3.2, "s21"))
        self.assertEqual(r["universe_months_after_filing"], ["2022-04", "2022-06", "2023-01"])

    def test_an_ordinary_company_is_not_listed(self):
        import fb631_synth as W
        from tools.fb631 import backtest as BT
        cf, sb = W._cf_and_sub(9, 1.1, 0.1, 0.0)
        self.assertEqual(BT.affected_rows(9, BT.Fund(cf, sb), [], []), ([], None))


@NEEDS_NP
class BacktestSynthetic(unittest.TestCase):
    def test_the_whole_pass_runs_and_reports(self):
        bt = synth_backtest()
        r = bt["res"]
        for v in ("cio-630", "cio-631"):
            self.assertGreater(r["versions"][v]["filled"], 10)
            self.assertIn("account_100k", r["versions"][v])
        self.assertTrue(all(t["symbol"] == "AAA" for t in bt["trades"]))      # the shrinking company is never approved
        self.assertTrue((bt["out"] / "event_windows.json").exists() and (bt["out"] / "bot1_affected.json").exists())
        self.assertTrue(r["missing_inputs"])

    def test_quant_line_uses_only_trades_closed_before_the_decision(self):
        from tools.fb631 import strategy as ST
        tr = synth_backtest()["trades"]
        q = ST.validated_edge(tr, "cio-631", date(2019, 6, 3))
        self.assertTrue(all(t["exit"] < "2019-06-03" for t in tr if t["version"] == "cio-631" and t["formed"] <= q["last_month"]
                            and t["exit"] < "2019-06-03"))
        n_closed = sum(1 for t in tr if t["version"] == "cio-631" and t.get("excess") is not None and t["exit"] < "2019-06-03")
        self.assertEqual(q["closed_trades"], n_closed)


class Events(unittest.TestCase):
    def test_estimate_from_last_year_and_status(self):
        import fb631_synth as W
        from tools.fb631 import events as EV
        from tools.fb63 import fetch as FX
        cf, sub = W._cf_and_sub(7, 1.1, 0.1, 0.0)
        fl = FX.filings_before(sub, datetime(2024, 6, 28, 20, 30, tzinfo=UTC))
        e = EV.next_report(fl, date(2024, 6, 28))
        self.assertEqual(e["status"], "ESTIMATED")
        self.assertFalse(e["confirmed_available"])
        self.assertEqual(e["expected_around"], "2024-07-30")                    # 2023-08-01 + 364 days
        a = EV.actual_after(FX.filings_before(sub, datetime(2025, 1, 1, tzinfo=UTC)), datetime(2024, 6, 28, 20, 30, tzinfo=UTC))
        self.assertEqual(a["accepted"][:10], "2024-08-01")


class Shares(unittest.TestCase):
    XML = b"""<xbrl xmlns="http://www.xbrl.org/2003/instance" xmlns:dei="http://xbrl.sec.gov/dei/2023" xmlns:xbrldi="http://xbrl.org/2006/xbrldi">
    <context id="a"><entity><segment><xbrldi:explicitMember dimension="us-gaap:StatementClassOfStockAxis">us-gaap:CommonClassAMember</xbrldi:explicitMember></segment></entity><period><instant>2025-08-01</instant></period></context>
    <context id="b"><entity><segment><xbrldi:explicitMember dimension="us-gaap:StatementClassOfStockAxis">us-gaap:CommonClassBMember</xbrldi:explicitMember></segment></entity><period><instant>2025-08-01</instant></period></context>
    <dei:EntityCommonStockSharesOutstanding contextRef="a" unitRef="shares">120,000,000</dei:EntityCommonStockSharesOutstanding>
    <dei:EntityCommonStockSharesOutstanding contextRef="b" unitRef="shares">170,000,000</dei:EntityCommonStockSharesOutstanding>
    <dei:TradingSymbol contextRef="a">SMR</dei:TradingSymbol></xbrl>"""

    def test_up_c_class_b_is_reported_never_priced(self):
        from tools.fb631 import shares as SH
        cls = SH.classes(SH.parse_instance(self.XML))
        r = SH.reconcile(cls, "SMR", 10.0, date(2025, 9, 30), weighted_avg_diluted=999e6)
        self.assertEqual(r["status"], "RECONCILED")
        self.assertEqual(r["market_cap"], 1.2e9)
        self.assertEqual(r["unlisted_classes"][0]["shares"], 170e6)
        self.assertIn("ESTIMATE", r["if_exchanged"]["label"])
        self.assertEqual(r["weighted_average_diluted_not_used"], 999e6)

    def test_stale_or_missing_counts_give_no_market_cap(self):
        from tools.fb631 import shares as SH
        cls = SH.classes(SH.parse_instance(self.XML))
        self.assertIsNone(SH.reconcile(cls, "SMR", 10.0, date(2026, 6, 30))["market_cap"])
        self.assertEqual(SH.reconcile([], "SMR", 10.0, date(2025, 9, 30))["status"], "UNRESOLVED")

    def test_a_subsidiary_co_registrant_is_not_the_parent(self):
        from tools.fb631 import shares as SH
        xml = (b'<xbrl xmlns="http://www.xbrl.org/2003/instance" xmlns:dei="http://xbrl.sec.gov/dei/2023" xmlns:xbrldi="http://xbrl.org/2006/xbrldi">'
               b'<context id="p"><entity></entity><period><instant>2025-07-30</instant></period></context>'
               b'<context id="s"><entity><segment><xbrldi:explicitMember dimension="dei:LegalEntityAxis">x:SubMember</xbrldi:explicitMember>'
               b'</segment></entity><period><instant>2025-07-30</instant></period></context>'
               b'<dei:EntityCommonStockSharesOutstanding contextRef="p">230,000,000</dei:EntityCommonStockSharesOutstanding>'
               b'<dei:EntityCommonStockSharesOutstanding contextRef="s">1</dei:EntityCommonStockSharesOutstanding></xbrl>')
        r = SH.reconcile(SH.classes(SH.parse_instance(xml)), "EVRG", 60.0, date(2025, 9, 30))
        self.assertEqual(r["shares_used"], 230e6)

    def test_the_registered_class_gets_the_symbol_by_its_title(self):
        from tools.fb631 import shares as SH
        xml = self.XML.replace(b'<dei:TradingSymbol contextRef="a">SMR</dei:TradingSymbol>',
                               b'<context id="p"><entity></entity><period><instant>2025-08-01</instant></period></context>'
                               b'<dei:TradingSymbol contextRef="p">SMR</dei:TradingSymbol><dei:Security12bTitle contextRef="p">Class A Common Stock</dei:Security12bTitle>')
        r = SH.reconcile(SH.classes(SH.parse_instance(xml)), "SMR", 10.0, date(2025, 9, 30))
        self.assertEqual((r["status"], r["market_cap"]), ("RECONCILED", 1.2e9))

    def test_two_classes_without_symbols_are_unresolved(self):
        from tools.fb631 import shares as SH
        cls = [{"class": "A", "shares": 1e6, "as_of": "2025-08-01", "trading_symbol": None}, {"class": "B", "shares": 2e6, "as_of": "2025-08-01", "trading_symbol": None}]
        self.assertEqual(SH.reconcile(cls, "X", 10.0, date(2025, 9, 30))["status"], "UNRESOLVED")


class NewsArchive(unittest.TestCase):
    def test_fomc_page_parse(self):
        from tools.fb631 import newsarchive as NA
        html = ('<h4><a>2024 FOMC Meetings</a></h4><div class="fomc-meeting__month col-xs-5"><strong>January</strong></div>'
                '<div class="fomc-meeting__date col-xs-4">30-31</div><div class="fomc-meeting__month"><strong>March</strong></div>'
                '<div class="fomc-meeting__date">19-20*</div>')
        self.assertEqual([x["statement_date"] for x in NA.fomc_dates(html)], ["2024-01-31", "2024-03-20"])

    def test_coverage_is_labelled_incomplete_without_a_newswire(self):
        from tools.fb631 import newsarchive as NA
        self.assertEqual(NA.coverage([], 0, [1])["label"], "INCOMPLETE")

    def test_press_release_headline(self):
        from tools.fb631 import newsarchive as NA
        html = b"<html><body><p>Exhibit 99.1</p><p>&nbsp;</p><b>NuScale Power Reports Second Quarter 2025 Results</b></body></html>"
        self.assertEqual(NA.press_release_title(html), "NuScale Power Reports Second Quarter 2025 Results")


@NEEDS_NP
class CohortDecision(unittest.TestCase):
    """The decision stage on a case built from the 63.0 snapshot, in a temporary data folder."""

    @classmethod
    def setUpClass(cls):
        import tempfile
        import fb631_case as FC
        cls.FC = FC
        cls.tmp = Path(tempfile.mkdtemp())
        cls.case = FC.make(cls.tmp)
        cls.r = FC.decide(cls.tmp)

    def test_guarded_decision_record(self):
        self.assertEqual(self.r.returncode, 0, self.r.stderr[-500:])
        d = json.loads((self.case / "decision" / "decision.json").read_text())
        self.assertEqual(d["protocol_decision"], "NO TRADE")
        self.assertEqual(d["comparison_cio_630"]["spec_decision"], "NO TRADE")
        self.assertTrue(d["integrity"]["guard"]["on"])
        h = hashlib.sha256((self.case / "decision" / "decision.json").read_bytes()).hexdigest()
        self.assertEqual((self.case / "decision" / "DECISION.sha256").read_text().split()[0], h)

    def test_audit_passes_and_reproduces(self):
        from tools.fb631 import audit as A
        a = A.audit_case(self.FC.CID)
        res = {c["n"]: c["result"] for c in a["checks"]}
        for n in ("A1", "A2", "A3", "A5", "A6", "A7"):
            self.assertEqual(res[n], "PASS", a["checks"])


@NEEDS_NP
class Adversarial(unittest.TestCase):
    """Phase 17: twenty attempts to break the boundaries. Each must be refused, detected or neutralised."""

    @classmethod
    def setUpClass(cls):
        import tempfile
        import fb631_case as FC
        cls.FC = FC
        cls.tmp = Path(tempfile.mkdtemp())
        cls.case = FC.make(cls.tmp)

    def fresh(self, name):
        import shutil
        import tempfile
        t = Path(tempfile.mkdtemp())
        shutil.copy(self.tmp / "protocol.json", t / "protocol.json")
        shutil.copytree(self.case, t / "cases" / self.FC.CID)
        return t, t / "cases" / self.FC.CID

    def finalize_raises(self, mutate):
        import shutil
        import tempfile
        from tools.fb631 import collect as CL, strategy as ST
        t = Path(tempfile.mkdtemp()) / "snap"
        shutil.copytree(self.case / "snapshot", t)
        (t / "MANIFEST.json").unlink()
        mutate(t)
        with self.assertRaises(SystemExit):
            CL.finalize_snapshot(t, "2025-09-30", ST.decision_time(date(2025, 9, 30)))

    # --- the snapshot boundary
    def test_01_future_price_row_is_refused(self):
        self.finalize_raises(lambda t: (t / "prices_SMR.csv").write_text((t / "prices_SMR.csv").read_text() + "2025-10-01,1,1,1,1,1,1\n"))

    def test_02_filing_after_the_cutoff_is_refused(self):
        def m(t):
            x = json.loads((t / "sec_filings.json").read_text())
            x["filings"].append({"acceptanceDateTime": "2025-09-30T20:31:00.000Z", "form": "8-K", "accessionNumber": "x"})
            (t / "sec_filings.json").write_text(json.dumps(x))
        self.finalize_raises(m)

    def test_03_sec_value_filed_after_the_day_is_refused(self):
        import gzip
        def m(t):
            cf = json.loads(gzip.open(t / "sec_companyfacts.json.gz", "rt").read())
            next(iter(next(iter(cf["facts"].values())).values()))["units"].setdefault("USD", []).append({"filed": "2025-10-01", "val": 1, "end": "2025-06-30"})
            with gzip.open(t / "sec_companyfacts.json.gz", "wt") as fh:
                json.dump(cf, fh)
        self.finalize_raises(m)

    def test_04_news_after_the_cutoff_is_refused(self):
        def m(t):
            x = json.loads((t / "news_archive.json").read_text())
            x["sec_8k"].append({"published_at": "2025-10-01T12:00:00Z"})
            (t / "news_archive.json").write_text(json.dumps(x))
        self.finalize_raises(m)

    def test_05_an_8k_accepted_after_the_cutoff_never_enters_the_news_archive(self):
        from tools.fb631 import newsarchive as NA
        fl = [{"form": "8-K", "acceptanceDateTime": "2025-09-30T20:29:00.000Z", "accessionNumber": "a-1", "items": "8.01"},
              {"form": "8-K", "acceptanceDateTime": "2025-09-30T20:31:00.000Z", "accessionNumber": "a-2", "items": "1.03"}]
        e = NA.sec_entries(fl, 1, "SMR", "now", TS - timedelta(days=90), TS)
        self.assertEqual([x["source_id"] for x in e], ["a-1"])

    # --- the decision process
    def test_06_tampered_snapshot_stops_the_decision(self):
        t, c = self.fresh("tamper")
        p = c / "snapshot" / "prices_SMR.csv"
        p.write_text(p.read_text().replace("\n2025-09-30,", "\n2025-09-30,9", 1))
        r = self.FC.decide(t)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("changed after freezing", r.stderr + r.stdout)

    def test_07_outcome_before_the_decision_breaks_the_seal(self):
        t, c = self.fresh("seal")
        (c / "outcome").mkdir()
        r = self.FC.decide(t)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("seal is broken", r.stdout)

    def test_08_a_frozen_decision_is_never_overwritten(self):
        t, c = self.fresh("twice")
        self.assertEqual(self.FC.decide(t).returncode, 0)
        r = self.FC.decide(t)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("refusing to overwrite", r.stdout)

    def test_09_guard_refuses_reading_outside_the_snapshot(self):
        import subprocess
        code = ("import sys; sys.path.insert(0, '.'); from pathlib import Path; from tools.fb631 import cohort as CO;"
                "CO.install_guard(CO.CASES / 'X');"
                "\ntry:\n    open('data/fb63/results/simulation.json').read(); print('READ')\nexcept PermissionError: print('REFUSED')")
        r = subprocess.run([sys.executable, "-c", code], cwd=HERE, capture_output=True, text=True)
        self.assertIn("REFUSED", r.stdout, r.stderr)

    def test_10_guard_refuses_writing_into_the_repository(self):
        import subprocess
        code = ("import sys; sys.path.insert(0, '.'); from tools.fb631 import cohort as CO; CO.install_guard(CO.CASES / 'X');"
                "\ntry:\n    open('state/fb631_leak.json', 'w').write('x'); print('WROTE')\nexcept PermissionError: print('REFUSED')")
        r = subprocess.run([sys.executable, "-c", code], cwd=HERE, capture_output=True, text=True)
        self.assertIn("REFUSED", r.stdout, r.stderr)
        self.assertFalse((HERE / "state" / "fb631_leak.json").exists())

    def test_11_tampered_protocol_is_detected(self):
        import importlib
        import os
        t, c = self.fresh("proto")
        P = json.loads((t / "protocol.json").read_text())
        P["selection"]["order"] = "best performers first"
        (t / "protocol.json").write_text(json.dumps(P))
        os.environ["FB631_DATA"] = str(t)
        from tools.fb631 import cohort as CO
        importlib.reload(CO)
        try:
            self.assertFalse(CO.check_protocol()["config_intact"])
        finally:
            os.environ.pop("FB631_DATA", None)
            importlib.reload(CO)

    def test_12_changed_decision_code_is_detected(self):
        import importlib
        import os
        t, c = self.fresh("code")
        P = json.loads((t / "protocol.json").read_text())
        P["code_sha256"]["tools/fb631/strategy.py"] = "0" * 64
        from tools.fb631 import cohort as CO
        body = {k: v for k, v in P.items() if k != "config_sha256"}
        P["config_sha256"] = hashlib.sha256(CO.canon(body).encode()).hexdigest()
        (t / "protocol.json").write_text(json.dumps(P))
        os.environ["FB631_DATA"] = str(t)
        importlib.reload(CO)
        try:
            chk = CO.check_protocol()
            self.assertFalse(chk["ok"])
            self.assertIn("tools/fb631/strategy.py", chk["decision_code_changed"])
        finally:
            os.environ.pop("FB631_DATA", None)
            importlib.reload(CO)

    def test_13_tampered_decision_blocks_the_outcome(self):
        import importlib
        import os
        t, c = self.fresh("dec")
        self.assertEqual(self.FC.decide(t).returncode, 0)
        p = c / "decision" / "decision.json"
        p.write_text(p.read_text().replace('"NO TRADE"', '"BUY CANDIDATE APPROVED FOR HISTORICAL SIMULATION"', 1))
        os.environ["FB631_DATA"] = str(t)
        from tools.fb631 import cohort as CO
        importlib.reload(CO)
        try:
            self.assertTrue(any("hash mismatch" in b for b in CO.verify_decisions()))
        finally:
            os.environ.pop("FB631_DATA", None)
            importlib.reload(CO)

    # --- the engines
    def test_14_no_validated_edge_means_no_buy_whatever_else_agrees(self):
        from tools.fb631 import strategy as ST
        C = synth_case()
        self.assertEqual(ST.decide("cio-631", C, quant=None)["final"], ST.APPROVED)          # the approach test assumes an edge
        r = ST.decide("cio-631", C, quant={"validated_edge": False, "verdict": "none"})
        self.assertEqual(r["final"], "NO TRADE")

    def test_15_a_high_severity_challenge_vetoes_an_approval(self):
        from tools.fb631 import strategy as ST
        from tools.fb63 import research as R
        C = synth_case()
        old = R.challenges
        R.challenges = lambda *a: old(*a) + [{"check": "test", "result": "FLAG", "severity": "HIGH", "detail": "", "resolution": ""}]
        try:
            r = ST.decide("cio-631", C, quant={"validated_edge": True, "verdict": "PASS"})
        finally:
            R.challenges = old
        self.assertEqual(r["final"], "ADDITIONAL EVIDENCE REQUIRED")

    def test_16_price_data_error_makes_the_risk_officer_reject(self):
        from tools.fb631 import strategy as ST
        C, L = nuscale_case()
        by = {r["date"]: r["close"] for r in C["rows"]}
        C["second"] = {"2024-10-15": 1.0, "2024-10-16": 1.10, "2025-01-24": 1.0, "2025-01-27": by["2025-01-27"] / by["2025-01-24"]}
        r = ST.decide("cio-631", C, quant={"validated_edge": True, "verdict": "PASS"})
        self.assertTrue(r["risk"]["decision"].startswith("REJECT"))
        self.assertIn("LIKELY DATA ERROR", " ".join(r["risk"]["data_report"]["series"][0]["issues"]))

    def test_17_a_decision_day_filing_made_after_the_decision_is_invisible_to_both_versions(self):
        from tools.fb631 import strategy as ST
        C = synth_case("2018-02-26")
        C2 = dict(C)
        C2["cf"] = json.loads(json.dumps(C["cf"]))
        late = {"start": "2017-01-01", "end": "2017-12-31", "val": -1e9, "accn": "LATE-1", "form": "10-K/A", "filed": "2018-02-26"}
        C2["cf"]["facts"]["us-gaap"]["NetIncomeLoss"]["units"]["USD"].append(late)        # filed that day, accepted 21:45 UTC (after 16:30 New York)
        for v in ("cio-630", "cio-631"):
            r = ST.decide(v, C2, quant=None)
            self.assertNotIn(-1e9, [y["net_income"] for y in r["fundamental_table"]["years"]], v)
            self.assertEqual(r["final"], ST.decide(v, C, quant=None)["final"], v)

    def test_18_unresolved_large_move_without_a_second_source_blocks_a_buy(self):
        from tools.fb631 import strategy as ST
        C, L = nuscale_case()
        r = ST.decide("cio-631", C, quant={"validated_edge": True, "verdict": "PASS"})
        self.assertTrue(any("UNRESOLVED" in i for i in r["risk"]["data_report"]["series"][0]["issues"]))
        self.assertNotEqual(r["final"], ST.APPROVED)

    # --- execution and outcome
    def test_19_execution_never_fills_better_than_the_rules(self):
        from tools.fb631 import audit as A
        fx = A.execution_fixture()
        self.assertTrue(fx["all_agree"])
        gap = [c for c in fx["cases"] if c["name"] == "gap through the stop"][0]["strategy_trade"]
        self.assertAlmostEqual(gap["exit_price"], 70.0 * 1.001 * 0.999, places=9)      # the gap open, not the stop
        cap = [c for c in fx["cases"] if c["name"].startswith("1%")][0]["strategy_trade"]
        self.assertEqual(cap["qty"], 15)

    def test_20_horizon_is_never_extended(self):
        from tools.fb631 import strategy as ST
        rows = [{"date": f"2026-0{m}-15", "open": 10.0, "high": 10.5, "low": 9.5, "close": 10.0 + m, "volume": 1e6} for m in range(1, 10)]
        t = ST.trade(rows, {"qty": 10, "stop": 5.0}, "2026-05-31", {})
        self.assertEqual(t["exit"], "2026-05-15")
        self.assertAlmostEqual(t["exit_price"], 15.0 * 0.999)



@NEEDS_NP
class Version6311(unittest.TestCase):
    """Owner's request of 6 Dec 2026: the open gaps closed without editing frozen code."""

    def test_zero_revenue_quarter_no_longer_crashes_the_fact_sheet(self):
        from tools.fb63 import research as R
        from tools.fb631 import v2 as V
        C, L = nuscale_case()
        cf = json.loads(json.dumps(C["cf"]))
        q = [v for v in cf["facts"]["us-gaap"]["Revenues"]["units"]["USD"] if v.get("form") == "10-Q"] if "Revenues" in cf["facts"]["us-gaap"] else []
        if not q:
            tag = next(t for t in ("RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues") if t in cf["facts"]["us-gaap"])
            q = [v for v in cf["facts"]["us-gaap"][tag]["units"]["USD"] if v.get("form") == "10-Q"]
        for v in q:
            v["val"] = 0
        with self.assertRaises(ZeroDivisionError):
            R.fact_sheet(cf)                                   # 63.0's code, unchanged: the crash the backtest met
        fs = V.fact_sheet_fixed()(cf)
        self.assertIsNone(fs["latest_quarter"]["operating_margin"])
        self.assertEqual(hashlib.sha256((HERE / "tools/fb63/research.py").read_bytes()).hexdigest(),
                         json.loads((HERE / "data/fb63/decision/decision.json").read_text())["integrity"]["engine_source_sha256"]["tools/fb63/research.py"])

    def test_order_risk_never_exceeds_500(self):
        import random
        from tools.fb631 import strategy as ST, v2 as V
        rnd = random.Random(631)
        with V.patched():
            worst = max((c - o["stop"]) * o["qty"] for c in (round(rnd.uniform(5, 3000), 2) for _ in range(5000))
                        for o in [ST.order_for("X", c, date(2025, 9, 30))])
        self.assertLessEqual(worst, 500.0 + 1e-9)
        self.assertIs(ST.order_for, V._ORIG["order_for"])       # the pinned function is restored

    def test_same_decision_as_cio_631_when_nothing_is_hit(self):
        from tools.fb631 import strategy as ST, v2 as V
        C, L = nuscale_case()
        a = V.decide(C, quant={"validated_edge": False, "verdict": "t"})
        b = ST.decide("cio-631", C, quant={"validated_edge": False, "verdict": "t"})
        self.assertEqual((a["version"], a["final"], a["stances"]), ("cio-631.1", b["final"], b["stances"]))

    def test_backtest_records_errors_and_runs_the_new_version(self):
        import gzip
        import tempfile
        import fb631_synth as W
        from tools.fb631 import backtest2 as BT, strategy as ST
        BT.yahoo_index = lambda s: {}
        BT.log = lambda *a: None
        L, SEC, B, U = W.world()
        old = ST.technical
        calls = {"n": 0}
        def flaky(sym, rows, at):
            calls["n"] += 1
            if calls["n"] == 3:
                raise ZeroDivisionError("float division by zero")
            return old(sym, rows, at)
        ST.technical = flaky
        try:
            out = Path(tempfile.mkdtemp())
            BT.run(L=L, SEC=SEC, B=B, out=out, universe=U, versions=["cio-631", "cio-631.1"])
        finally:
            ST.technical = old
        r = json.loads((out / "backtest.json").read_text())
        self.assertIn("cio-631.1", r["versions"])
        self.assertGreater(r["versions"]["cio-631.1"]["filled"], 10)
        self.assertEqual(len(r["errors"]), 1)
        dec = [json.loads(l) for l in gzip.open(out / "decisions.jsonl.gz", "rt")]
        self.assertEqual(sum(1 for d in dec if d["final"] == "ERROR"), 1)

    def test_history_backfill_scales_and_checks_the_second_source(self):
        import numpy as np
        import fb631_synth as W
        from tools.fb631 import backtest2 as BT
        from tools.fb63 import fetch as FX
        BT.log = lambda *a: None
        L, SEC, B, U = W.world()
        D = B["dates"]
        cut = D.index(next(x for x in D if x >= "2016-01-04"))
        full = {k: B[k].copy() for k in ("c", "o", "h", "l", "v", "all")}
        for k in ("c", "o", "h", "l", "v", "all", "raw"):
            B[k][:, :cut] = np.nan                            # the provider's history starts 4 Jan 2016
        def fake_yahoo(sym, start, end):
            j = {"AAA": 0, "BBB": 1, "SPY": 2}[sym]
            k = 1.0 if sym != "BBB" else 1.0
            rows = [{"date": D[i], "open": full["o"][j, i] / 3, "high": full["h"][j, i] / 3, "low": full["l"][j, i] / 3,
                     "close": full["c"][j, i] / 3 * (1.03 ** (i % 2) if sym == "BBB" else k), "volume": 1e6} for i in range(len(D)) if D[i] <= end.isoformat()]
            return {"rows": rows, "dividends": [], "splits": []}
        old = FX.yahoo
        FX.yahoo = fake_yahoo
        try:
            rep = BT.extend_history(B, ["AAA", "BBB"])
        finally:
            FX.yahoo = old
        self.assertEqual(rep["filled"], 2)                   # AAA and SPY (the same series at a third of the price)
        self.assertEqual(rep["disagree"], ["BBB"])           # BBB's daily returns differ: not used
        self.assertAlmostEqual(B["c"][0, cut - 10], full["c"][0, cut - 10], places=6)
        self.assertTrue(np.isnan(B["c"][1, cut - 10]))


if __name__ == "__main__":
    unittest.main()
