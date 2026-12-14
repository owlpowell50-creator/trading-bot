"""EDGAR access for the merger-arbitrage dataset. Runs in GitHub Actions (sec.gov is not reachable from the chat
workspace). Public US government data, read only, paced under SEC's fair-access limit (8 requests a second, a declared
User-Agent from the SEC_USER_AGENT secret, the same access path as tools/sec_fundamentals.py and tools/fb63).

Everything downloaded is kept in data/mergerarb/cache/ (gitignored; the workflow keeps it in the Actions cache), so a
re-run re-parses without downloading again:
  cache/index/YYYYQn.tsv.gz      the deal forms of one quarter's EDGAR form index
  cache/sub/CIK.json.gz          a company's submissions file, reduced to the fields used (all pages)
  cache/doc/ACCESSION_FILE.txt.gz  the first MAX_DOC_BYTES of a filing's primary document, as plain text
"""
from __future__ import annotations

import gzip
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional

from . import parse as P

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "data" / "mergerarb" / "cache"
MAX_DOC_BYTES = 700_000
# forms a TARGET files once a definitive deal exists: merger proxies and information statements (preliminary and
# definitive) and the target's tender-offer statements (Schedule 14D-9, including pre-commencement communications)
DEAL_FORMS = ("PREM14A", "DEFM14A", "PREM14C", "DEFM14C", "SC 14D9", "SC14D9C")
SUB_KEYS = ("accessionNumber", "filingDate", "acceptanceDateTime", "form", "items", "primaryDocument")

_lock = threading.Lock()
_next = [0.0]


def _ua() -> str:
    return os.environ.get("SEC_USER_AGENT") or "TradingBotResearch research@example.org"


def get(url: str, max_bytes: Optional[int] = None, tries: int = 5) -> Optional[bytes]:
    """Bytes of a sec.gov URL (None on 404). Paced to <= 8 requests a second across threads; retried on throttling."""
    for k in range(tries):
        with _lock:
            wait = _next[0] - time.time()
            if wait > 0:
                time.sleep(wait)
            _next[0] = max(time.time(), _next[0]) + 0.13
        req = urllib.request.Request(url, headers={"User-Agent": _ua(), "Accept-Encoding": "gzip"})
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                gz = r.headers.get("Content-Encoding") == "gzip"
                if max_bytes and not gz:
                    return r.read(max_bytes)
                raw = r.read()
                if gz:
                    raw = gzip.decompress(raw)
                return raw[:max_bytes] if max_bytes else raw
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code in (403, 429, 500, 502, 503) and k < tries - 1:
                time.sleep(4 * (k + 1))
                continue
            raise
        except Exception:  # noqa: BLE001
            if k < tries - 1:
                time.sleep(3 * (k + 1))
                continue
            raise
    return None


def _gz_write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with gzip.open(tmp, "wt") as fh:
        fh.write(text)
    tmp.replace(path)


def _gz_read(path: Path) -> Optional[str]:
    if not path.exists():
        return None
    with gzip.open(path, "rt") as fh:
        return fh.read()


_IDX = re.compile(r"^(\S.*?)\s{2,}(.+?)\s{2,}(\d+)\s{2,}(\d{4}-\d{2}-\d{2})\s{2,}(\S+)\s*$")


def parse_form_index(text: str, forms=DEAL_FORMS) -> List[dict]:
    out = []
    for line in text.splitlines():
        m = _IDX.match(line)
        if not m:
            continue
        form = m.group(1).strip()
        if form not in forms:
            continue
        fn = m.group(5)
        acc = fn.rsplit("/", 1)[-1].replace(".txt", "")
        out.append({"form": form, "name": m.group(2).strip(), "cik": int(m.group(3)), "date": m.group(4), "accession": acc})
    return out


def quarter_index(y: int, q: int) -> List[dict]:
    path = CACHE / "index" / f"{y}Q{q}.tsv.gz"
    got = _gz_read(path)
    if got is not None:
        return json.loads(got)
    raw = get(f"https://www.sec.gov/Archives/edgar/full-index/{y}/QTR{q}/form.idx")
    if raw is None:
        raise RuntimeError(f"EDGAR form index {y} Q{q} not found")
    rows = parse_form_index(raw.decode("latin-1"))
    _gz_write(path, json.dumps(rows))
    return rows


def _reduce(block: dict) -> List[dict]:
    n = len(block.get("accessionNumber", []))
    return [{k: (block.get(k) or [None] * n)[i] for k in SUB_KEYS} for i in range(n)]


def submissions(cik: int) -> Optional[dict]:
    """{cik, name, sic, tickers, exchanges, formerNames, filings: [...all pages, oldest last]}."""
    path = CACHE / "sub" / f"{cik}.json.gz"
    got = _gz_read(path)
    if got is not None:
        return json.loads(got)
    raw = get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
    if raw is None:
        return None
    s = json.loads(raw)
    fl = _reduce((s.get("filings") or {}).get("recent") or {})
    for f in (s.get("filings") or {}).get("files") or []:
        more = get(f"https://data.sec.gov/submissions/{f['name']}")
        if more:
            fl += _reduce(json.loads(more))
    out = {"cik": cik, "name": s.get("name"), "sic": s.get("sic"), "sicDescription": s.get("sicDescription"),
           "tickers": s.get("tickers"), "exchanges": s.get("exchanges"),
           "formerNames": s.get("formerNames"), "entityType": s.get("entityType"), "filings": fl}
    _gz_write(path, json.dumps(out))
    return out


def document(cik: int, accession: str, primary: str) -> Optional[str]:
    """Plain text of the first MAX_DOC_BYTES of a filing's primary document."""
    if not primary:
        return None
    key = f"{accession}_{re.sub(r'[^A-Za-z0-9._-]', '_', primary)}"
    path = CACHE / "doc" / f"{key}.txt.gz"
    got = _gz_read(path)
    if got is not None:
        return got
    url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession.replace('-', '')}/{primary}"
    raw = get(url, max_bytes=MAX_DOC_BYTES)
    if raw is None:
        return None
    text = P.html_to_text(raw.decode("utf-8", errors="replace"))
    _gz_write(path, text)
    return text


def company_tickers() -> Dict[str, dict]:
    """SEC's current ticker file {CIK: {ticker, title}} (active companies only)."""
    path = CACHE / "company_tickers.json.gz"
    got = _gz_read(path)
    if got is None:
        raw = get("https://www.sec.gov/files/company_tickers.json")
        got = raw.decode() if raw else "{}"
        _gz_write(path, got)
    d = json.loads(got)
    return {str(v["cik_str"]): {"ticker": v["ticker"], "title": v["title"]} for v in d.values()}
