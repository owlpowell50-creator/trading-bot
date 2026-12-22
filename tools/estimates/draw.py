"""The page and the note, drawn from state/estimates.json. The drawing itself is vault-kit/home/estimates-panel.js, so the
note, the page and the vault's Performance tab show the same chart."""
from __future__ import annotations

import base64
import json
import subprocess

from bot.data import ROOT

SRC = ROOT / "state" / "estimates.json"
PANEL = ROOT / "vault-kit" / "home" / "estimates-panel.js"
NOTE = ROOT / "28 - Estimated Days.md"
PAGE = ROOT / "Research Loop" / "Estimated Days.html"
CHECKED = ["2026-11-30", "2026-12-03", "2026-12-04"]        # sessions with real fills under the present rules


def svgs(chart: dict) -> dict:
    js = "const E=require(process.argv[1]);const c=JSON.parse(require('fs').readFileSync(0,'utf8'));" \
         "process.stdout.write(JSON.stringify(Object.fromEntries(Object.entries(c).map(([k,v])=>[k,E.svg(v)]))))"
    r = subprocess.run(["node", "-e", js, str(PANEL)], input=json.dumps(chart), capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise RuntimeError(r.stderr[-400:])
    return json.loads(r.stdout)


def usd(v: float, sign=False) -> str:
    return f"{'-' if v < 0 else '+' if sign else ''}${abs(v):,.0f}"


def _day(d: str) -> str:
    from datetime import date
    x = date.fromisoformat(d)
    return f"{x.day} {x:%b}"


def compare(raw: dict) -> list:
    """The replay against the trades the day trader really made, on the sessions where it had orders on."""
    real = json.loads((ROOT / "state" / "daytrade_live.json").read_text())["trades"]
    rows = []
    for d in CHECKED:
        a = {(t["symbol"], t["side"]): t["pnl"] for t in real if t["date"] == d}
        b = {(t["symbol"], t["side"]): t["pnl"] for t in raw["day_trader"][d]["trades"]}
        rows.append({"date": d, "real": a, "replay": b})
    return rows


def facts(raw: dict) -> dict:
    ch = raw["chart"]
    out = {}
    for k, c in ch.items():
        act = {r[0]: r[1] for r in c["actual"]}
        out[k] = [{"kind": e["kind"], "from": e["points"][1][0], "to": e["points"][-1][0], "start": e["points"][0][1],
                   "end": e["points"][-1][1], "account": act[e["points"][-1][0]]} for e in c["estimates"]]
    return out


def note(raw: dict, pics: dict) -> str:
    ch, f = raw["chart"], facts(raw)
    img = lambda k: f'<img alt="{ch[k]["title"]}: real and estimated account value" width="100%" ' \
                    f'src="data:image/svg+xml;base64,{base64.b64encode(pics[k].encode()).decode()}">'
    L = ["---", "type: estimated-days", "categories:", '  - "[[Bot docs]]"', f"updated: {raw['generated'][:10]}",
         "generated: tools/estimates", "estimated: true", "tags:", "  - trading-bot", "  - estimated", "---", "",
         "# 28 - Estimated Days", "",
         "Each paper bot's account, with the days it missed filled in. **White is real. Amber is estimated.** Paper money only.", "",
         "> [!warning] The amber lines are not results",
         "> They are what each bot's own rules would have done on that day's prices, after costs. They live only here and in "
         "`state/estimates.json`: no score, trade record, go-live check or bot reads them. Where the bot runs again, the white "
         "line carries on from the real account, so any gap between the two stays visible.", ""]
    for k in ("long-term", "day-trader", "themes"):
        c = ch[k]
        L += [f"## {c['title']}", "", img(k), ""]
        for e in f[k]:
            what = "Orders were off under your no-trade policy, so these trades were never due" if e["kind"] == "orders-off" else "Missed"
            L.append(f"- **{_day(e['from'])} to {_day(e['to'])}:** {what}. The estimate ends at {usd(e['end'])}, the account really "
                     f"stood at {usd(e['account'])} ({usd(e['end'] - e['account'], True)}).")
        if c["held"]:
            L.append(f"- **{', '.join(_day(d) for d in c['held'])}:** missed, but nothing was due. The account held what it had, so "
                     "the broker's own value is the real one.")
        L.append("")
    lt = raw["long_term"]
    L += ["## The estimated trades", "", "| Date | Bot | Trade | Result after costs |", "|---|---|---|---|"]
    L += [f"| {t['date']} | Long-term | {t['side'].title()} {usd(t['value'])} of {t['symbol']} | held |" for t in lt["trades"]]
    used = [d for e in ch["day-trader"]["estimates"] for d in (p[0] for p in e["points"][1:])]
    for d in used:
        for t in raw["day_trader"][d]["trades"]:
            L.append(f"| {d} | Day trader{' (orders off)' if d in raw['orders_off'] else ''} | {t['side'].title()} {t['qty']} {t['symbol']} "
                     f"({t['strategy']}) | {'unknown' if t['pnl'] is None else usd(t['pnl'], True)} |")
    L += ["", "## How far to trust it", "",
          f"- **Long-term bot: good.** One rebalance was due on 9 December, on a signal the bot had already saved the day before. It is "
          f"priced at 15:45 New York with the bot's own 10 basis points a side, then held at closing prices.",
          "- **Day trader: right trades, rough dollars.** Its rules are replayed on 5-minute bars. The same replay on three days it "
          "really traded:", ""]
    L += ["| Date | Really made | Replay says |", "|---|---|---|"]
    for r in compare(raw):
        s = lambda x: ", ".join(f"{k[1].title()} {k[0]} {usd(v, True)}" for k, v in sorted(x.items())) or "no trade"  # noqa: E731
        L.append(f"| {r['date']} | {s(r['real'])} | {s(r['replay'])} |")
    owed = sum(x["amount"] for x in lt["payouts_not_credited"])
    idle = sum(x["rate"] for x in lt["payouts_not_credited"] if x["symbol"] == "SGOV") * lt["really_held_sgov"]
    shown = lt["points_broker_would_show"][-1][1]
    L += ["", "- **Fund payouts:** Alpaca's practice accounts never credit them. The estimate counts the "
          f"{usd(owed)} its holdings would have been owed; without that, the practice account would have shown {usd(shown)}. "
          "The white line is left exactly as the broker reports it, so it also lacks the "
          f"{usd(idle)} the T-bill fund it really held paid out in those days.",
          "- **A few days prove nothing.** A good or bad fortnight here is luck as much as skill, so it is no reason to change a rule.",
          "- **Not modelled:** a risk check or an outage that could have stopped an order that day.", "",
          "Related: [[12 - Live Day Trading]] · [[23 - Paper Performance]] · [[00 - Bot Dashboard]]", ""]
    return "\n".join(L)


def page(raw: dict) -> str:
    keep = json.dumps({"chart": raw["chart"]}, separators=(",", ":")).replace("</", "<\\/")
    return ('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            "<title>Estimated days</title><style>body{margin:0;background:#000;color:#e8edf2;font:14px/1.55 ui-monospace,SFMono-Regular,Menlo,"
            "Consolas,monospace}main{max-width:1100px;margin:0 auto;padding:32px 20px}h1{font-size:20px;margin:0 0 6px}p{color:#9aa5b1;margin:0 0 28px;"
            "max-width:76ch}</style></head><body><main><h1>The bots' accounts, with missed days filled in</h1>"
            f"<p>White is real. Amber is estimated: each bot's own rules replayed on that day's prices. Estimates count toward nothing. "
            f"Paper money only. Data to {raw['sessions'][-1]}.</p><div id=\"c\"></div></main>\n<script>{PANEL.read_text()}</script>\n"
            f"<script>FBEstimates.render(document.getElementById('c'),{keep});</script></body></html>\n")


def draw():
    from . import chart
    from .replay import _state, ran_days
    raw = json.loads(SRC.read_text())
    raw["chart"] = chart.build(raw, ran_days(), _state("distributions.json")["entries"])
    SRC.write_text(json.dumps(raw, indent=1))
    pics = svgs(raw["chart"])
    NOTE.write_text(note(raw, pics), encoding="utf-8")
    PAGE.write_text(page(raw), encoding="utf-8")
    return pics
