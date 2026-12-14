"""Read Wikipedia's table of S&P 500 changes into our own event table. Standard library; no network here.

Source: the English Wikipedia article "Historical components of the S&P 500" (table id "changes": effective date,
added ticker and name, removed ticker and name, reason, references). The text is CC BY-SA 4.0; the raw wikitext is
kept in data/indexrebal/source/ with its revision id so every row can be traced, and our table is a derived work
under the same licence (see data/indexrebal/README.md). S&P Dow Jones Indices' own constituent histories are
licensed and are not used.

The announcement date of a change is the date of the S&P Dow Jones Indices press release that Wikipedia cites for
the row ("date=" in the citation, else the date printed in the release's URL). A row whose citation has no date, or
whose date is after the effective date or more than MAX_LEAD_DAYS before it, gets no announcement date and is used
only for the effective-date study.
"""
from __future__ import annotations

import csv
import re
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parents[2]
SOURCE_DIR = ROOT / "data" / "indexrebal" / "source"
CHANGES_WIKITEXT = SOURCE_DIR / "historical_components_of_the_sp500.wikitext"
CONSTITUENTS_WIKITEXT = SOURCE_DIR / "list_of_sp500_companies.wikitext"
EVENTS_CSV = ROOT / "data" / "indexrebal" / "sp500_changes.csv"
MAX_LEAD_DAYS = 45          # S&P announces ad hoc changes about a week ahead, quarterly ones about two weeks ahead

MONTHS = {m: i for i, m in enumerate(("January", "February", "March", "April", "May", "June", "July", "August",
                                      "September", "October", "November", "December"), 1)}
_REF_NAMED = re.compile(r'<ref\s+name\s*=\s*"?([^">/]+?)"?\s*>(.*?)</ref>', re.S)
_REF_ANY = re.compile(r'<ref(?:\s+name\s*=\s*"?([^">/]+?)"?)?\s*(?:/>|>(.*?)</ref>)', re.S)
_LINK = re.compile(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]")
FIELDS = ["row", "effective", "added_ticker", "added_name", "removed_ticker", "removed_name", "reason", "kind",
          "announced", "announced_from", "release_title", "release_url"]


def parse_date(s: str) -> Optional[str]:
    """'December 4, 2026', '4 December 2026' or '2026-12-04' -> '2026-12-04'; anything else -> None."""
    s = (s or "").strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return m.group(0)
    m = re.match(r"^([A-Z][a-z]+)\.?\s+(\d{1,2}),?\s*(\d{4})", s)
    if m and m.group(1) in MONTHS:
        return f"{m.group(3)}-{MONTHS[m.group(1)]:02d}-{int(m.group(2)):02d}"
    m = re.match(r"^(\d{1,2})\s+([A-Z][a-z]+)\s+(\d{4})", s)
    if m and m.group(2) in MONTHS:
        return f"{m.group(3)}-{MONTHS[m.group(2)]:02d}-{int(m.group(1)):02d}"
    return None


def plain(s: str) -> str:
    """Wiki markup to plain text: links to their label, templates and tags dropped."""
    s = _LINK.sub(lambda m: m.group(1), s or "")
    s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("'''", "").replace("''", "").replace("&nbsp;", " ").replace("&amp;", "&")
    return re.sub(r"\s+", " ", s).strip()


def _cite_field(cite: str, name: str) -> Optional[str]:
    m = re.search(r"\|\s*" + name + r"\s*=\s*([^|}]*)", cite or "")
    return m.group(1).strip() if m else None


def _date_from_url(url: str) -> Optional[str]:
    """S&P release URLs carry the release date: .../announcements/20261201-1485892/... or press.spglobal.com/2026-10-01-..."""
    m = re.search(r"/(20\d{2})(\d{2})(\d{2})-\d+", url or "") or re.search(r"press\.spglobal\.com/(20\d{2})-(\d{2})-(\d{2})-", url or "")
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
    except ValueError:
        return None


def table_text(wikitext: str) -> str:
    i = wikitext.find('id="changes"')
    if i < 0:
        raise ValueError("the changes table (id=\"changes\") is not in the wikitext")
    i = wikitext.rfind("{|", 0, i)
    j = wikitext.find("\n|}", i)
    return wikitext[i:j]


def parse(wikitext: str) -> List[dict]:
    """Every row of the changes table, in page order (newest first), as dicts with FIELDS."""
    named = {m.group(1).strip(): m.group(2) for m in _REF_NAMED.finditer(wikitext)}
    rows = re.split(r"\n\|-[^\n]*", table_text(wikitext))
    out = []
    for raw in rows:
        if raw.lstrip().startswith("{|") or raw.lstrip().startswith("!"):
            continue
        refs = []
        for m in _REF_ANY.finditer(raw):
            body = m.group(2) if m.group(2) is not None else named.get((m.group(1) or "").strip(), "")
            refs.append(body)
        body = _REF_ANY.sub("", raw)
        cells = [c.strip() for c in re.split(r"\n\|\|?|\|\|", "\n" + body.strip("\n"))[1:]]
        if len(cells) < 6:
            continue
        eff = parse_date(plain(cells[0]))
        if not eff:
            continue
        ann, ann_from, title, url = None, None, None, None
        for c in refs:
            u = _cite_field(c, "url")
            d = parse_date(_cite_field(c, "date") or "")
            frm = "release date in citation"
            if not d:
                d, frm = _date_from_url(u or ""), "release date in URL"
            if d:
                ann, ann_from, title, url = d, frm, plain(_cite_field(c, "title") or ""), u
                break
            if title is None:
                title, url = plain(_cite_field(c, "title") or ""), u
        if ann:
            lead = (date.fromisoformat(eff) - date.fromisoformat(ann)).days
            if lead < 0 or lead > MAX_LEAD_DAYS:
                ann_from = f"rejected: release dated {ann} is {lead} days from the effective date"
                ann = None
        at, rt = plain(cells[1]).upper().replace(" ", ""), plain(cells[3]).upper().replace(" ", "")
        out.append({"row": len(out) + 1, "effective": eff, "added_ticker": at, "added_name": plain(cells[2]),
                    "removed_ticker": rt, "removed_name": plain(cells[4]), "reason": plain(cells[5]),
                    "kind": classify(plain(cells[5])), "announced": ann or "", "announced_from": ann_from or "none",
                    "release_title": title or "", "release_url": url or ""})
    return out


def classify(reason: str) -> str:
    """Why the change happened, from Wikipedia's reason text: 'market cap' (a discretionary or quarterly change),
    'corporate action' (the removed company was acquired, spun off, merged or went bankrupt), or 'other'."""
    r = reason.lower()
    if "market cap" in r or "rebalanc" in r or "no longer representative" in r or "float" in r:
        return "market cap"
    if any(k in r for k in ("acquir", "merg", "spin", "spun", "bankrupt", "purchas", "bought", "took private", "taken private",
                            "buyout", "reorgan", "split", "chapter 11", "delist", "combined")):
        return "corporate action"
    return "other"


def constituents(wikitext: str) -> List[dict]:
    """Today's constituents from 'List of S&P 500 companies' (symbol, name, CIK, date added): used only to find a
    company's current ticker when it has changed since the event."""
    i = wikitext.find('id="constituents"')
    if i < 0:
        return []
    i = wikitext.rfind("{|", 0, i)
    j = wikitext.find("\n|}", i)
    out = []
    for raw in re.split(r"\n\|-[^\n]*", wikitext[i:j]):
        if raw.lstrip().startswith(("{|", "!")):
            continue
        body = _REF_ANY.sub("", raw)
        cells = [c.strip() for c in re.split(r"\n\|\|?|\|\|", "\n" + body.strip("\n"))[1:]]
        if len(cells) < 7:
            continue
        sym = re.sub(r"\{\{[^|}]*\|([^|}]*)[^}]*\}\}", r"\1", cells[0])
        out.append({"symbol": plain(sym).upper(), "name": plain(cells[1]), "date_added": parse_date(plain(cells[5])) or "",
                    "cik": re.sub(r"\D", "", plain(cells[6]))})
    return out


def write_events(rows: List[dict], path: Optional[Path] = None) -> Path:
    path = path or EVENTS_CSV
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})
    return path


def read_events(path: Optional[Path] = None) -> List[dict]:
    path = path or EVENTS_CSV
    with path.open() as f:
        return list(csv.DictReader(f))


def build() -> Dict[str, int]:
    """Parse the committed wikitext into data/indexrebal/sp500_changes.csv."""
    rows = parse(CHANGES_WIKITEXT.read_text())
    write_events(rows)
    return {"rows": len(rows), "with_announcement": sum(1 for r in rows if r["announced"]),
            "additions": sum(1 for r in rows if r["added_ticker"]), "deletions": sum(1 for r in rows if r["removed_ticker"])}
