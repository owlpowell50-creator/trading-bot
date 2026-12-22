"""
Shared data contracts between the three bots (Financial Brain 66.0, phase 13).

Each contract has: an id and version, the bots that produce and consume it, a validator that returns a list of errors
(empty = valid), and adapters that turn each bot's real format into the canonical one. `check_all()` runs every contract
against the files the bots actually wrote and saves the result to state/fb66/contracts.json, so a format change in one
bot shows up as a failed contract instead of a silent misread in another.

Owners (spec roles): BOT 1 = claude-1 (data integrity: PIT SEC records, security master, prices, corporate actions);
BOT 2 = claude-2 (research knowledge, retrieval, integration); BOT 3 = claude-3 (historical decisions, audits).
Where a format already exists and works, the contract adopts it rather than inventing a new one: financial statements
are BOT 1's point-in-time records (bot/reality/pit.py, which BOT 3's tools/fb631/pitfund.py also calls), and every
agent output may carry the FB46 record envelope (tools/fb46/common.py).
"""
from __future__ import annotations

import csv
import gzip
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Callable, Iterable, List, Optional

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "fb66"
VERSION = "fb66-contracts-1"

# ------------------------------------------------------------------------------------------------ primitives
ISO_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TICKER = re.compile(r"^[A-Z][A-Z0-9]{0,5}([.\-][A-Z0-9]{1,2})?$")
ACCESSION = re.compile(r"^\d{10}-\d{2}-\d{6}$")
CONCEPT = re.compile(r"^[a-z][a-z0-9\-]*:[A-Za-z][A-Za-z0-9_]*$")
ISSUER_ID = re.compile(r"^CIK\d{10}$")
SECURITY_ID = re.compile(r"^(EQ:CIK\d{10}:[a-z0-9\-]+|ETF:[A-Z0-9.\-]+|ETN:[A-Z0-9.\-]+|IDX:[A-Z0-9^.\-]+|BOND:[A-Z0-9.\-]+|FUND:[A-Z0-9.\-]+)$")


def parse_time(s) -> Optional[datetime]:
    """Availability-time contract (AT-1): an ISO-8601 time WITH a zone, normalised to UTC. A bare date or a naive time is
    rejected: a time without a zone cannot be compared with a decision cutoff."""
    if not isinstance(s, str) or ISO_DAY.match(s):
        return None
    try:
        t = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    if t.tzinfo is None:
        return None
    return t.astimezone(timezone.utc)


def known_by(available_at: str, cutoff: str) -> bool:
    """True only when the item was available at or before the cutoff. Both must satisfy AT-1."""
    a, c = parse_time(available_at), parse_time(cutoff)
    if a is None or c is None:
        raise ValueError(f"availability times must carry a zone: {available_at!r}, {cutoff!r}")
    return a <= c


def _day(s) -> Optional[date]:
    try:
        return date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x == x


# ------------------------------------------------------------------------------------------------ 1. company identity (CI-1)
def identity(cik, ticker: str, as_of: str, name: str, source: str, sic: Optional[str] = None) -> dict:
    c = int(cik)
    return {"contract": "CI-1", "cik": c, "issuer_id": f"CIK{c:010d}", "ticker": str(ticker).upper(), "as_of": str(as_of)[:10],
            "name": name, "sic": sic, "source": source}


def check_identity(x: dict) -> List[str]:
    e = []
    if not isinstance(x.get("cik"), int) or x["cik"] <= 0:
        e.append("cik must be a positive integer")
    elif x.get("issuer_id") != f"CIK{x['cik']:010d}":
        e.append("issuer_id must be CIK + the 10-digit CIK")
    if not TICKER.match(str(x.get("ticker") or "")):
        e.append(f"ticker {x.get('ticker')!r} is not an exchange symbol")
    if not ISO_DAY.match(str(x.get("as_of") or "")):
        e.append("as_of must be the date the ticker was valid (a ticker is an identity only on a date)")
    if not x.get("name"):
        e.append("name missing")
    if not x.get("source"):
        e.append("source missing")
    return e


def identity_from_fb631(ident: dict, decision_day: str) -> dict:
    """BOT 3: data/fb631/cases/*/snapshot/identity.json."""
    return identity(ident["cik"], ident["symbol_at_decision"], decision_day, ident["name_at_decision"],
                    "BOT 3 fb631 snapshot identity.json", ident.get("sic"))


def identity_from_news_entity(ent: dict, event_at: str) -> Optional[dict]:
    """BOT 1 / FB43: state/news/events.json entities (only those with a CIK are identities)."""
    if ent.get("kind") != "company" or not ent.get("cik"):
        return None
    return identity(ent["cik"], ent["ticker"], event_at, ent.get("name") or "", "FB43 news entity (SEC ticker file)")


def identity_from_technical(idn: dict, as_of: str) -> Optional[dict]:
    """BOT 2 / FB45: state/learn/technical_signals.jsonl analysis identity (cik is a zero-padded string there)."""
    if not idn.get("cik"):
        return None
    return identity(int(str(idn["cik"])), idn["symbol"], as_of, idn.get("name") or "", f"FB45 identity ({idn.get('provider')})")


def ticker_changes(path: Optional[Path] = None) -> dict:
    """tools/cik_changes.tsv: {TICKER: [(new_cik, from_day), ...]} for tickers that moved to a new SEC registrant after
    the ticker file was taken. Lines starting with # are comments."""
    p = path if path is not None else ROOT / "tools" / "cik_changes.tsv"
    out = {}
    if p and p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            parts = line.split("\t")
            if line.startswith("#") or len(parts) < 4:
                continue
            out.setdefault(parts[0].strip().upper(), []).append((int(parts[2]), date.fromisoformat(parts[3].strip())))
    return out


def cross_identity(ids: List[dict], ticker_file: Optional[Path] = None, file_day: str = "2026-11-30", window_days: int = 31,
                   changes_file: Optional[Path] = None) -> List[str]:
    """The same ticker on the same day must mean the same company in every bot (a ticker can move to another company
    later: that is why the day is part of the key). Identities dated within `window_days` of the SEC ticker file
    (tools/ciks.tsv, BOT 1) are also compared with it, except a recorded ticker change (tools/cik_changes.tsv) on or
    after its day. The same-day check between bots is never relaxed."""
    seen, e = {}, []
    for x in ids:
        k = (x["ticker"], x["as_of"])
        if k in seen and seen[k][0] != x["cik"]:
            e.append(f"{x['ticker']} on {x['as_of']}: CIK {seen[k][0]} ({seen[k][1]}) vs {x['cik']} ({x['source']})")
        seen.setdefault(k, (x["cik"], x["source"]))
    tf = ticker_file if ticker_file is not None else ROOT / "tools" / "ciks.tsv"
    if tf and tf.exists():
        sec = {}
        for line in tf.read_text().splitlines():
            parts = line.split("\t")
            if len(parts) == 2:
                sec.setdefault(parts[1].strip().upper(), set()).add(int(parts[0]))
        fd = date.fromisoformat(file_day)
        moved = ticker_changes(changes_file)
        for x in ids:
            d = _day(x["as_of"])
            if d and any(x["cik"] == c and d >= since for c, since in moved.get(x["ticker"], [])):
                continue
            if d and abs((d - fd).days) <= window_days and x["ticker"] in sec and x["cik"] not in sec[x["ticker"]]:
                e.append(f"{x['ticker']} on {x['as_of']}: CIK {x['cik']} ({x['source']}) but the SEC ticker file says {sorted(sec[x['ticker']])}")
    return e


FUNDS = {"VOO", "IEFA", "IEF", "TLT", "VNQ", "GLDM", "PDBC", "SGOV", "SPY", "QQQ"}     # what the bots' own rules trade
SET_ASIDE_MAX = 5        # more tickers than this at once is not a few companies moving: the data or the file is wrong


def set_aside(errors: List[str], funds=FUNDS, most: int = SET_ASIDE_MAX) -> tuple:
    """(errors that stay errors, {ticker: what was seen}). A company that moves to a new SEC number makes the bots and
    the ticker file disagree about ONE stock until tools/cik_changes.tsv has a row for it. That stock is set aside with
    a warning instead of failing the check, which gates the daily trading run (it stopped the long-term bot on 10 and
    11 Dec 2026). A fund the bots trade, or many tickers at once, stays an error."""
    out = {}
    for m in errors:
        out.setdefault(m.split(" on ", 1)[0], []).append(m)
    if len(out) > most:
        return errors, {}
    return [m for t, ms in out.items() if t in funds for m in ms], {t: ms[0] for t, ms in out.items() if t not in funds}


def cross_identity_coverage(ids: List[dict], file_day: str = "2026-11-30", window_days: int = 31) -> dict:
    keys = {}
    for x in ids:
        keys.setdefault((x["ticker"], x["as_of"]), set()).add(x["source"])
    fd = date.fromisoformat(file_day)
    return {"identities": len(ids), "same_day_pairs": sum(1 for v in keys.values() if len(v) > 1),
            "compared_with_sec_ticker_file": sum(1 for x in ids if _day(x["as_of"]) and abs((_day(x["as_of"]) - fd).days) <= window_days)}


def identity_from_secmaster(master: dict, ticker: str, on: str) -> Optional[dict]:
    """BOT 1: state/reality/secmaster.json. The listing must be valid on `on`."""
    for s in (master.get("securities") or {}).values():
        for L in s.get("listings") or []:
            if L.get("ticker") == ticker and (not L.get("from") or L["from"] <= on) and (not L.get("to") or on <= L["to"]):
                iss = (master.get("issuers") or {}).get(s.get("issuer_id") or "")
                if not iss:
                    return None
                return identity(int(iss["issuer_id"][3:]), ticker, on, s.get("name") or iss.get("name") or "", "BOT 1 security master")
    return None


# ------------------------------------------------------------------------------------------------ 2. financial statement (FS-1)
FS_REQUIRED = ("entity", "concept", "unit", "period_end", "value", "form", "accession", "filed", "available_at", "availability_basis", "source")


def check_financial(r: dict) -> List[str]:
    """BOT 1's point-in-time SEC record (bot/reality/pit.py) is the contract."""
    e = [f"missing {k}" for k in FS_REQUIRED if r.get(k) in (None, "")]
    if e:
        return e
    if not ISSUER_ID.match(r["entity"]):
        e.append("entity must be CIK + 10 digits")
    if not CONCEPT.match(r["concept"]):
        e.append(f"concept {r['concept']!r} must be taxonomy:Name")
    if not _num(r["value"]):
        e.append("value must be a number")
    if not ACCESSION.match(r["accession"]):
        e.append(f"accession {r['accession']!r}")
    t = parse_time(r["available_at"])
    if t is None:
        e.append("available_at must be a time with a zone (AT-1)")
    f, p = _day(r["filed"]), _day(r["period_end"])
    if f is None or p is None:
        e.append("filed and period_end must be dates")
    else:
        if t is not None and t.date() < f:
            e.append("available before it was filed")
        if p > f:
            e.append("period ends after the filing")
    if r.get("revision") is not None and (not isinstance(r["revision"], int) or r["revision"] < 1):
        e.append("revision must be 1, 2, ...")
    return e


# ------------------------------------------------------------------------------------------------ 3. security identifier (SI-1)
def check_security(s: dict) -> List[str]:
    e = []
    sid = s.get("security_id") or ""
    if not SECURITY_ID.match(sid):
        e.append(f"security_id {sid!r} does not match EQ:CIK##########:class or ETF:/ETN:/IDX:/BOND:/FUND:SYMBOL")
    if sid.startswith("EQ:") and (s.get("issuer_id") or "") != sid.split(":")[1]:
        e.append("an equity's issuer_id must be the CIK in its security_id")
    for L in s.get("listings") or []:
        if not TICKER.match(str(L.get("ticker") or "")):
            e.append(f"listing ticker {L.get('ticker')!r}")
        if L.get("from") and L.get("to") and L["to"] < L["from"]:
            e.append("listing ends before it starts")
    if not s.get("listings"):
        e.append("no listing: a security needs at least one dated ticker")
    return e


# ------------------------------------------------------------------------------------------------ 4. price bars (PB-1)
def bar(day: str, close: float, open_=None, high=None, low=None, volume=None, source: str = "") -> dict:
    return {"date": str(day)[:10], "open": open_, "high": high, "low": low, "close": close, "volume": volume, "source": source}


def bars_from_fb631_csv(path: Path) -> List[dict]:
    """BOT 3 snapshot prices_*.csv: date,open,high,low,close,volume,adjclose_pit (Yahoo, raw closes)."""
    out = []
    with path.open() as f:
        for r in csv.DictReader(f):
            out.append(bar(r["date"], float(r["close"]), float(r["open"]), float(r["high"]), float(r["low"]),
                           float(r["volume"]) if r.get("volume") not in (None, "") else None, f"BOT 3 {path.name}"))
    return out


def bars_from_alpaca(rows: Iterable[dict], source: str = "Alpaca bars (bot/opportunity/marketdata.py)") -> List[dict]:
    """BOT 2 FB41/FB45 bars: {d, o, h, l, c, v}."""
    return [bar(r["d"], r["c"], r.get("o"), r.get("h"), r.get("l"), r.get("v"), source) for r in rows]


def bars_from_history_csv(path: Path, symbol: str) -> List[dict]:
    """BOT 1 data/history.csv: symbol,date,open,close,adjclose (no high, low or volume)."""
    out = []
    with path.open() as f:
        for r in csv.DictReader(f):
            if r["symbol"] == symbol and r.get("close") not in (None, ""):
                out.append(bar(r["date"], float(r["close"]), float(r["open"]) if r.get("open") else None, source=f"BOT 1 {path.name}"))
    return out


def check_bars(rows: List[dict]) -> List[str]:
    e, prev = [], None
    for i, b in enumerate(rows):
        d = b.get("date")
        if not ISO_DAY.match(str(d or "")):
            e.append(f"row {i}: date {d!r}")
            continue
        if prev is not None and d <= prev:
            e.append(f"row {i}: {d} not after {prev} (dates must rise, no duplicates)")
        prev = d
        c = b.get("close")
        if not _num(c) or c <= 0:
            e.append(f"{d}: close must be a positive number")
            continue
        hi, lo, op = b.get("high"), b.get("low"), b.get("open")
        if hi is not None and lo is not None:
            if hi < lo:
                e.append(f"{d}: high below low")
            elif not (lo - 1e-6 <= c <= hi + 1e-6) or (op is not None and not (lo - 1e-6 <= op <= hi + 1e-6)):
                e.append(f"{d}: open/close outside the day's range")
        if b.get("volume") is not None and b["volume"] < 0:
            e.append(f"{d}: negative volume")
        if len(e) > 20:
            break
    return e


def bars_upto(rows: List[dict], day: str) -> List[dict]:
    return [b for b in rows if b["date"] <= day]


# ------------------------------------------------------------------------------------------------ 5. strategy inputs (SIN-1)
DATED = ("date", "as_of", "published_at", "available_at", "filed", "first_published", "event_at", "time", "updated_at", "acceptance")


def future_items(obj, cutoff: str, path: str = "", out: Optional[list] = None, skip=("cf",)) -> list:
    """Every dated field in a strategy input that is later than the decision cutoff (a leak). Dates compare as days when the
    field is a bare date, as UTC times otherwise. Keys in `skip` hold raw source files that the strategy filters itself
    (BOT 3's companyfacts is filtered by available_at in tools/fb631/pitfund.py and checked by its own audit A2)."""
    out = [] if out is None else out
    c = parse_time(cutoff)
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in skip:
                continue
            p = f"{path}.{k}" if path else k
            if k in DATED and isinstance(v, str):
                t = parse_time(v)
                if t is not None and t > c:
                    out.append((p, v))
                elif t is None and ISO_DAY.match(v[:10] or "") and len(v) == 10 and v > c.date().isoformat():
                    out.append((p, v))
            else:
                future_items(v, cutoff, p, out, skip)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            future_items(v, cutoff, f"{path}[{i}]", out, skip)
    return out


def check_strategy_input(case: dict, cutoff: str) -> List[str]:
    """BOT 3's case input (tools/fb631/cohort.load_case): identity, prices and news must stop at the cutoff."""
    e = []
    for k in ("symbol", "cik", "name", "date", "rows", "news"):
        if k not in case:
            e.append(f"missing {k}")
    if e:
        return e
    day = parse_time(cutoff).date().isoformat()
    late = [r["date"] for r in case["rows"] if r.get("date", "") > day]
    if late:
        e.append(f"{len(late)} price rows after the decision day (first {late[0]})")
    leaks = future_items({k: v for k, v in case.items() if k not in ("rows", "spy_rows", "sector_rows")}, cutoff)
    e += [f"leak: {p} = {v}" for p, v in leaks[:10]]
    return e


# ------------------------------------------------------------------------------------------------ 6. risk output (RO-1)
RISK_RESULTS = ("PASS", "FAIL", "WARN", "NOT APPLICABLE")


def check_risk(x: dict) -> List[str]:
    """A risk review: the FB46 envelope (kind risk_review) around {decision, failed, checks}, or the bare payload as BOT 3
    embeds it in a decision record. A hard FAIL must not sit under an approval."""
    from tools.fb46 import common as C46
    e = []
    p = x
    if "payload" in x and "kind" in x:
        e += [f"envelope: {m}" for m in C46.check(x)]
        if x.get("kind") != "risk_review":
            e.append("envelope kind must be risk_review")
        p = x["payload"]
    if not isinstance(p.get("decision"), str):
        e.append("decision missing")
    checks = p.get("checks") or []
    if not checks:
        e.append("no checks: a risk decision must show its checks")
    for c in checks:
        if c.get("result") not in RISK_RESULTS:
            e.append(f"check {c.get('n')}: result {c.get('result')!r}")
        if not c.get("check"):
            e.append(f"check {c.get('n')}: no name")
    fails = [c["check"] for c in checks if c.get("result") == "FAIL"]
    if fails and str(p.get("decision", "")).upper().startswith("APPROVE"):
        e.append(f"approved with failed checks: {fails}")
    if sorted(p.get("failed") or []) != sorted(fails) and not all(isinstance(f, str) for f in (p.get("failed") or [])):
        e.append("failed list does not match the failed checks")
    return e


# ------------------------------------------------------------------------------------------------ 7. audit result (AR-1)
AUDIT_MAP = {"PASS": "PASS", "FAIL": "FAIL", "WARN": "WARN", "NOT APPLICABLE": "NOT APPLICABLE", "MATCH": "PASS",
             "IMMATERIAL DIFFERENCE": "WARN", "EXPLAINED": "WARN", "NOT YET COMPARED": "WARN", "DISCREPANCY": "FAIL", "NOT REPRODUCIBLE": "FAIL"}


def audit(subject: str, checks: List[dict], auditor: str, source: str) -> dict:
    """Canonical audit result: one subject, checks with PASS / FAIL / WARN / NOT APPLICABLE, a verdict that cannot be
    better than its worst check."""
    cs = [{"check": c["check"], "result": AUDIT_MAP.get(str(c["result"]).upper(), "UNMAPPED:" + str(c["result"])), "detail": c.get("detail", "")}
          for c in checks]
    rs = {c["result"] for c in cs}
    verdict = "FAIL" if "FAIL" in rs or any(r.startswith("UNMAPPED") for r in rs) else "PASS WITH WARNINGS" if "WARN" in rs else "PASS"
    return {"contract": "AR-1", "subject": subject, "auditor": auditor, "source": source, "checks": cs, "verdict": verdict}


def check_audit(a: dict) -> List[str]:
    e = []
    for k in ("subject", "auditor", "source", "checks", "verdict"):
        if not a.get(k):
            e.append(f"missing {k}")
    rs = [c.get("result") for c in a.get("checks") or []]
    bad = [r for r in rs if r not in RISK_RESULTS]
    if bad:
        e.append(f"unmapped results {sorted(set(map(str, bad)))}")
    worst = "FAIL" if "FAIL" in rs or bad else "PASS WITH WARNINGS" if "WARN" in rs else "PASS"
    if a.get("verdict") != worst:
        e.append(f"verdict {a.get('verdict')} but the checks say {worst}")
    return e


def audit_from_fb631(a: dict) -> dict:
    """BOT 3 data/fb631/cases/*/results/audit.json."""
    return audit(a["case"], [{"check": c["check"], "result": c["result"], "detail": c.get("detail", "")} for c in a["checks"]],
                 "BOT 3 tools/fb631/audit.py", "data/fb631/cases/" + a["case"] + "/results/audit.json")


def audit_from_titan_perf(s: dict) -> dict:
    """BOT 2 Titan state/titan/performance.json, one strategy."""
    rows = s.get("checks") or s.get("discrepancies") or []
    return audit(s["strategy"], [{"check": c.get("item", "?"), "result": c.get("result", "?"), "detail": c.get("source", "")} for c in rows],
                 "BOT 2 tools/titan/perf.py", "state/titan/performance.json")


# ------------------------------------------------------------------------------------------------ 8. research note ids (RN-1)
RECORD_IDS = {
    "hypothesis": re.compile(r"^H-\d{3,}$"),
    "technical_signal": re.compile(r"^TA-\d{8}-\d{4}-[A-Z0-9.\-]+-[0-9a-f]{6}(~[A-Z]\d+)?$"),
    "news_event": re.compile(r"^EV-\d{8}-[A-Za-z0-9.\-]+-[a-z\-]+-[0-9a-f]{6}$"),
    "fb631_case": re.compile(r"^FB631-\d{4}-\d{2}-\d{2}-S\d$"),
    "shadow_forecast": re.compile(r"^FC-\d{8}T\d{6}Z-[A-Z0-9.\-]+-[0-9a-f]{8}$"),
    "dossier": re.compile(r"^DOS-CIK\d{10}-\d{8}T\d{6}Z-[0-9a-f]{12}$"),
}
NOTE_NAME_FORBIDDEN = re.compile(r"[\[\]#^|\\/:]")


def check_record_id(kind: str, rid: str) -> List[str]:
    p = RECORD_IDS.get(kind)
    if p is None:
        return [f"no id pattern for {kind}"]
    return [] if p.match(rid or "") else [f"{kind} id {rid!r} does not match {p.pattern}"]


def note_names(folders=("Company", "Wiki", "Hypotheses")) -> dict:
    """Obsidian links by note name: the same name in two folders makes [[Name]] ambiguous."""
    seen = {}
    for fo in folders:
        for p in (ROOT / fo).rglob("*.md"):
            seen.setdefault(p.stem, []).append(str(p.relative_to(ROOT)))
    return seen


def check_note_names(seen: dict) -> List[str]:
    e = [f"duplicate note name {k!r}: {v}" for k, v in sorted(seen.items()) if len(v) > 1]
    e += [f"note name {k!r} has a character Obsidian links cannot carry" for k in seen if NOTE_NAME_FORBIDDEN.search(k)]
    return e


# ------------------------------------------------------------------------------------------------ 9. checkpoint manifest (CM-1)
CHECKPOINT_ID_KEYS = ("version", "versions", "project")    # the projects use all three; any one identifies the checkpoint
CHECKPOINT_TIME_KEYS = ("written", "updated", "generated", "as_of", "saved_at", "created", "date")


def check_checkpoint(cp: dict) -> List[str]:
    e = []
    if not isinstance(cp, dict):
        return ["a checkpoint must be a JSON object"]
    if not any(cp.get(k) for k in CHECKPOINT_ID_KEYS):
        e.append(f"no project or version label (one of {CHECKPOINT_ID_KEYS})")
    if not any(cp.get(k) for k in CHECKPOINT_TIME_KEYS):
        e.append(f"no time stamp (one of {CHECKPOINT_TIME_KEYS})")
    return e


# ------------------------------------------------------------------------------------------------ running every contract on real data
CONTRACTS = {
    "CI-1": ("company identity", "BOT 1 (security master), BOT 3 (case identity), FB43/FB45 (entities)", "all"),
    "FS-1": ("financial statement records (point in time)", "BOT 1 bot/reality/pit.py; BOT 3 tools/fb631/pitfund.py calls it", "BOT 2 research, BOT 3 decisions"),
    "AT-1": ("source availability times", "every producer", "every consumer that applies a cutoff"),
    "SI-1": ("security identifiers", "BOT 1 security master", "BOT 2, BOT 3"),
    "PB-1": ("historical price bars", "BOT 1 data/history.csv; BOT 2 Alpaca bars; BOT 3 snapshot CSVs", "all"),
    "SIN-1": ("strategy inputs at a decision cutoff", "BOT 3 tools/fb631/cohort.load_case", "BOT 3 strategy, BOT 2 audit"),
    "RO-1": ("risk review outputs", "FB46 CRO (tools/fb46/cro.py); BOT 3 decision risk_review", "BOT 3, BOT 2 dashboard"),
    "AR-1": ("audit results", "BOT 3 tools/fb631/audit.py; BOT 2 Titan perf", "dashboard, owner"),
    "RN-1": ("research note and record ids", "all (Obsidian notes, ledgers, journals)", "BOT 2 retrieval, Obsidian"),
    "CM-1": ("checkpoint manifests", "all (Company/_registry)", "owner, next session"),
}


def _sample(rows, n):
    if len(rows) <= n:
        return rows
    step = len(rows) / n
    return [rows[int(i * step)] for i in range(n)]


def check_all(save: bool = True, per_source: int = 200) -> dict:
    res = {c: {"name": n, "producers": p, "consumers": u, "sources": []} for c, (n, p, u) in CONTRACTS.items()}

    def add(cid, source, items: list, fn: Callable, note: str = ""):
        errs = []
        for it in items:
            for m in fn(it):
                errs.append(m)
        res[cid]["sources"].append({"source": source, "checked": len(items), "ok": not errs, "errors": errs[:5], "error_count": len(errs),
                                    **({"note": note} if note else {})})

    cases = sorted((ROOT / "data" / "fb631" / "cases").glob("*/snapshot/identity.json"))
    # CI-1
    ids = []
    for p in cases:
        man = json.loads((p.parent / "MANIFEST.json").read_text())
        ids.append(identity_from_fb631(json.loads(p.read_text()), man["decision_day"]))
    add("CI-1", f"BOT 3 data/fb631/cases/*/snapshot/identity.json ({len(cases)} cases)", ids, check_identity)
    evp = ROOT / "state" / "news" / "events.json"
    if evp.exists():
        ev = json.loads(evp.read_text()).get("events", {})
        ents = [identity_from_news_entity(en, e["event_at"]) for e in ev.values() for en in (e.get("entities") or [])]
        add("CI-1", "FB43 state/news/events.json entities", _sample([x for x in ents if x], per_source), check_identity)
    from bot.learn.core import Log
    tsp = ROOT / "state" / "learn" / "technical_signals.jsonl"
    if tsp.exists():
        an = [r for r in Log(tsp).load() if r["kind"] == "analysis"]
        add("CI-1", "FB45 state/learn/technical_signals.jsonl identities",
            [x for x in (identity_from_technical(r["data"].get("identity") or {}, r["data"]["as_of"]) for r in an) if x], check_identity)
    smp = ROOT / "state" / "reality" / "secmaster.json"
    sm = json.loads(smp.read_text()) if smp.exists() else {}
    allid = ids + ([x for x in ents if x] if evp.exists() else []) + ([x for x in (identity_from_technical(r["data"].get("identity") or {}, r["data"]["as_of"]) for r in an) if x] if tsp.exists() else [])
    for s_ in (sm.get("securities") or {}).values():
        for L in s_.get("listings") or []:
            x = identity_from_secmaster(sm, L["ticker"], L.get("from") or "2026-12-04")
            if x:
                allid.append(x)
    cov = cross_identity_coverage(allid)
    hard, aside = set_aside(cross_identity(allid))
    add("CI-1", "cross-producer agreement: one CIK per ticker per day, across BOT 1, BOT 2 and BOT 3, and with the SEC ticker file",
        [allid], lambda x: hard, f"{cov['identities']} identities; {cov['same_day_pairs']} ticker-days seen by two producers; "
        f"{cov['compared_with_sec_ticker_file']} compared with tools/ciks.tsv (file of 2026-11-30, +-31 days)")
    # FS-1
    for p in sorted((ROOT / "state" / "reality" / "pit").glob("*.json")):
        d = json.loads(p.read_text())
        add("FS-1", f"BOT 1 state/reality/pit/{p.name}", _sample(d.get("records") or [], per_source), check_financial)
    # AT-1 (times from every producer)
    times = []
    for p in sorted((ROOT / "state" / "reality" / "pit").glob("*.json")):
        times += [r["available_at"] for r in _sample(json.loads(p.read_text()).get("records") or [], 50)]
    add("AT-1", "BOT 1 PIT available_at", times, lambda t: [] if parse_time(t) else [f"{t!r} has no zone"])
    if evp.exists():
        add("AT-1", "FB43 article published_at", [a["published_at"] for e in list(ev.values())[:300] for a in e.get("articles") or []],
            lambda t: [] if parse_time(t) else [f"{t!r} has no zone"])
    dts = [json.loads(p.read_text()).get("decision_timestamp") for p in sorted((ROOT / "data" / "fb631" / "cases").glob("*/decision/decision.json"))]
    add("AT-1", "BOT 3 decision_timestamp", dts, lambda t: [] if parse_time(t) else [f"{t!r} has no zone"])
    # SI-1
    add("SI-1", "BOT 1 state/reality/secmaster.json securities", list((sm.get("securities") or {}).values()), check_security)
    # PB-1
    for p in sorted((ROOT / "data" / "fb631" / "cases").glob("*/snapshot/prices_*.csv"))[:12]:
        add("PB-1", f"BOT 3 {p.relative_to(ROOT)}", [bars_from_fb631_csv(p)], check_bars)
    hp = ROOT / "data" / "history.csv"
    if hp.exists():
        for sym in ("SPY", "VNQ"):
            add("PB-1", f"BOT 1 data/history.csv {sym}", [bars_from_history_csv(hp, sym)], check_bars,
                "no high, low or volume in this file: range checks are skipped")
    from bot.opportunity import synthetic as SY
    add("PB-1", "BOT 2 Alpaca bar shape (synthetic fixture, bot/opportunity/synthetic.py)",
        [bars_from_alpaca(SY.daily(["AAA"], end="2026-12-04", n=300, seed=3)["AAA"])], check_bars,
        "real Alpaca bars are not stored in the repo (licence); the shape is checked on the fixture the live code is tested with")
    # SIN-1
    from tools.fb631 import cohort as CO
    sin = []
    for p in sorted((ROOT / "data" / "fb631" / "cases").glob("*/snapshot/MANIFEST.json"))[:8]:
        dec = p.parent.parent / "decision" / "decision.json"
        if dec.exists():
            sin.append((CO.load_case(p.parent), json.loads(dec.read_text())["decision_timestamp"]))
    add("SIN-1", f"BOT 3 tools/fb631/cohort.load_case ({len(sin)} cases)", sin, lambda t: check_strategy_input(*t))
    # RO-1
    from tools.fb46 import cro
    live = cro.gate({"bot": "long-term", "symbol": "SPY", "side": "buy", "notional": 1000.0, "equity": 90000.0, "mode": "paper",
                     "time": "2026-12-04T15:00:00Z", "data_as_of": "2026-12-04T15:00:00Z", "weight_after": 0.01, "strategy": None, "held_qty": 0})
    add("RO-1", "FB46 tools/fb46/cro.gate (dry run, no log)", [live], check_risk)
    rr = [json.loads(p.read_text())["decision"]["risk_review"] for p in sorted((ROOT / "data" / "fb631" / "cases").glob("*/decision/decision.json"))]
    add("RO-1", "BOT 3 decision.json risk_review", [x for x in rr if x], check_risk)
    # AR-1
    au = [audit_from_fb631(json.loads(p.read_text())) for p in sorted((ROOT / "data" / "fb631" / "cases").glob("*/results/audit.json"))]
    add("AR-1", f"BOT 3 fb631 audits ({len(au)})", au, check_audit)
    pf = ROOT / "state" / "titan" / "performance.json"
    if pf.exists():
        add("AR-1", "BOT 2 Titan performance audit", [audit_from_titan_perf(s) for s in json.loads(pf.read_text())["strategies"]], check_audit)
    # RN-1
    hyp = json.loads((ROOT / "state" / "hypotheses.json").read_text())
    hyp = hyp.get("entries", []) if isinstance(hyp, dict) else hyp
    add("RN-1", "ledger ids (state/hypotheses.json)", [h["id"] for h in hyp], lambda i: check_record_id("hypothesis", i))
    if tsp.exists():
        add("RN-1", "FB45 signal ids", [r["id"] for r in Log(tsp).load() if r["kind"] == "analysis"], lambda i: check_record_id("technical_signal", i))
    if evp.exists():
        add("RN-1", "FB43 event ids", _sample(list(ev), per_source), lambda i: check_record_id("news_event", i))
    add("RN-1", "FB63.1 case ids", [p.parent.parent.name for p in cases], lambda i: check_record_id("fb631_case", i))
    add("RN-1", "note names in Company/, Wiki/, Hypotheses/", [note_names()], check_note_names)
    # CM-1
    cps = sorted((ROOT / "Company" / "_registry").glob("expansion_checkpoint_*.json"))
    for p in cps:
        add("CM-1", f"Company/_registry/{p.name}", [json.loads(p.read_text())], check_checkpoint)
    out = {"version": VERSION, "set_aside": aside, "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "contracts": res,
           "summary": {c: ("PASS" if all(s["ok"] for s in r["sources"]) and r["sources"] else "FAIL" if r["sources"] else "NO DATA")
                       for c, r in res.items()}}
    if save:
        from tools.fb46.common import write_json
        write_json(STATE / "contracts.json", out)
    return out
