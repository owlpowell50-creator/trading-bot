"""Trade autopsy: failure patterns, base rates, the failure log and patch proposals. Research only, never trades."""
from __future__ import annotations

import csv
import json
import random
import re
import sqlite3
from datetime import date
from pathlib import Path

from bot import ledger
from bot.learn import core as LC

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "autopsy"
FAILURES = STATE / "failures.jsonl"
RESULT = STATE / "result.json"
TRADES = ROOT / "state" / "yearsim" / "daytrade_year.json"
HISTORY = ROOT / "data" / "history.csv"
SOURCE = "tools/autopsy (trade autopsy and failure log)"
STRATEGY = "ORB pair (SPY, QQQ), one-year replay"
RULE = ("Owner's rule for Dec 2025 - Dec 2026 data (Oliver, 9 Dec 2026): replay and learn, no new rules. "
        "No filter is adopted from this autopsy; a patch must pass forward shadow data first and the owner decides.")

# Fixed before the run (not chosen after looking): what makes a tag a candidate failure pattern.
MIN_TAGGED = 30          # at least this many trades carry the tag
MIN_GAP_R = 0.10         # tagged trades average at least 0.10R worse than untagged ones
ALPHA = 0.05             # after Holm correction across all entry-time tags
PERMUTATIONS = 4000
SEED = 20261209
MIN_PRIOR = 20           # point-in-time percentiles need at least this many earlier trades

# Tags that were known at the moment of entry (the only kind a filter could ever use).
ENTRY_TAGS = {
    "late_entry": "entered at or after 10:30 New York",
    "narrow_range": "opening range in the narrowest third of all earlier trades (relative to price)",
    "wide_range": "opening range in the widest third of all earlier trades (relative to price)",
    "against_trend": "long with SPY's last close below its 50-day average, or short above it",
    "gap_open": "SPY opened more than 0.5% away from the last close",
    "high_vol": "SPY's 20-day volatility above its median of the past year",
    "after_losing_day": "the strategy lost money on the previous trading day",
    "doubled_up": "the other symbol was already in a trade the same way that day (one bet, twice)",
}

# Primary failure pattern of a losing trade: how it failed (an outcome, known only afterwards).
def primary_pattern(t: dict) -> str:
    reason = (t.get("reason") or "").lower()
    if "stop" in reason:
        hold = _minutes(t.get("exit_time")) - _minutes(t.get("entry_time"))
        return "false breakout (stopped within 30 min)" if 0 <= hold <= 30 else "false breakout (stopped later)"
    if "time" in reason:
        return "breakout faded into the close"
    return "other exit at a loss"


def _minutes(hhmm) -> int:
    try:
        h, m = str(hhmm).split(":")[:2]
        return int(h) * 60 + int(m)
    except Exception:  # noqa: BLE001
        return -1


# ------------------------------------------------------------------ data
def load_trades(path: Path = TRADES) -> list:
    d = json.loads(Path(path).read_text())
    return sorted(d["trades"], key=lambda t: (t["date"], t.get("entry_time", ""), t.get("n", 0)))


def load_daily(symbol: str = "SPY", path: Path = HISTORY) -> list:
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["symbol"] == symbol:
                rows.append((r["date"], float(r["open"]), float(r["close"])))
    rows.sort()
    return rows


def market_context(daily: list) -> dict:
    """For each date: what was known before that day's open (prior closes) plus that day's open."""
    ctx, closes, vols = {}, [], []
    for i, (d, o, c) in enumerate(daily):
        if len(closes) >= 50:
            prev = closes[-1]
            ma50 = sum(closes[-50:]) / 50
            rets = [closes[k] / closes[k - 1] - 1 for k in range(len(closes) - 20, len(closes))]
            mu = sum(rets) / 20
            vol = (sum((x - mu) ** 2 for x in rets) / 19) ** 0.5
            past = sorted(vols[-252:])
            med = past[len(past) // 2] if len(past) >= 60 else None
            ctx[d] = {"prev_close": prev, "ma50": ma50, "open": o, "gap": o / prev - 1, "vol20": vol,
                      "high_vol": (vol > med) if med is not None else None, "above_ma50": prev > ma50}
            vols.append(vol)
        closes.append(c)
    return ctx


# ------------------------------------------------------------------ tags
def tag_trades(trades: list, ctx: dict) -> list:
    """Adds `tags` (known at entry) and `pattern` (losers only). Percentiles use earlier trades only."""
    out, widths, day_pnl = [], [], {}
    for t in trades:
        day_pnl[t["date"]] = day_pnl.get(t["date"], 0.0) + float(t.get("pnl", 0.0))
    days = sorted(day_pnl)
    prev_day = {d: (days[i - 1] if i else None) for i, d in enumerate(days)}
    for i, t in enumerate(trades):
        tags, c = [], ctx.get(t["date"])
        w = (float(t["range_high"]) - float(t["range_low"])) / float(t["entry"])
        if len(widths) >= MIN_PRIOR:
            s = sorted(widths)
            lo, hi = s[len(s) // 3], s[(2 * len(s)) // 3]
            if w <= lo:
                tags.append("narrow_range")
            elif w >= hi:
                tags.append("wide_range")
        widths.append(w)
        if _minutes(t.get("entry_time")) >= 10 * 60 + 30:
            tags.append("late_entry")
        if c:
            long = t.get("side", "LONG").upper() == "LONG"
            if (long and not c["above_ma50"]) or (not long and c["above_ma50"]):
                tags.append("against_trend")
            if abs(c["gap"]) > 0.005:
                tags.append("gap_open")
            if c["high_vol"]:
                tags.append("high_vol")
        pd = prev_day.get(t["date"])
        if pd is not None and day_pnl[pd] < 0:
            tags.append("after_losing_day")
        if any(o["date"] == t["date"] and o["symbol"] != t["symbol"] and o.get("side") == t.get("side")
               and o.get("entry_time", "") < t.get("entry_time", "") for o in trades[max(0, i - 4):i]):
            tags.append("doubled_up")
        x = dict(t)
        x["tags"] = tags
        x["context_known"] = c is not None
        x["pattern"] = primary_pattern(t) if float(t.get("r", 0)) < 0 else None
        out.append(x)
    return out


# ------------------------------------------------------------------ statistics
def _perm_p(a: list, b: list, n: int = PERMUTATIONS, seed: int = SEED) -> float:
    """One-sided: chance that a random split makes group a at least this much worse (mean R) than group b."""
    if not a or not b:
        return 1.0
    obs = sum(b) / len(b) - sum(a) / len(a)
    pool, k, rng, hits = a + b, len(a), random.Random(seed), 0
    for _ in range(n):
        rng.shuffle(pool)
        if sum(pool[k:]) / len(b) - sum(pool[:k]) / k >= obs - 1e-12:
            hits += 1
    return (hits + 1) / (n + 1)


def holm(ps: dict) -> dict:
    items = sorted(ps.items(), key=lambda kv: kv[1])
    m, out, run = len(items), {}, 0.0
    for i, (k, p) in enumerate(items):
        run = max(run, min(1.0, (m - i) * p))
        out[k] = run
    return out


def tag_stats(tagged: list) -> list:
    rows, ps = [], {}
    losers = [t for t in tagged if float(t["r"]) < 0]
    winners = [t for t in tagged if float(t["r"]) >= 0]
    for tag, meaning in ENTRY_TAGS.items():
        a = [float(t["r"]) for t in tagged if tag in t["tags"]]
        b = [float(t["r"]) for t in tagged if tag not in t["tags"]]
        la = sum(1 for t in losers if tag in t["tags"])
        wa = sum(1 for t in winners if tag in t["tags"])
        p = _perm_p(a, b)
        ps[tag] = p
        rows.append({"tag": tag, "meaning": meaning, "n_tagged": len(a), "n_untagged": len(b),
                     "share_of_losers": la / len(losers) if losers else None,
                     "share_of_winners": wa / len(winners) if winners else None,
                     "loss_rate_tagged": (sum(1 for x in a if x < 0) / len(a)) if a else None,
                     "loss_rate_untagged": (sum(1 for x in b if x < 0) / len(b)) if b else None,
                     "avg_r_tagged": sum(a) / len(a) if a else None,
                     "avg_r_untagged": sum(b) / len(b) if b else None,
                     "p_one_sided": p})
    adj = holm(ps)
    for r in rows:
        r["p_holm"] = adj[r["tag"]]
        gap = (r["avg_r_untagged"] - r["avg_r_tagged"]) if r["avg_r_tagged"] is not None and r["avg_r_untagged"] is not None else None
        r["gap_r"] = gap
        r["candidate"] = bool(r["n_tagged"] >= MIN_TAGGED and gap is not None and gap >= MIN_GAP_R and r["p_holm"] < ALPHA)
        r["looks_bad_without_base_rate"] = bool(r["share_of_losers"] and r["share_of_losers"] >= 0.25)
    return rows


def pattern_table(tagged: list) -> list:
    losers = [t for t in tagged if float(t["r"]) < 0]
    groups = {}
    for t in losers:
        groups.setdefault(t["pattern"], []).append(t)
    rows = [{"pattern": k, "count": len(v), "avg_r": sum(float(t["r"]) for t in v) / len(v),
             "total_pnl": sum(float(t["pnl"]) for t in v), "last_seen": max(t["date"] for t in v)}
            for k, v in groups.items()]
    return sorted(rows, key=lambda r: -r["count"])


# ------------------------------------------------------------------ ledger and precheck
_STOP = set("a an and the of on in at to for with or by is are be it its as from than then that this rule rules buy sell "
            "trade trades trading day daily long short when while after before above below price per under over strong risk stop "
            "percent using only without one two top best new more less not all each every year years month months who what".split())


def _words(text: str) -> set:
    return {w for w in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(w) > 2 and w not in _STOP}


SYNONYMS = {"late_entry": "time-of-day time day late morning", "narrow_range": "narrow range nr7 inside", "wide_range": "wide range",
            "gap_open": "gap opening", "high_vol": "volatility regime vix", "against_trend": "trend filter moving average 200",
            "after_losing_day": "loss streak losing", "doubled_up": "same both pair together correlated"}


def ledger_matches(text: str, area: str | None = None, min_score: float = 2.5) -> list:
    """Ledger entries sharing distinctive words with `text`. Words are weighted by rarity across the ledger (log inverse
    document frequency), so a shared "RSI" counts and a shared "risk" or "average" barely does."""
    import math
    d = ledger.load()
    docs = [(e, _words(e["idea"] + " " + e.get("why", ""))) for e in d["entries"]]
    n = max(1, len(docs))
    df = {}
    for _, ws in docs:
        for w in ws:
            df[w] = df.get(w, 0) + 1
    want = _words(text)
    out = []
    for e, ws in docs:
        if area and e.get("area") != area:
            continue
        hit = want & ws
        score = sum(math.log(n / df[w]) for w in hit)
        if hit and score >= min_score:
            out.append({"id": e["id"], "idea": e["idea"], "status": e["status"], "why": e.get("why", ""),
                        "overlap": sorted(hit), "score": round(score, 2)})
    return sorted(out, key=lambda m: -m["score"])


def precheck(text: str, log_path: Path = FAILURES) -> dict:
    """Before writing a strategy: what the ledger and the failure log already say about the same idea."""
    led = ledger_matches(text)
    want = _words(text)
    fails = []
    for r in LC.Log(log_path).load():
        if r["kind"] == "patch_proposal":
            blob = r["data"]["tag"] + " " + r["data"]["meaning"] + " " + SYNONYMS.get(r["data"]["tag"], "")
            hit = want & _words(blob)
            if hit:
                fails.append({"id": r["id"], "status": r["data"]["status"], "proposal": r["data"]["proposal"], "overlap": sorted(hit)})
    dead = [m for m in led if m["status"] == "dead"]
    return {"idea": text, "ledger": led, "failure_log": fails,
            "verdict": ("READ FIRST: similar ideas are dead in the ledger; if one is the same idea, do not retest it (PLAYBOOK section 2)"
                        if dead else "CHECK the matches before testing" if led or fails
                        else "no match: write the hypothesis down, then test")}


# ------------------------------------------------------------------ the log
def failure_log(path: Path = FAILURES) -> LC.Log:
    return LC.Log(path)


def record(tagged: list, stats: list, window: list, path: Path = FAILURES) -> dict:
    log = failure_log(path)
    added = 0
    for t in tagged:
        if t["pattern"] is None:
            continue
        rid = f"F-ORB-{t['date']}-{t['symbol']}-{t.get('n', 0)}"
        _, new = log.append("failure", rid, {
            "strategy": STRATEGY, "date": t["date"], "symbol": t["symbol"], "side": t.get("side"),
            "entry_time": t.get("entry_time"), "exit_time": t.get("exit_time"), "r": float(t["r"]),
            "pnl": float(t["pnl"]), "reason": t.get("reason"), "pattern": t["pattern"], "tags": t["tags"],
            "context_known": t["context_known"]}, SOURCE)
        added += new
    proposals = []
    for s in stats:
        if not s["candidate"]:
            continue
        led = ledger_matches(s["tag"].replace("_", " ") + " " + SYNONYMS.get(s["tag"], ""), area="day trader")
        dead = [m["id"] for m in led if m["status"] == "dead"]
        data = {"strategy": STRATEGY, "tag": s["tag"], "meaning": s["meaning"],
                "proposal": f"skip entries tagged {s['tag']} ({s['meaning']})",
                "evidence": f"{s['n_tagged']} tagged trades avg {s['avg_r_tagged']:+.3f}R vs {s['avg_r_untagged']:+.3f}R untagged; "
                            f"Holm p = {s['p_holm']:.3f}; window {window[0]} to {window[1]}",
                "status": "BLOCKED BY LEDGER" if dead else "HYPOTHESIS PROPOSED",
                "ledger_dead_matches": dead,
                "acceptance": {"data": "forward shadow trades recorded after this proposal (never the 2025-26 replay)",
                               "min_tagged": 60, "min_gap_r": MIN_GAP_R, "test": "one-sided permutation, p < 0.05",
                               "also": "the rule without tagged trades must keep a positive average R at double costs"},
                "rule": RULE}
        rid = f"P-ORB-{s['tag']}@{window[1]}"
        rec, new = log.append("patch_proposal", rid, data, SOURCE)
        proposals.append(rec)
        added += new
    return {"added": added, "proposals": [p["id"] for p in proposals]}


def verify(path: Path = FAILURES):
    ok, probs = failure_log(path).verify()
    return ok, f"failure log {Path(path).name}: " + ("chain OK" if ok else "CHAIN BROKEN: " + "; ".join(probs))


DEFAULT_SQL = ("SELECT pattern, COUNT(*) AS count, ROUND(AVG(r), 2) AS avg_r, ROUND(SUM(pnl), 0) AS pnl, MAX(date) AS last_seen "
               "FROM failures GROUP BY pattern ORDER BY 2 DESC")


def query(sql: str = DEFAULT_SQL, path: Path = FAILURES) -> tuple[list, list]:
    """The failure log as a read-only SQLite table `failures` (built in memory; the .jsonl stays the record)."""
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE failures (id TEXT, strategy TEXT, date TEXT, symbol TEXT, side TEXT, entry_time TEXT, "
                "r REAL, pnl REAL, reason TEXT, pattern TEXT, tags TEXT)")
    con.execute("CREATE TABLE proposals (id TEXT, tag TEXT, status TEXT, proposal TEXT, evidence TEXT)")
    for r in failure_log(path).load():
        d = r["data"]
        if r["kind"] == "failure":
            con.execute("INSERT INTO failures VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (r["id"], d["strategy"], d["date"], d["symbol"], d["side"], d["entry_time"], d["r"], d["pnl"],
                         d["reason"], d["pattern"], ",".join(d["tags"])))
        elif r["kind"] == "patch_proposal":
            con.execute("INSERT INTO proposals VALUES (?,?,?,?,?)", (r["id"], d["tag"], d["status"], d["proposal"], d["evidence"]))
    con.execute("PRAGMA query_only = ON")
    try:
        cur = con.execute(sql)
        cols = [c[0] for c in cur.description] if cur.description else []
        return cols, cur.fetchall()
    finally:
        con.close()


# ------------------------------------------------------------------ run
def run(write: bool = True, trades_path: Path = TRADES, history_path: Path = HISTORY, log_path: Path = FAILURES,
        result_path: Path = RESULT) -> dict:
    trades = load_trades(trades_path)
    ctx = market_context(load_daily("SPY", history_path))
    tagged = tag_trades(trades, ctx)
    stats = tag_stats(tagged)
    window = [trades[0]["date"], trades[-1]["date"]]
    rs = [float(t["r"]) for t in tagged]
    worst = sorted(tagged, key=lambda t: float(t["r"]))[:5]
    doc = {"strategy": STRATEGY, "window": window, "trades": len(tagged),
           "losers": sum(1 for x in rs if x < 0), "avg_r": sum(rs) / len(rs),
           "context_missing": sum(1 for t in tagged if not t["context_known"]),
           "patterns": pattern_table(tagged), "tags": stats,
           "worst": [{k: t[k] for k in ("date", "symbol", "side", "entry_time", "exit_time", "r", "reason", "pattern", "tags")} for t in worst],
           "settings": {"min_tagged": MIN_TAGGED, "min_gap_r": MIN_GAP_R, "alpha_holm": ALPHA, "permutations": PERMUTATIONS, "seed": SEED},
           "rule": RULE, "generated": date.today().isoformat()}
    if write:
        rec = record(tagged, stats, window, log_path)
        doc["log"] = rec
        Path(result_path).parent.mkdir(parents=True, exist_ok=True)
        Path(result_path).write_text(json.dumps(doc, indent=1, default=str))
    return doc
