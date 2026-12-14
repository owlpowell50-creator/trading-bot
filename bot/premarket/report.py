"""Build the briefing (pure given its inputs) and write it: JSON for the home page, the vault note, the alert."""
from __future__ import annotations

import json
from datetime import date, datetime, timezone
from pathlib import Path

from . import analysis as A

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "premarket"
NOTES = ROOT / "Pre-Market"
LATEST_NOTE = NOTES / "00 - Pre-Market Briefing.md"
CONTEXT_ONLY = ("Context only. This briefing never trades, never changes a strategy, a risk limit, a stop or a switch, "
                "and is not a recommendation.")


def f_pct(x, d=1):
    return "NO DATA" if x is None else f"{x * 100:+.{d}f}%"


def f_num(x, d=2):
    return "NO DATA" if x is None else f"{x:,.{d}f}"


def _flow(x):
    return "NO DATA" if x is None else f"{x:+.1f}"


def _vr(x):
    return "NO DATA" if x is None else f"{x:.2f}x"


def _iv(iv):
    return "NO DATA" if not iv else "{:.1%} ({})".format(iv["iv"], iv["expiry"])


def headline(b: dict) -> str:
    spy = (b["trend"].get("SPY") or {}).get("trends") or {}
    parts = []
    if spy:
        parts.append("SPY " + " / ".join(f"{k} {((spy.get(k) or {}).get('label') or 'n/a')}" for k in A.TIMEFRAMES))
    br = b.get("breadth") or {}
    if br.get("above_50d") is not None:
        parts.append(f"breadth {br['above_50d']:.0%} above 50-day")
    hi = [e for e in (b["events"]["economic"].get("events") or []) if e["impact"] == "HIGH"]
    hi += [e for e in b["events"]["index"]["today"] if e["impact"] == "HIGH"]
    parts.append(("high-impact today: " + ", ".join(e["name"] for e in hi)) if hi else "no high-impact release today")
    if b["game_plan"]["stopped"]:
        parts.append("risk layer: NO new orders")
    return "; ".join(parts)


def note(b: dict) -> str:
    d = b["date"]
    L = []
    w = L.append
    w("---")
    w("categories:\n  - \"[[Research]]\"")
    w(f"type: premarket-briefing\ndate: {d}\ngenerated: {b['generated']}\nsource: bot/premarket (workflow premarket.yml)")
    w("tags:\n  - premarket\n  - briefing\n---")
    w(f"# Pre-market briefing {d}\n")
    w(f"> [!info] {CONTEXT_ONLY}\n> Built {b['generated']} from daily bars through {b.get('data_through') or 'NO DATA'} "
      f"({b['data_source']}). Times are New York.\n")
    if not b.get("trading_day", True):
        w(f"> [!note] {b.get('closed_reason') or 'No US session today.'}\n")
    w(f"**In one line:** {b['headline']}\n")
    rg = b.get("regime")
    w(f"**Market regime:** {rg['label']} (as of {rg.get('date')}, {rg.get('model') or 'regime model'}; {rg['note']})\n"
      if rg else "**Market regime:** NO DATA (state/regime/today.json not published yet)\n")

    w("## 1. Trend\n")
    w("Rule: up / down when the move over the window is larger than half a typical move for that window and the close is on "
      "the same side of its average; sideways otherwise. Short = 20 sessions, medium = 50, long = 200.\n")
    w("| Symbol | Traded by | Close | Pre-market | Short | Medium | Long |\n|---|---|---|---|---|---|---|")
    for s, t in b["trend"].items():
        if not t.get("traded"):
            continue
        tr = t.get("trends") or {}
        pm = t.get("premarket")
        pms = f"{f_num(pm['price'])} ({f_pct(pm['gap'])})" if pm and pm.get("gap") is not None else "–"
        w(f"| {s} | {t['traded']} | {f_num(t.get('close'))} | {pms} | "
          + " | ".join(A.ARROW[(tr.get(k) or {}).get("label")] for k in A.TIMEFRAMES) + " |")
    w("\n### Sectors and flows\n")
    w("Ranked by 20-day return against SPY. *Flow* is a price-and-volume proxy, not fund-flow data: the last 5 sessions' "
      "up-day dollar volume minus down-day dollar volume, in multiples of an average day (50 sessions).\n")
    w("| ETF | Sector | 1 day | 5 days | 20 days | vs SPY 20d | Flow (5d) | Volume vs avg | Trend 20d |\n|---|---|---|---|---|---|---|---|---|")
    for r in b["sectors"]:
        w(f"| {r['symbol']} | {r['name']} | {f_pct(r['d1'])} | {f_pct(r['d5'])} | {f_pct(r['d20'])} | {f_pct(r['rel20'])} | "
          f"{_flow(r['flow'])} | {_vr(r['vol_ratio'])} | "
          f"{A.ARROW[r['trend']]} |")
    br = b["breadth"]
    w("\n### Breadth\n")
    w(f"Basket: the {br['basket']} ETFs and stocks in this briefing (not the whole market). {br['read']}.\n")
    w(f"- Above 20 / 50 / 200-day average: {f_pct(br['above_20d'], 0).lstrip('+')} / {f_pct(br['above_50d'], 0).lstrip('+')} / "
      f"{f_pct(br['above_200d'], 0).lstrip('+')}")
    w(f"- Last session: {br['advancers']} up, {br['decliners']} down; at a 52-week high {br['new_52w_highs']}, low {br['new_52w_lows']}")
    w(f"- Equal-weight minus cap-weight S&P 500 (RSP − SPY), 20 days: {f_pct(br['rsp_minus_spy_20d'])}\n")

    w("## 2. Key levels\n")
    w("Nearest swing resistance above and support below the last close (swings over 120 sessions, merged within half an "
      "ATR; touches = swings in the zone), then prior session high / low and the 50 / 200-day averages.\n")
    w("| Symbol | Close | Resistance (touches) | Support (touches) | Prior high / low | 20-day range | SMA 50 / 200 |\n|---|---|---|---|---|---|---|")
    for s, lv in b["levels"].items():
        if not lv:
            w(f"| {s} | NO DATA | | | | | |"); continue
        res = ", ".join(f"{z['price']:,.2f} ({z['touches']})" for z in lv["resistance"]) or "none in 120 sessions"
        sup = ", ".join(f"{z['price']:,.2f} ({z['touches']})" for z in lv["support"]) or "none in 120 sessions"
        w(f"| {s} | {lv['close']:,.2f} | {res} | {sup} | {lv['prior_high']:,.2f} / {lv['prior_low']:,.2f} | "
          f"{lv['low_20d']:,.2f}–{lv['high_20d']:,.2f} | {f_num(lv['sma50'])} / {f_num(lv['sma200'])} |")

    ev = b["events"]
    w("\n## 3. Today's events\n")
    eco = ev["economic"]
    if not eco.get("ok"):
        w(f"Economic calendar: NO DATA ({eco.get('why')}).\n")
    else:
        if eco.get("stale"):
            w(f"> [!warning] The economic calendar was last refreshed {eco['checked']}: check the official calendars.\n")
        rows = [(e["time_ny"], e["name"], e["impact"], e["source"]) for e in eco["events"]]
        rows += [(e["time_ny"], e["name"], e["impact"], e.get("status", "")) for e in ev["index"]["today"]]
        rows += [("–", f"{e['symbol']} earnings ({e.get('name') or ''})", e["impact"], "company announcement")
                 for e in ev["earnings"]["rows"] if e["date"] == b["date"] and e["traded"]]
        if rows:
            w("| Time (NY) | Event | Impact | Source |\n|---|---|---|---|")
            for r in sorted(rows, key=lambda x: ({"HIGH": 0, "MEDIUM": 1}.get(x[2], 2), x[0])):
                w(f"| {r[0]} | {r[1]} | {'🔴 HIGH' if r[2] == 'HIGH' else '🟠 MEDIUM' if r[2] == 'MEDIUM' else 'LOW'} | {r[3]} |")
        else:
            w("No scheduled economic release, index event or announced earnings for a traded symbol today.")
        wk = [(e["date"], e["time_ny"], e["name"], e["impact"]) for e in eco["week"]]
        wk += [(e["date"], e["time_ny"], e["name"], e["impact"]) for e in ev["index"]["week"] if e["impact"] != "LOW"]
        wk += [(e["date"], "–", f"{e['symbol']} earnings", e["impact"]) for e in ev["earnings"]["rows"]
               if e["traded"] and e["date"] != b["date"]]
        if wk:
            w("\n**Rest of the week (medium and high impact):** " + "; ".join(
                f"{date.fromisoformat(x[0]):%a %d} {x[1]} {x[2]} ({x[3].lower()})" for x in sorted(wk)))
        w(f"\nEarnings coverage: {ev['earnings']['coverage']}. Index dates marked *estimated by rule* follow the provider's "
          "published rule and should be confirmed with the provider.\n")

    w("## 4. Options positioning (context only)\n")
    op = b["options"]
    vt = op.get("vix_term")
    w(f"VIX term structure: " + (f"VIX {vt['vix']} vs VIX3M {vt['vix3m']} (ratio {vt['ratio']}, {vt['read']}), {vt['date']}."
                                  if vt else "NO DATA."))
    if not op.get("chains"):
        w(f"\nOption chains: NO DATA ({op.get('why') or 'not fetched'}).\n")
    for s in op.get("chains") or []:
        if not s.get("ok"):
            w(f"\n- {s['underlying']}: NO DATA ({s.get('why')})"); continue
        mp = s.get("max_pain") or {}
        iv = s.get("atm_iv") or {}
        w(f"\n- **{s['underlying']}** (close {s['spot']:,.2f}, open interest as of {s.get('oi_as_of') or 'NO DATA'}, "
          f"{s['contracts']} contracts within 35 days and 12% of the close): put/call OI {f_num(s['put_call_oi'])}; "
          f"call wall {f_num((s.get('call_wall') or {}).get('strike'))}, put wall {f_num((s.get('put_wall') or {}).get('strike'))}; "
          f"max pain {f_num(mp.get('strike'))} for {mp.get('expiry') or 'NO DATA'}; ATM implied vol "
          f"{_iv(iv)}; dealer gamma {s.get('gamma_read') or 'NO DATA'}.")
    w("\nThese describe where open interest sits. They are not forecasts and no rule uses them.\n")

    gp = b["game_plan"]
    w("## 5. Game plan\n")
    w(("> [!danger] " if gp["stopped"] else "> [!check] ") + "Risk layer: " + gp["allowed"] + "\n")
    for x in gp["bots"]:
        w(f"- **{x['bot']}** (mode {x['mode']}; active: {', '.join(x['active']) or 'none'}; shadow: "
          f"{', '.join(x['shadow']) or 'none'}): {x['text']}")
    for n in gp["notes"]:
        w(f"- {n}")
    if gp["grants"]:
        w("\nOwner's standing strategy grants: " + "; ".join(f"{g['id']} {g['action']} {json.dumps(g['scope'])}" for g in gp["grants"]))
    w("\nApproved strategies only: a strategy without the owner's grant never appears here as a plan.\n")

    w("## 6. Price levels to watch\n")
    w("Sent to the owner as a GitHub Issue assigned to him (the existing alert channel; it holds only public prices).\n")
    w("| Symbol | Above (kind, distance) | Below (kind, distance) |\n|---|---|---|")
    for a in b["alerts"]:
        w(f"| {a['symbol']} | {a['above']:,.2f} ({a['above_kind']}, {f_pct(a['above_pct'])}) | "
          f"{a['below']:,.2f} ({a['below_kind']}, {f_pct(a['below_pct'])}) |")
    if b.get("problems"):
        w("\n## Data problems\n")
        for p in b["problems"]:
            w(f"- {p}")
    w(f"\n---\nEvery briefing is kept in the Pre-Market folder; the latest is [[00 - Pre-Market Briefing]]. How it works: PLAYBOOK section 32. {CONTEXT_ONLY}")
    return "\n".join(L) + "\n"


def alert(b: dict) -> tuple[str, str]:
    title = f"Pre-market levels {b['date']}"
    L = [f"Pre-market briefing {b['date']} (context only, no orders). {b['headline']}.", "",
         "| Symbol | Close | Watch above | Watch below |", "|---|---|---|---|"]
    for a in b["alerts"]:
        L.append(f"| {a['symbol']} | {a['close']:,.2f} | {a['above']:,.2f} ({f_pct(a['above_pct'])}) | "
                 f"{a['below']:,.2f} ({f_pct(a['below_pct'])}) |")
    hi = [e for e in b["events"]["economic"].get("events") or [] if e["impact"] != "LOW"]
    if hi:
        L += ["", "Events: " + "; ".join(f"{e['time_ny']} {e['name']} ({e['impact']})" for e in hi)]
    L += ["", f"Full note: Pre-Market/Briefing {b['date']}.md in the vault."]
    return title, "\n".join(L) + "\n"


def home(b: dict) -> dict:
    """The small block the vault home page panel shows."""
    spy = []
    for s in ("SPY", "QQQ"):
        t = b["trend"].get(s) or {}
        spy.append({"symbol": s, "close": t.get("close"),
                    **{k: ((t.get("trends") or {}).get(k) or {}).get("label") for k in A.TIMEFRAMES}})
    ev = [e for e in b["events"]["economic"].get("events") or []] + list(b["events"]["index"]["today"])
    return {"date": b["date"], "generated": b["generated"], "trading_day": b.get("trading_day", True),
            "headline": b["headline"], "regime": b.get("regime"), "trend": spy,
            "breadth": b["breadth"].get("read"), "events": [{"time_ny": e["time_ny"], "name": e["name"], "impact": e["impact"]}
                                                           for e in ev if e["impact"] != "LOW"][:6],
            "risk": b["game_plan"]["allowed"], "stopped": b["game_plan"]["stopped"],
            "watch": [{k: a[k] for k in ("symbol", "close", "above", "below")} for a in b["alerts"][:6]],
            "note": f"Pre-Market/Briefing {b['date']}.md", "context_only": CONTEXT_ONLY}


def write(b: dict, alert_dir: Path | None = None) -> list[Path]:
    STATE.mkdir(parents=True, exist_ok=True)
    NOTES.mkdir(parents=True, exist_ok=True)
    out = dict(b)
    out["home"] = home(b)
    (STATE / "latest.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    with (STATE / "history.jsonl").open("a") as f:
        f.write(json.dumps({"date": b["date"], "generated": b["generated"], "headline": b["headline"],
                            "stopped": b["game_plan"]["stopped"], "problems": len(b.get("problems") or [])}) + "\n")
    text = note(b)
    day_note = NOTES / f"Briefing {b['date']}.md"
    day_note.write_text(text)
    LATEST_NOTE.write_text(text.replace(f"# Pre-market briefing {b['date']}",
                                        f"# Pre-market briefing (latest: {b['date']})", 1)
                           .replace("type: premarket-briefing", "type: premarket-briefing-latest", 1))
    paths = [STATE / "latest.json", STATE / "history.jsonl", day_note, LATEST_NOTE]
    if alert_dir is not None and b["alerts"] and b.get("trading_day", True):
        t, body = alert(b)
        (alert_dir / "premarket_alert_title.txt").write_text(t)
        (alert_dir / "premarket_alert.md").write_text(body)
        paths.append(alert_dir / "premarket_alert.md")
    return paths


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
