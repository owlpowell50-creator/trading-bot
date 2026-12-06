"""
bot/reality/consensus.py - Financial Brain 57.0: analyst consensus with its source and its timestamp.

Source: Benzinga's earnings wire, as delivered by the Alpaca news API (data.alpaca.markets/v1beta1/news) under the
owner's existing Alpaca data subscription. The system already reads this feed (bot/news/sources.alpaca_news, FB43),
so no new external service, account or key is involved.

Two kinds of Benzinga item carry an analyst estimate, and they are kept apart:
  preview    published BEFORE the release ("Analysts estimate that <company> will report an earnings per share (EPS)
             of $X ..."): as_of = the item's publication time, before the event. A point-in-time consensus that a
             decision taken before the release could have used.
  scorecard  published AFTER the release ("<company> Q3 2025 Adj EPS $0.81 Beats $0.75 Estimate, Sales $35.08B Beat
             $33.13B"): the estimate is the pre-release consensus as Benzinga quoted it, but this system could only see
             it after the event. It measures the surprise; it is never usable for a decision before the release.
The provider's own methodology (which analysts, adjusted or GAAP EPS) is Benzinga's; the basis is recorded as the
headline states it ("Adj EPS" = adjusted). Revenue is cross-checked: the headline's reported sales must match the
revenue the company filed in XBRL (bot/reality/events.expectation_checks) or the match is rejected.

Licensing: headlines, article text and the estimate values are Benzinga's. They are used inside the GitHub run only;
the repository keeps derived numbers (surprise in percent, beat/miss, timestamps, the provider's item ids).
Nothing here is typed in or guessed: a release without a matching Benzinga item has NO consensus.
"""
from __future__ import annotations

import html as H
import json
import re
from datetime import datetime, timedelta, timezone

from ..data import ROOT

PROVIDER = "Benzinga (Alpaca news API)"
OUT = ROOT / "state" / "reality"
SCALE = {"B": 1e9, "M": 1e6, "K": 1e3, "billion": 1e9, "million": 1e6, "thousand": 1e3}
def _num(name: str) -> str:
    """A dollar amount as Benzinga writes it: $0.81, $(0.12), -$0.12, $ 4.04."""
    return rf"(?P<{name}>-?\$?\s?\(?-?\d+(?:\.\d+)?\)?)"


WORDS = r"Beats|Beat|Misses|Miss|In-Line With|Inline With|In Line With|In-Line|Inline|Meets|Matches|Vs\.?|Versus"
SCORE_EPS = re.compile(r"(?P<adj>Adj(?:usted|\.)?\s+)?(?:Diluted\s+|GAAP\s+)?EPS\s+" + _num("eps") + r"\s+(?P<word>" + WORDS + r")\s+"
                       + _num("est") + r"\s+(?:Estimate|Est\b\.?)", re.I)
SCORE_SALES = re.compile(r"(?:Sales|Revenue)\s+\$\s?(?P<v>\d+(?:\.\d+)?)\s?(?P<u>[BMK])\b\s+(?P<word>" + WORDS + r")\s+"
                         r"\$\s?(?P<e>\d+(?:\.\d+)?)\s?(?P<eu>[BMK])\b", re.I)
PERIOD = re.compile(r"\b(?P<q>Q[1-4]|FY)\s*(?P<y>(?:20)?\d\d)?\b")
PREV_EPS = re.compile(r"(?:analysts?\s+(?:estimate|expect)\w*|consensus\s+estimate\w*)[^$]{0,160}?"
                      r"(?:earnings per share \(EPS\)|EPS|earnings)\s+of\s+" + _num("eps"), re.I)
PREV_REV = re.compile(r"(?:revenue|sales)\s+of\s+\$\s?(?P<v>\d+(?:\.\d+)?)\s*(?P<u>billion|million|thousand|B|M|K)\b", re.I)


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _n(s: str) -> float:
    s = s.replace("$", "").replace(" ", "")
    neg = s.startswith("-") or (s.startswith("(") and s.endswith(")"))
    v = float(s.strip("()-"))
    return -abs(v) if neg else v


def _scale(u: str) -> float:
    return SCALE[u.lower()] if len(u) > 1 else SCALE[u.upper()]


def text_of(item: dict) -> str:
    t = " ".join(x for x in (item.get("summary"), item.get("content")) if x)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", H.unescape(t))


# ---------------------------------------------------------------------------------------------------- parsing
def parse_scorecard(headline: str) -> dict | None:
    """Benzinga's results headline -> {'eps', 'eps_est', 'basis', 'sales', 'sales_est', 'period'}; None when the
    headline does not state an EPS estimate (a 'Up From $X YoY' headline has no consensus in it)."""
    h = re.sub(r"\s+", " ", headline or "")
    m = SCORE_EPS.search(h)
    if not m:
        return None
    out = {"eps": _n(m.group("eps")), "eps_est": _n(m.group("est")), "basis": "adjusted EPS" if m.group("adj") else "EPS (as headlined)",
           "eps_word": m.group("word")}
    s = SCORE_SALES.search(h)
    if s:
        out["sales"] = float(s.group("v")) * _scale(s.group("u"))
        out["sales_est"] = float(s.group("e")) * _scale(s.group("eu"))
    p = PERIOD.search(h[: m.start()] or h)
    if p:
        out["period"] = (p.group("q").upper() + (" " + p.group("y") if p.group("y") else "")).strip()
    return out


def parse_preview(text: str) -> dict | None:
    """A Benzinga earnings preview -> {'eps_est', 'sales_est'}; None without an analyst EPS estimate sentence."""
    t = re.sub(r"\s+", " ", text or "")
    m = PREV_EPS.search(t)
    if not m:
        return None
    out = {"eps_est": _n(m.group("eps"))}
    r = PREV_REV.search(t[m.start(): m.start() + 400])
    if r:
        out["sales_est"] = float(r.group("v")) * _scale(r.group("u"))
    return out


def is_preview(item: dict) -> bool:
    return bool(re.search(r"earnings preview|what to expect|ahead of (?:its |q\d )?earnings|earnings outlook|before (?:the|its) "
                          r"(?:q\d )?earnings", item.get("headline") or "", re.I))


# ---------------------------------------------------------------------------------------------------- matching
def _t(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def match_release(items: list[dict], symbol: str, release_at: str, revenue: float | None = None, tol: float = 0.01) -> dict:
    """The consensus for one release from the news items of its window: the latest preview before the release
    (point in time) and the first scorecard after it (observed after the event). The scorecard's reported sales
    must agree with the filed revenue within `tol` when that revenue is known."""
    t0 = _t(release_at)
    mine = [i for i in items if symbol in (i.get("symbols") or []) and (i.get("source") or "benzinga").lower() == "benzinga"]
    previews, scores = [], []
    for i in mine:
        ti = _t(i["created_at"])
        if t0 - timedelta(days=7) <= ti < t0 and is_preview(i):
            p = parse_preview(text_of(i))
            if p:
                previews.append((ti, i, p))
        if t0 - timedelta(minutes=60) <= ti <= t0 + timedelta(hours=24):
            s = parse_scorecard(i.get("headline") or "")
            if s:
                scores.append((ti, i, s))
    out = {"release": release_at, "symbol": symbol, "provider": PROVIDER, "preview": None, "scorecard": None, "rejected": []}
    if previews:
        ti, i, p = max(previews, key=lambda x: x[0])
        out["preview"] = {"item_id": str(i.get("id")), "published_at": ti.isoformat(), "before_release": True, **p}
    for ti, i, s in sorted(scores, key=lambda x: x[0]):
        if revenue and s.get("sales"):
            d = abs(s["sales"] - revenue) / revenue
            if d > tol:
                out["rejected"].append({"item_id": str(i.get("id")), "why": f"headline sales {s['sales']:,.0f} differ from the filed revenue "
                                        f"{revenue:,.0f} by {d:.1%}: another company's or another period's numbers"})
                continue
            s["sales_check"] = f"headline sales match the filed revenue within {d:.2%}"
        out["scorecard"] = {"item_id": str(i.get("id")), "published_at": ti.isoformat(), "before_release": ti < t0,
                            "observed_after_event": ti >= t0, "url": i.get("url"), **s}
        break
    return out


def surprise(m: dict, revenue: float | None = None) -> dict | None:
    """Derived numbers only (what the repository keeps). EPS surprise against the scorecard's estimate (or the
    preview's), revenue surprise of the FILED revenue against the estimate. Estimates themselves are not returned."""
    sc, pv = m.get("scorecard"), m.get("preview")
    if not sc and not pv:
        return None
    out = {"provider": PROVIDER, "release": m["release"], "symbol": m["symbol"]}
    if sc and sc.get("eps_est") not in (None, 0):
        e, a = sc["eps_est"], sc["eps"]
        out["eps"] = {"surprise_pct": (a - e) / abs(e) * 100, "direction": "beat" if a > e else "miss" if a < e else "in line",
                      "basis": sc.get("basis"), "estimate_source": "scorecard (estimate quoted after the release)",
                      "published_at": sc["published_at"], "item_id": sc["item_id"], "observed_after_event": sc["observed_after_event"]}
    if pv and pv.get("eps_est") not in (None, 0) and sc and sc.get("eps") is not None:
        out["eps_vs_preview_pct"] = (sc["eps"] - pv["eps_est"]) / abs(pv["eps_est"]) * 100
        out["preview_agrees_with_scorecard"] = abs(pv["eps_est"] - (sc.get("eps_est") or pv["eps_est"])) <= 0.011
    est = (sc or {}).get("sales_est") or (pv or {}).get("sales_est")
    actual = revenue if revenue else (sc or {}).get("sales")
    if est and actual:
        out["revenue"] = {"surprise_pct": (actual - est) / est * 100, "direction": "beat" if actual > est else "miss" if actual < est else "in line",
                          "actual_source": "filed XBRL revenue" if revenue else "headline", "estimate_source": "scorecard" if (sc or {}).get("sales_est") else "preview",
                          "check": (sc or {}).get("sales_check")}
    if pv:
        out["point_in_time"] = {"preview_published_at": pv["published_at"], "item_id": pv["item_id"],
                                "usable_before_the_release": True}
    else:
        out["point_in_time"] = {"usable_before_the_release": False,
                                "why": "only the post-release scorecard quotes the estimate: it measures the surprise but a "
                                       "decision before the release could not have used it"}
    return out


def assess(s: dict | None, reaction: dict | None) -> dict:
    """Surprise against the observed reaction. A beat is never read as a rise."""
    if not s or "eps" not in s:
        return {"status": "NO CONSENSUS", "why": "no Benzinga item with an analyst estimate in the release window: none is guessed"}
    r = {"status": "MEASURED", "eps_direction": s["eps"]["direction"], "eps_surprise_pct": s["eps"]["surprise_pct"],
         "revenue_surprise_pct": (s.get("revenue") or {}).get("surprise_pct")}
    if reaction and reaction.get("abnormal") is not None:
        ab = reaction["abnormal"]
        r["abnormal_return"] = ab
        r["reaction_matches_surprise"] = (s["eps"]["surprise_pct"] > 0) == (ab > 0) if s["eps"]["surprise_pct"] != 0 else None
        r["reading"] = (("a beat followed by a gain over SPY" if ab > 0 else "a BEAT followed by a LOSS against SPY: a beat is not a rise")
                        if s["eps"]["direction"] == "beat" else
                        ("a miss followed by a loss against SPY" if ab < 0 else "a MISS followed by a GAIN over SPY")
                        if s["eps"]["direction"] == "miss" else "in line")
    else:
        r["reaction"] = "not measured"
    return r


# ---------------------------------------------------------------------------------------------------- the read (GitHub)
def news(api, symbol: str, start: str, end: str, include_content: bool = True, max_pages: int = 10) -> list[dict]:
    """Alpaca news items for one symbol (Benzinga). Used in the run; never saved."""
    from . import brokers as BR
    out, token = [], None
    for _ in range(max_pages):
        q = {"symbols": symbol, "start": start, "end": end, "limit": 50, "sort": "asc", "include_content": str(include_content).lower()}
        if token:
            q["page_token"] = token
        r = api.get(BR.DATA, "/v1beta1/news", q) or {}
        out += r.get("news") or []
        token = r.get("next_page_token")
        if not token:
            break
    return out


def for_symbol(api, symbol: str, root=None) -> dict:
    """Every release in state/reality/earnings_<SYMBOL>.json with its consensus surprise and reaction."""
    root = root or ROOT
    d = json.loads((root / "state" / "reality" / f"earnings_{symbol}.json").read_text(encoding="utf-8"))
    checks = {c["release"]: c for c in d.get("checks") or []}
    rows, earliest_item = [], None
    for rel in d.get("releases") or []:
        at = rel["at"]
        c = checks.get(at) or {}
        actual = ((c.get("vs_model_baseline") or {}).get("actual") or (c.get("vs_company_guidance") or {}).get("actual") or {})
        revenue = actual.get("value")
        t0 = _t(at)
        items = news(api, symbol, (t0 - timedelta(days=7)).isoformat().replace("+00:00", "Z"),
                     (t0 + timedelta(days=1)).isoformat().replace("+00:00", "Z"))
        for i in items:
            if earliest_item is None or i["created_at"] < earliest_item:
                earliest_item = i["created_at"]
        m = match_release(items, symbol, at, revenue)
        s = surprise(m, revenue)
        rx = (d.get("reactions") or {}).get(at)
        rows.append({"release": at, "accession": rel.get("accession"), "quarter": c.get("quarter"), "items_in_window": len(items),
                     "consensus": s, "assessment": assess(s, rx), "rejected_items": m["rejected"],
                     "guidance_surprise": ((c.get("vs_company_guidance") or {}).get("surprise") or {}).get("relative")})
    return {"symbol": symbol, "provider": PROVIDER, "built": now(), "rows": rows, "earliest_item_seen": earliest_item,
            "licence": "estimates and headlines used in the run only; derived numbers saved"}


def summarize(results: list[dict]) -> dict:
    rows = [r for x in results for r in x["rows"]]
    measured = [r for r in rows if r["assessment"]["status"] == "MEASURED"]
    with_rx = [r for r in measured if r["assessment"].get("abnormal_return") is not None]
    beats = [r for r in measured if r["assessment"]["eps_direction"] == "beat"]
    beat_fell = [r for r in beats if (r["assessment"].get("abnormal_return") or 0) < 0 and r["assessment"].get("abnormal_return") is not None]
    pit = [r for r in measured if ((r["consensus"] or {}).get("point_in_time") or {}).get("usable_before_the_release")]
    return {"releases": len(rows), "with_consensus": len(measured), "no_consensus": len(rows) - len(measured),
            "with_point_in_time_preview": len(pit), "beats": len(beats), "beats_with_reaction": sum(1 for r in beats if r in with_rx),
            "beats_followed_by_loss_vs_spy": len(beat_fell),
            "reaction_same_sign_as_surprise": sum(1 for r in with_rx if r["assessment"].get("reaction_matches_surprise")),
            "with_reaction": len(with_rx)}
