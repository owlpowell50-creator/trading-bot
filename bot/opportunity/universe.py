"""
universe.py - which securities a scan covers (Financial Brain 41.0). The scan screens exactly the universe asked for and
never swaps in other stocks.

Specs:
  ticker:NVDA  or  ticker:AAPL,MSFT     single stocks or a custom list
  watchlist:<name>                     skill-pack (the day trader's 30 stocks), day-kernels (4 ETFs + those 30),
                                       long-term-etfs (the long-term bot's funds), liquid-etfs (index, sector, bond, gold)
  file:<path>                          one ticker per line, or a JSON list
  index:sp500                          the S&P 500 list saved by `universe refresh`
  sector:<GICS sector>                 S&P 500 members of a sector (technology = Information Technology, etc.)
  industry:<text>                      S&P 500 members whose GICS sub-industry contains the text (semiconductors ...)

S&P 500 membership comes from Wikipedia's "List of S&P 500 companies" (the constituents table, with GICS sector,
sub-industry and SEC CIK), fetched by GitHub and cross-checked ticker-by-ticker against the SEC's own ticker-to-CIK
map in the warehouse. It is CURRENT membership only (no history) and not an official S&P Dow Jones Indices file:
every scan says so. Tickers are canonical with a dot for share classes (BRK.B). Share classes of one company (one CIK)
are flagged so the scan keeps only the most liquid one.
"""
from __future__ import annotations

import html.parser
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from ..data import ROOT

DIR = ROOT / "state" / "opportunity" / "universes"
SP500 = DIR / "sp500.json"
WIKI = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
SECTOR_ALIASES = {"technology": "Information Technology", "tech": "Information Technology", "it": "Information Technology",
                  "healthcare": "Health Care", "health": "Health Care", "financials": "Financials", "finance": "Financials",
                  "energy": "Energy", "industrials": "Industrials", "materials": "Materials", "utilities": "Utilities",
                  "real estate": "Real Estate", "communication": "Communication Services", "communications": "Communication Services",
                  "consumer discretionary": "Consumer Discretionary", "discretionary": "Consumer Discretionary",
                  "consumer staples": "Consumer Staples", "staples": "Consumer Staples"}
LIQUID_ETFS = ["SPY", "QQQ", "IWM", "DIA", "XLK", "XLF", "XLV", "XLE", "XLI", "XLY", "XLP", "XLU", "XLB", "XLRE", "XLC",
               "SMH", "SOXX", "TLT", "IEF", "GLD"]
ETFS = set(LIQUID_ETFS) | {"VOO", "IEFA", "VNQ", "GLDM", "PDBC", "SGOV"}


def canon(t: str) -> str:
    return t.strip().upper().replace("-", ".").replace("/", ".")


def watchlists():
    from ..skill_trader import WATCH
    from ..daytrade_live import LONG_TERM
    return {"skill-pack": list(WATCH), "day-kernels": ["SPY", "QQQ", "IWM", "DIA"] + list(WATCH),
            "long-term-etfs": sorted(LONG_TERM), "liquid-etfs": list(LIQUID_ETFS)}


class _Table(html.parser.HTMLParser):
    """Rows of the table with id='constituents' (cell text only)."""

    def __init__(self):
        super().__init__()
        self.depth, self.inside, self.rows, self.row, self.cell = 0, False, [], None, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "table" and a.get("id") == "constituents":
            self.inside, self.depth = True, 1
        elif self.inside and tag == "table":
            self.depth += 1
        elif self.inside and tag == "tr":
            self.row = []
        elif self.inside and tag in ("td", "th") and self.row is not None:
            self.cell = []

    def handle_endtag(self, tag):
        if not self.inside:
            return
        if tag == "table":
            self.depth -= 1
            if self.depth == 0:
                self.inside = False
        elif tag in ("td", "th") and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            if self.row:
                self.rows.append(self.row)
            self.row = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)


def parse_sp500(html_text: str) -> list:
    p = _Table()
    p.feed(html_text)
    if not p.rows:
        raise ValueError("no table with id 'constituents' found")
    head = [h.lower() for h in p.rows[0]]
    need = {"symbol": None, "security": None, "gics sector": None, "gics sub-industry": None, "cik": None, "date added": None}
    for k in need:
        if k not in head:
            raise ValueError(f"column '{k}' missing; columns: {head}")
        need[k] = head.index(k)
    out = []
    for r in p.rows[1:]:
        if len(r) < len(head):
            continue
        out.append({"symbol": canon(r[need["symbol"]]), "name": r[need["security"]], "sector": r[need["gics sector"]],
                    "sub_industry": r[need["gics sub-industry"]], "cik": r[need["cik"]].strip().zfill(10), "date_added": r[need["date added"]]})
    return out


def refresh_sp500(sec_map: dict, fetch=None, path: Path = SP500) -> dict:
    """Download (GitHub only), parse and cross-check against the SEC ticker->CIK map. Writes state/opportunity/universes/sp500.json."""
    if fetch is None:
        def fetch(url):
            req = urllib.request.Request(url, headers={"User-Agent": "trading-bot research (github.com/owlpowell50-creator/trading-bot)"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
    rows = parse_sp500(fetch(WIKI))
    if not 480 <= len(rows) <= 520:
        raise ValueError(f"{len(rows)} rows: not a plausible S&P 500 list")
    for r in rows:
        rec = sec_map.get(r["symbol"])
        sec_cik = (rec or {}).get("cik")
        r["sec_check"] = "match" if sec_cik and sec_cik.zfill(10) == r["cik"] else ("ticker not in SEC map" if not rec else f"CIK differs (SEC {sec_cik})")
    doc = {"source": WIKI, "retrieved": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "count": len(rows),
           "sec_matches": sum(r["sec_check"] == "match" for r in rows),
           "limitations": "current membership only (no history: survivorship applies to any backtest on it); Wikipedia, not an official "
                          "S&P Dow Jones Indices file; cross-checked against the SEC ticker->CIK map", "members": rows}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=1))
    return doc


def _sp500():
    if not SP500.exists():
        raise FileNotFoundError("no S&P 500 list yet: run `python -m bot.opportunity universe refresh` on GitHub")
    return json.loads(SP500.read_text())


def resolve(spec: str) -> dict:
    """{'spec', 'kind', 'members': [{'symbol', 'name'?, 'sector'?, 'sub_industry'?, 'cik'?, 'etf'?}], 'limitations': [...]}"""
    kind, _, arg = spec.partition(":")
    if not arg:
        kind, arg = "ticker", spec
    kind = kind.lower()
    lim = []
    if kind in ("ticker", "custom"):
        mem = [{"symbol": canon(t)} for t in arg.split(",") if t.strip()]
    elif kind == "watchlist":
        wl = watchlists()
        if arg not in wl:
            raise KeyError(f"unknown watchlist '{arg}': {', '.join(wl)}")
        mem = [{"symbol": canon(t)} for t in wl[arg]]
    elif kind == "file":
        txt = Path(arg).read_text()
        items = json.loads(txt) if txt.lstrip().startswith("[") else [x for x in txt.split() if x and not x.startswith("#")]
        mem = [{"symbol": canon(t)} for t in items]
    elif kind in ("index", "sector", "industry"):
        doc = _sp500()
        lim.append(f"S&P 500 membership from {doc['source']} retrieved {doc['retrieved'][:10]}: {doc['limitations']}")
        rows = doc["members"]
        if kind == "index":
            if arg.lower() not in ("sp500", "s&p500", "spx"):
                raise KeyError("only index:sp500 is available")
            sel = rows
        elif kind == "sector":
            want = SECTOR_ALIASES.get(arg.lower(), arg)
            sel = [r for r in rows if r["sector"].lower() == want.lower()]
            if not sel:
                raise KeyError(f"no S&P 500 members in sector '{arg}'; sectors: {', '.join(sorted({r['sector'] for r in rows}))}")
        else:
            sel = [r for r in rows if arg.lower().rstrip("s") in r["sub_industry"].lower()]
            if not sel:
                raise KeyError(f"no S&P 500 sub-industry contains '{arg}'")
        mem = [dict(r) for r in sel]
    else:
        raise KeyError(f"unknown universe kind '{kind}'")
    seen, out = set(), []
    for m in mem:
        if m["symbol"] not in seen:
            seen.add(m["symbol"])
            m["etf"] = m["symbol"] in ETFS
            out.append(m)
    return {"spec": spec, "kind": kind, "members": out, "limitations": lim}
