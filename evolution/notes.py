"""
Obsidian notes for the ecosystem: dashboards, species, generations, selected bots, research, graveyard.
Bulk records stay in evolution/ecosystem.db; only meaningful agents get a note (about 120 notes).

  python -m evolution.notes      (after python -m evolution.analysis)
"""
from __future__ import annotations

import json
import shutil
import sqlite3
from pathlib import Path

from .species import NOT_SIMULATED, SPECIES

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Evolution"
TAG = {"Elite": "elite", "Thriving": "thriving", "Stable": "stable", "Struggling": "struggling", "Critical": "critical",
       "Bankrupt": "bankrupt", "Eliminated": "archived"}
KIND = {0: "bred", 1: "hybrid", 2: "experimental"}
TITLE = {s.key: s.title for s in SPECIES} | {"hybrid": "Hybrids"} | {k: v.split(":")[0] for k, v in NOT_SIMULATED.items()}


def pc(x, d=1):
    """Returns get a sign; shares and probabilities (d=0) do not."""
    if x is None:
        return "—"
    return f"{x * 100:.0f}%" if d == 0 else f"{x * 100:+.{d}f}%"


def f2(x):
    return "—" if x is None else f"{x:.2f}"


def bot_name(i):
    return f"BOT-{int(i):05d}"


def fm(**kw):
    lines = ["---"]
    for k, v in kw.items():
        if isinstance(v, list):
            lines.append(f"{k}:"); lines += [f"  - {json.dumps(x, ensure_ascii=False)}" for x in v]
        else:
            lines.append(f"{k}: {json.dumps(v, ensure_ascii=False)}")
    return "\n".join(lines + ["---", ""])


def write(rel, text):
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def _rank_row(S, side, key):
    return next((r for r in ((S.get("ranking") or {}).get(side) or {}).get("rows", []) if r["family"] == key), None)


def species_tax_lines(S, s):
    """After-tax results and the walk-forward family rank for one species note (empty for older summaries)."""
    out = []
    if s.get("median_cagr_after_tax") is not None:
        out += ["## After tax", "",
                f"Median annual return after tax **{pc(s['median_cagr_after_tax'])}** (before tax {pc(s['median_cagr'])}); bots alive 4+ years, "
                f"closed out and taxed at the end: {pc(s.get('median_liquidated_cagr_alive4y'))}. Median tax paid ${s.get('median_taxes_paid') or 0:,.0f}, "
                f"losses realised ${s.get('median_harvested') or 0:,.0f}, losses disallowed by the wash-sale rule ${s.get('median_wash_disallowed') or 0:,.0f} "
                "(per bot, over its life, on $100,000 to start). Rates: 29% short-term, 20% long-term, $3,000 a year of net losses against salary.", ""]
    pre, at = _rank_row(S, "pre_tax", s["key"]), _rank_row(S, "after_tax", s["key"])
    if pre:
        n = len(S["ranking"]["pre_tax"]["rows"])
        out += [f"Walk-forward family rank: **{pre['rank']} of {n}** before tax (Sharpe {f2(pre['sharpe'])}, {pc(pre['cagr'])} a year, worst fall {pc(pre['maxdd'])})"
                + (f", **{at['rank']} of {n}** after tax (Sharpe {f2(at['sharpe'])}, {pc(at['cagr'])} a year)" if at else "")
                + ". See [[11 - Family Ranking]].", ""]
    return out


def family_ranking_note(S, head):
    rk = S.get("ranking")
    if not rk:
        return None
    rob = ROOT / "state" / "evolution_robustness.json"
    other = []
    if rob.exists():
        other = [r for r in json.loads(rob.read_text())["runs"][1:] if r.get("family_sharpe_pre_tax")]
    o = other[0] if other else None
    L = head("11 - Family Ranking", ["dashboard", "ranking"]) + [
        f"Which strategy family would have done best if, at every census, you had picked its 10 best bots using only the data up to that "
        f"day and held them until the next census? Chaining those holding periods gives every family a track record in which each month "
        f"is out of sample. Selection: {rk['selection']}. Benchmark: {rk['benchmark']}.", "",
        f"> [!info] The rule, written before the results were seen: {rk['pre_tax']['rule']}", ""]
    for side, label in (("pre_tax", "before tax"), ("after_tax", "after tax")):
        picks = rk[side]["picks"]
        L.append(f"**Picks {label}:** " + ", ".join(f"{i + 1}. [[{TITLE.get(k, k)}]]" for i, k in enumerate(picks))
                 + (f" · second seed (seed {o['seed']}): " + ", ".join(TITLE.get(k, k) for k in (o.get('picks_' + side) or [])) if o else ""))
        L.append("")
    best_dsr = max((r["deflated_sharpe"] for r in rk["pre_tax"]["rows"]), default=0)
    L += [f"> [!warning] No family clears the deflated Sharpe bar of 95% (best {pc(best_dsr, 0)} before tax, with {rk['pre_tax']['families_tried']} families "
          "tried). The top three are separated by a few hundredths of Sharpe: treat them as a near-tie, not a proven order.", ""]
    for side, label in (("pre_tax", "Before tax"), ("after_tax", "After tax (bots pay 29% short-term, 20% long-term; wash-sale rule; benchmark's dividends taxed at 20%)")):
        rows = rk[side]["rows"]
        L += [f"## {label}", "",
              "| Rank | Family | Sharpe | Annual return | Worst fall | Deflated Sharpe | Sharpe to 2016 | Sharpe 2017-26 | Return 2017-26 | vs S&P a year"
              + (f" | Sharpe, seed {o['seed']}" if o else "") + " |",
              "|---|---|---|---|---|---|---|---|---|---" + ("|---" if o else "") + "|"]
        for r in rows:
            b, a = r.get("before") or {}, r.get("after") or {}
            nm = f"**[[{TITLE.get(r['family'], r['family'])}]]**" if r["picked"] else f"[[{TITLE.get(r['family'], r['family'])}]]"
            L.append(f"| {r['rank']} | {nm} | {f2(r['sharpe'])} | {pc(r['cagr'])} | {pc(r['maxdd'])} | {pc(r['deflated_sharpe'], 0)} | "
                     f"{f2(b.get('sharpe'))} | {f2(a.get('sharpe'))} | {pc(a.get('cagr'))} | {pc(r.get('excess_vs_bench_pa'))}"
                     + (f" | {f2((o.get('family_sharpe_' + side) or {}).get(r['family']))}" if o else "") + " |")
        L += ["", "In-sample references (not ranked: the live rule was chosen on this history):", ""]
        for r in rk[side].get("reference", []):
            a = r.get("after") or {}
            L.append(f"- {r['title']}: Sharpe {f2(r['sharpe'])}, {pc(r['cagr'])} a year, worst fall {pc(r['maxdd'])}; 2017-26 Sharpe {f2(a.get('sharpe'))}, {pc(a.get('cagr'))} a year")
        L.append("")
    L += ["Related: [[03 - Strategy Performance]] · [[06 - False Intelligence Audit]] · [[10 - Robustness]] · [[00 - Survival Dashboard]]", ""]
    return "\n".join(L)


def daytrade_note(head):
    """Evolution/12 - Day-Trading Ecosystem.md from state/daytrade_ecosystem.json (evolution/daytrade.py)."""
    p = ROOT / "state" / "daytrade_ecosystem.json"
    if not p.exists():
        return None
    from .daytrade import TITLES as DT
    D = json.loads(p.read_text())
    t, rk, cg, tx = D["totals"], D["ranking"], D["control_group"], D["tax"]
    o = (D.get("other_seeds") or [None])[0]
    L = head("12 - Day-Trading Ecosystem", ["dashboard", "day-trading"]) + [
        f"Simulated money only. {t['bots_ever']:,} day-trading bots lived and died on real 5-minute bars of {len(t['symbols'])} symbols "
        f"(4 index ETFs and the skill pack's 30 stocks), {t['from']} to {t['to']} ({t['sessions']:,} sessions). Each bot is one of "
        f"{t['genotypes']} strategy settings in {t['families']} families, traded on its own symbols with its own leverage (0.5x-4x), kill switch "
        "and wash-sale habit. Entries at the next bar's open, stops and targets inside the bar, flat by 15:55, 2 bp a round trip on ETFs "
        "and 4 bp on stocks. Every bot starts with $100,000 and dies below $25,000 (the pattern-day-trader minimum), 50% below its peak, "
        "when its live-style kill switch trips, or in the bottom 10% at a yearly census. Children of the top 20% are born at each census "
        f"until {t['freeze']}; after that nothing is bred and the years to {t['to'][:4]} are the sealed test.", "",
        f"> [!info] The rule, written before the results were seen: {rk['pre_tax']['rule']}", "",
        f"**Picks before tax:** {', '.join(DT.get(k, k) for k in rk['pre_tax']['picks']) or 'none'}"
        + (f" · second seed (seed {o['seed']}): {', '.join(DT.get(k, k) for k in o['picks_pre_tax']) or 'none'}" if o else ""), "",
        f"**Picks after tax:** {', '.join(DT.get(k, k) for k in rk['after_tax']['picks']) or 'none: no family beat cash after tax'}"
        + (f" · second seed: {', '.join(DT.get(k, k) for k in o['picks_after_tax']) or 'none'}" if o else ""), "",
        "## Walk-forward family ranking, before tax", "",
        "| Rank | Family | Sharpe | Annual return | Worst fall | Deflated Sharpe | Sharpe 2017-22 | Sharpe 2023-26 | Return 2023-26"
        + (f" | Sharpe, seed {o['seed']}" if o else "") + " |", "|---|---|---|---|---|---|---|---|---" + ("|---" if o else "") + "|"]
    for r in rk["pre_tax"]["rows"]:
        b, a = r.get("before") or {}, r.get("after") or {}
        nm = f"**{DT.get(r['family'], r['family'])}**" if r["picked"] else DT.get(r["family"], r["family"])
        L.append(f"| {r['rank']} | {nm} | {f2(r['sharpe'])} | {pc(r['cagr'])} | {pc(r['maxdd'])} | {pc(r['deflated_sharpe'], 0)} | "
                 f"{f2(b.get('sharpe'))} | {f2(a.get('sharpe'))} | {pc(a.get('cagr'))}"
                 + (f" | {f2((o['family'].get(r['family']) or {}).get('sharpe'))}" if o else "") + " |")
    L += ["", "The live day-trading strategies, replayed exactly on the same bars (in-sample: they were designed on this history, "
          "so they are references, not picks; same 2017-2026 window):", ""]
    for r in rk["pre_tax"].get("reference", []):
        a = r.get("after") or {}
        L.append(f"- {r['title']}: Sharpe {f2(r['sharpe'])}, {pc(r['cagr'])} a year, worst fall {pc(r['maxdd'])}; 2023-26 Sharpe {f2(a.get('sharpe'))}, {pc(a.get('cagr'))} a year")
    L += ["", "## After tax (all day-trading gains are short-term: 29%; wash-sale rule)", "",
          "| Family | Sharpe | Annual return | Worst fall" + (f" | Sharpe, seed {o['seed']}" if o else "") + " |", "|---|---|---|---" + ("|---" if o else "") + "|"]
    for r in rk["after_tax"]["rows"]:
        L.append(f"| {DT.get(r['family'], r['family'])} | {f2(r['sharpe'])} | {pc(r['cagr'])} | {pc(r['maxdd'])}"
                 + (f" | {f2((o['family'].get(r['family']) or {}).get('after_tax_sharpe'))}" if o else "") + " |")
    L += [""] + [f"- {r['title']} after tax: Sharpe {f2(r['sharpe'])}, {pc(r['cagr'])} a year" for r in rk["after_tax"].get("reference", [])] + [""]
    L += ["## Families", "", "| Family | Bots ever | Alive | Died: drawdown / kill switch / census | Median annual return | After tax | Trades a year |",
          "|---|---|---|---|---|---|---|"]
    for f in D["families"]:
        d = f["deaths"]
        L.append(f"| {f['title']} | {f['ever']:,} | {f['alive']:,} | {d['drawdown']:,} / {d['kill switch']:,} / {d['eliminated']:,} | "
                 f"{pc(f['median_cagr'])} | {pc(f['median_cagr_after_tax'])} | {f['median_trades_per_year'] or 0:.0f} |")
    g = D["genes"]
    L += ["", "## Genes", "", "| Gene | Value | Bots | Alive | Median annual return | After tax |", "|---|---|---|---|---|---|"]
    for name in ("wash habit", "kill switch"):
        for lab, v in g[name].items():
            L.append(f"| {name} | {lab} | {v['bots']:,} | {v['alive']:,} | {pc(v['median_cagr'])} | {pc(v['median_cagr_after_tax'])} |")
    for lab, v in g["leverage"].items():
        L.append(f"| leverage | {lab} | {v['bots']:,} | {v['alive']:,} | {pc(v['median_cagr'])} | — |")
    wn = g["wash habit"]["none"]
    L += ["", f"Without a wash-sale habit the median bot had ${wn.get('median_loss_moved_to_next_year') or 0:,.0f} of losses pushed into a later tax year "
          "by the wash-sale rule. The *always* habit (skip a symbol for 21 sessions after any loss) did best mainly because it trades less: "
          "for strategies that lose money, fewer trades lose less. It is not an edge.", "",
          "## Control group and checks", "",
          f"- Random-entry bots (same costs): {cg['random_bots']:,} ever, {pc(cg['random_survival'], 0)} survived (other families {pc(cg['others_survival'], 0)}); "
          f"best random bot {pc(cg['random_best_cagr'])} a year, median {pc(cg['random_median_cagr'])}.",
          f"- Counts add up: {t['alive']:,} alive + {sum(t['deaths'].values()):,} dead = {t['bots_ever']:,} ({'yes' if t['counts_add_up'] else 'NO'}); "
          f"deaths: drawdown {t['deaths']['drawdown']:,}, kill switch {t['deaths']['kill switch']:,}, census {t['deaths']['eliminated']:,}, below $25,000 {t['deaths']['pdt']:,}.",
          f"- Taxes paid by all bots ${tx['taxes_paid_all_bots']:,.0f}; losses moved into a later year by wash sales ${tx['losses_moved_to_next_year_all_bots']:,.0f}. {tx['note']}.",
          f"- Compute: {D['compute']['simulation_seconds']} s for the main run, peak memory {D['compute']['max_rss_gb']} GB, "
          f"{D['compute']['language_model_calls']} language-model calls" + (f"; second seed {o['simulation_seconds']} s." if o else "."), "",
          "## Limits", ""] + [f"- {x}" for x in D["limitations"]] + [
          "", "Code: `evolution/daytrade.py` (ecosystem), `tools/daytrade_kernels.py` (strategy returns, built in GitHub Actions; raw bars never committed).", "",
          "Related: [[11 - Family Ranking]] · [[21 - Best Strategies]] · [[17 - Day Trader Research]] · [[Most simple day-trading rules lose after costs]] · [[00 - Survival Dashboard]]", ""]
    return "\n".join(L)


def build():
    S = json.loads((ROOT / "state" / "evolution.json").read_text())
    con = sqlite3.connect(ROOT / "evolution" / "ecosystem.db"); con.row_factory = sqlite3.Row
    if OUT.exists():
        shutil.rmtree(OUT)
    tot, cat, au, ho = S["totals"], S["categories"], S["audit"], S["holdout"]
    gen_note = lambda g: f"Generation {int(g):02d}"  # noqa: E731
    # ------------------------------------------------ selected bots get notes
    pick = {}
    for r in S["best"]:
        pick[r["id"]] = "leaderboard"
    for r in S["worst"]:
        pick.setdefault(r["id"], "worst")
    for r in (ho.get("rows") or [])[:20]:
        pick.setdefault(r["id"], "candidate")
    for r in S["richest"]:
        pick.setdefault(r["id"], "richest")
    hy = con.execute("select id from bots where kind='hybrid' order by score desc limit 8").fetchall()
    for r in hy:
        pick.setdefault(r["id"], "hybrid")
    for r in con.execute("select id from graveyard order by random() limit 0"):
        pass
    noted = set(pick)
    cand = {r["id"]: r for r in (ho.get("rows") or [])}
    for i, why in pick.items():
        b = con.execute("select * from bots where id=?", (i,)).fetchone()
        g = con.execute("select * from graveyard where id=?", (i,)).fetchone()
        tags = ["evolution", f"bot/{TAG.get(b['category'], 'stable')}"]
        if b["kind"] == "hybrid":
            tags.append("bot/hybrid")
        if b["kind"] == "experimental":
            tags.append("bot/experimental")
        if b["generation"] == max(x["generation"] for x in S["generations"]):
            tags.append("bot/newborn")
        par = [p for p in (b["parent1"], b["parent2"]) if p is not None and p >= 0]
        lines = [fm(categories=["[[Evolution]]"], bot=bot_name(i), species=TITLE.get(b["species"], b["species"]), category=b["category"], color=b["color"],
                    generation=b["generation"], born=b["born"], died=b["died"], cagr=round(b["cagr"], 4), sharpe=round(b["sharpe"], 2),
                    maxdd=round(b["maxdd"], 3), score=round(b["score"], 3), tags=tags),
                 f"# {bot_name(i)}", "",
                 f"> [!{'success' if b['category'] in ('Elite', 'Thriving') else 'failure' if b['died'] else 'info'}] {b['category']} · "
                 f"{TITLE.get(b['species'], b['species'])} · generation {b['generation']} ({b['kind']})", "",
                 f"Species: [[{TITLE.get(b['species'], b['species'])}]] · Born in [[{gen_note(b['generation'])}]] on {b['born']}"
                 + (f" · Died {b['died']}: {b['cause']}" if b["died"] else " · Alive"), "",
                 "| Measure | Value |", "|---|---|",
                 f"| Equity now / at death | ${b['equity']:,.0f} |", f"| Annual return (life, after all costs) | {pc(b['cagr'])} |",
                 f"| Sharpe / Sortino | {f2(b['sharpe'])} / {f2(b['sortino'])} |", f"| Worst fall | {pc(b['maxdd'])} |",
                 f"| Winning months / profit factor | {pc(b['winrate'], 0)} / {f2(b['profit_factor'])} |",
                 f"| Consistency (positive 12-month windows) | {pc(b['consistency'], 0)} |", f"| Average exposure (gross) | {b['exposure']:.2f}x |",
                 f"| Share of gains from its best 3 months | {pc(b['luck'], 0)} |", f"| Survival score | {b['score']:.3f} |",
                 f"| Chance its Sharpe is real after {tot['bots_created']:,} tries (deflated) | {pc(b['dsr'], 0)} |",
                 f"| Operating expenses | ${b['expenses_month']:,.0f} a month (paid ${b['expenses_paid']:,.0f}) |",
                 f"| Trading costs paid | ${b['trading_costs']:,.0f} |", ""]
        if i in cand:
            c = cand[i]
            lines += ["## Sealed test (2017 onward, never used to choose it)", "",
                      f"Before 2017: {pc(c['pre_cagr'])} a year, Sharpe {f2(c['pre_sharpe'])}. **2017 onward: {pc(c['hold_cagr'])} a year, Sharpe {f2(c['hold_sharpe'])}, "
                      f"worst fall {pc(c['hold_maxdd'])}.**", ""]
        lines += ["## DNA", "", f"Rebalances every {b['rebalance_days']} trading days · gross cap {b['gross_cap']:.2f}x · volatility target "
                  f"{'none' if not b['vol_target'] else pc(b['vol_target'], 0)} · drawdown brake {'none' if not b['dd_stop'] else pc(-b['dd_stop'], 0)} · "
                  f"max position {b['max_position']:.0%} · no-trade band {b['band']:.1%}", "",
                  f"Universe: {b['universe']}", "", "```json", json.dumps(json.loads(b["dna"]), indent=1), "```", ""]
        if b["mutations"]:
            lines += [f"Mutations from its parent: {', '.join(json.loads(b['mutations']))}", ""]
        if g:
            lines += ["## Why it died", "", f"{g['cause']} after {g['age_years']:.1f} years; reasons: {g['reasons']}; market at the time: {g['regimes']}", ""]
        lines += ["## Related", ""] + [f"- Parent: [[{bot_name(p)}]]" if p in noted else f"- Parent: {bot_name(p)} (in the database)" for p in par]
        lines += [f"- [[{TITLE.get(b['species'], b['species'])}]]", f"- [[{gen_note(b['generation'])}]]", "- [[00 - Survival Dashboard]]", ""]
        write(f"Bots/{bot_name(i)}.md", "\n".join(lines))
    # ------------------------------------------------ species
    for s in S["species"]:
        t = s["title"] if s["key"] not in NOT_SIMULATED else TITLE[s["key"]]
        desc = next((x.desc for x in SPECIES if x.key == s["key"]), "Two parents from different species, blended.")
        tags = ["evolution", "species"]
        if s.get("not_simulated"):
            body = [fm(categories=["[[Evolution]]"], species=t, simulated=False, tags=tags), f"# {t}", "",
                    f"> [!warning] Not simulated. {s['not_simulated']}. Rather than invent data, this species has no bots.", "",
                    "## Related", "", "- [[03 - Strategy Performance]]", "- [[06 - False Intelligence Audit]]", ""]
            write(f"Species/{t}.md", "\n".join(body)); continue
        best = con.execute("select id from bots where species=? order by score desc limit 5", (s["key"],)).fetchall()
        reg = sorted([(k, v["species"].get(s["key"])) for k, v in S["regimes"].items() if v["species"].get(s["key"]) is not None], key=lambda x: -x[1])
        body = [fm(categories=["[[Evolution]]"], species=t, simulated=True, bots_ever=s["ever"], alive=s["alive"], survival_rate=round(s["survival_rate"], 3),
                   median_cagr=round(s["median_cagr"], 4), elite=s["elite"], tags=tags),
                f"# {t}", "", desc, "",
                "| Bots ever | Alive | Dead | Survival | Elite | Median annual return | Median Sharpe | Median worst fall |", "|---|---|---|---|---|---|---|---|",
                f"| {s['ever']:,} | {s['alive']:,} | {s['dead']:,} | {pc(s['survival_rate'], 0)} | {s['elite']} | {pc(s['median_cagr'])} | {f2(s['median_sharpe'])} | {pc(s['median_maxdd'])} |", "",
                "## Market regimes (average monthly return of its living bots)", "",
                "Best: " + ", ".join(f"{k} {pc(v, 2)}" for k, v in reg[:3]) + " · Worst: " + ", ".join(f"{k} {pc(v, 2)}" for k, v in reg[-3:]), ""] + \
               species_tax_lines(S, s) + ["## Best bots", ""] + [f"- [[{bot_name(r['id'])}]]" if r["id"] in noted else f"- {bot_name(r['id'])} (in the database)" for r in best] + \
               ["", "## Related", "", "- [[03 - Strategy Performance]]", "- [[07 - Market Regimes]]", "- [[00 - Survival Dashboard]]", ""]
        write(f"Species/{t}.md", "\n".join(body))
    # ------------------------------------------------ generations
    for g in S["generations"]:
        top = con.execute("select id, species from bots where generation=? order by score desc limit 5", (g["generation"],)).fetchall()
        body = [fm(categories=["[[Evolution]]"], generation=g["generation"], born=g["born"], bots=g["bots"], alive_now=g["alive_now"], tags=["evolution", "generation"]),
                f"# {gen_note(g['generation'])}", "", f"Born {g['born']}: {g['bots']:,} bots ({g['hybrids']} hybrids, {g['experimental']} experimental). "
                f"Still alive: {g['alive_now']:,} ({pc(g['survival_rate'], 0)}).", "",
                f"First two years, median return: {pc(g['first_2y_median_return'])}" + (f"; the bots already alive over the same two years: {pc(g['incumbents_same_2y'])}" if g.get("incumbents_same_2y") is not None else ""), "",
                f"Median annual return over each bot's life: {pc(g['median_life_cagr'])}", "", "## Best of this generation", ""] + \
               [f"- [[{bot_name(r['id'])}]] ({TITLE.get(r['species'], r['species'])})" if r["id"] in noted else f"- {bot_name(r['id'])} ({TITLE.get(r['species'], r['species'])})" for r in top] + \
               ["", "## Related", "", f"- [[{gen_note(g['generation'] - 1)}]]" if g["generation"] else "- First generation", "- [[01 - Evolutionary History]]", ""]
        write(f"Generations/{gen_note(g['generation'])}.md", "\n".join(body))
    # ------------------------------------------------ dashboards and research
    head = lambda title, tags: [fm(categories=["[[Evolution]]"], updated=S["generated"], tags=["evolution"] + tags), f"# {title}", ""]  # noqa: E731
    sp_rows = sorted([s for s in S["species"] if s.get("ever")], key=lambda s: -s["median_cagr"])
    dash = head("00 - Survival Dashboard", ["dashboard"]) + [
        f"Simulated money only, {tot['start']} to {tot['end']}, real daily prices of {33} assets. Every bot starts with $100,000 and pays trading costs and operating expenses; "
        "a bot that cannot cover six months of expenses dies, and dead bots are never refunded.", "",
        "| Measure | Value |", "|---|---|",
        f"| Bots ever created | {tot['bots_created']:,} |", f"| Initial population | {tot['initial_population']:,} |", f"| Alive now | {tot['alive']:,} |",
        f"| Dead (bankrupt + eliminated) | {tot['dead']:,} ({tot['bankrupt']:,} + {tot['eliminated']:,}) |", f"| Survival rate | {pc(tot['survival_rate'], 0)} |",
        f"| Births per year / deaths per year | {tot['birth_rate_per_year']:.0f} / {tot['death_rate_per_year']:.0f} |",
        f"| Generations completed | {tot['generations']} |", f"| Species simulated / not simulated | {tot['species_simulated']} / {tot['species_not_simulated']} |",
        f"| Capital held by living bots | ${tot['capital_alive']:,.0f} |", f"| Bot-days simulated | {tot['bot_days_simulated']:,} |", "",
        "## Survival categories", "", "| Category | Colour | Bots |", "|---|---|---|"] + \
        [f"| {k} | {S['colors'][k]} | {v:,} |" for k, v in cat.items()] + ["", "## Population over time", "", "| Date | Alive | Dead (cumulative) | Ever created |", "|---|---|---|---|"] + \
        [f"| {p['date']} | {p['alive']:,} | {p['dead']:,} | {p['ever']:,} |" for p in S["population"][::8]] + \
        ["", f"**Most profitable species** (median annual return): {', '.join(f'[[{TITLE[k]}]]' for k in S['most_profitable_species'])}",
         f"**Most resilient species** (survival rate): {', '.join(f'[[{TITLE[k]}]]' for k in S['most_resilient_species'])}", "",
         "## Best bots (living, 4+ years, by survival score)", "", "| Bot | Species | Annual return | Sharpe | Worst fall | Score |", "|---|---|---|---|---|---|"] + \
        [f"| [[{bot_name(r['id'])}]] | {r['title']} | {pc(r['cagr'])} | {f2(r['sharpe'])} | {pc(r['maxdd'])} | {r['score']:.3f} |" for r in S["best"][:15]] + \
        ["", "## Worst bots", "", "| Bot | Species | Annual return | Worst fall | Status |", "|---|---|---|---|---|"] + \
        [f"| [[{bot_name(r['id'])}]] | {r['title']} | {pc(r['cagr'])} | {pc(r['maxdd'])} | {r['category']} |" for r in S["worst"][:10]] + \
        ["", "## Computing", "", f"Simulation {S['compute']['simulation_wall_s']} s and analysis {S['compute']['analysis_wall_s']} s on {S['compute']['cpu_cores']} CPU cores; "
         f"database {S['compute']['db_mb']} MB; {S['compute']['llm_calls']} language-model calls; API cost $0.", "",
         "## Dashboards", "", "- [[01 - Evolutionary History]]", "- [[02 - Financial Genetics]]", "- [[03 - Strategy Performance]]", "- [[04 - Risk]]",
         "- [[05 - Research Findings]]", "- [[06 - False Intelligence Audit]]", "- [[07 - Market Regimes]]", "- [[08 - Graveyard]]", "- [[09 - Hierarchy]]"] \
        + (["- [[10 - Robustness]]"] if (ROOT / "state" / "evolution_robustness.json").exists() else []) \
        + (["- [[11 - Family Ranking]]"] if S.get("ranking") else []) \
        + (["- [[12 - Day-Trading Ecosystem]]"] if (ROOT / "state" / "daytrade_ecosystem.json").exists() else []) + [""]
    write("00 - Survival Dashboard.md", "\n".join(dash))
    hist = head("01 - Evolutionary History", ["dashboard"]) + ["| Generation | Born | Bots | Hybrids | Alive now | Survival | First 2 years (median) | Incumbents, same 2 years |", "|---|---|---|---|---|---|---|---|"] + \
        [f"| [[{gen_note(g['generation'])}]] | {g['born']} | {g['bots']:,} | {g['hybrids']} | {g['alive_now']:,} | {pc(g['survival_rate'], 0)} | {pc(g['first_2y_median_return'])} | {pc(g.get('incumbents_same_2y'))} |" for g in S["generations"]] + \
        ["", "Each census (every two years): the dead are recorded, bots critical twice in a row are eliminated, the best 10% (by a score computed on their past only) "
         "breed into the free places (75% mutated copies, 20% hybrids of two different species, 5% brand-new experimental bots). From 2017 nothing is bred: that period is the sealed test.", "",
         "| Census | Alive | Died since last | Ever created |", "|---|---|---|---|"] + [f"| {c['date']} | {c['alive']:,} | {c['died']:,} | {c['total_ever']:,} |" for c in S["census"]] + ["", "Related: [[00 - Survival Dashboard]] · [[02 - Financial Genetics]]", ""]
    write("01 - Evolutionary History.md", "\n".join(hist))
    gen = head("02 - Financial Genetics", ["dashboard"]) + [
        f"Each child is compared with its own parent over the same two years after birth (same market, so the comparison is fair). "
        f"Correlation between parent and child returns over that window (a heritability proxy): **{f2(S['heritability'])}**. "
        f"Hybrid children: {S['hybrid_children']:,}; share that beat their first parent: {pc(S['hybrids_beat_parent'], 0) if S['hybrids_beat_parent'] is not None else '—'}.", "",
        "| Mutated gene | Children | Beat their parent | Median difference |", "|---|---|---|---|"] + \
        [f"| {r['gene']} | {r['children']:,} | {pc(r['beat_parent'], 0)} | {pc(r['median_diff'])} |" for r in S["mutations"]] + \
        ["", "A share near 50% means the mutation did no better than chance.", "", "Related: [[01 - Evolutionary History]] · [[05 - Research Findings]]", ""]
    write("02 - Financial Genetics.md", "\n".join(gen))
    perf = head("03 - Strategy Performance", ["dashboard"]) + ["| Species | Bots ever | Alive | Survival | Elite | Median annual return | Median Sharpe | Median worst fall |", "|---|---|---|---|---|---|---|---|"] + \
        [f"| [[{s['title']}]] | {s['ever']:,} | {s['alive']:,} | {pc(s['survival_rate'], 0)} | {s['elite']} | {pc(s['median_cagr'])} | {f2(s['median_sharpe'])} | {pc(s['median_maxdd'])} |" for s in sp_rows] + \
        ["", "Not simulated (no point-in-time data, so no bots rather than invented ones): " + ", ".join(f"[[{TITLE[k]}]]" for k in NOT_SIMULATED), "",
         f"Benchmark: the S&P 500 fund returned {pc(S['benchmarks']['sp500_cagr_full'])} a year over the whole period with no costs; "
         f"paying the median bot's ${S['benchmarks']['median_bot_expense_month']:,.0f} a month in expenses, $100,000 would have become ${S['benchmarks']['sp500_with_median_expenses_final']:,.0f}.", "",
         "Related: [[07 - Market Regimes]] · [[00 - Survival Dashboard]]", ""]
    write("03 - Strategy Performance.md", "\n".join(perf))
    gy = S["graveyard"]
    risk = head("04 - Risk", ["dashboard"]) + [f"Endangered now (struggling or critical): {S['groups']['Endangered (struggling or critical)']:,} bots. "
        f"Bankrupt: {cat['Bankrupt']:,}. Eliminated: {cat['Eliminated']:,}.", "", "## What killed them", "", "| Reason | Dead bots |", "|---|---|"] + \
        [f"| {k} | {v:,} |" for k, v in sorted(gy["reasons"].items(), key=lambda x: -x[1])] + \
        ["", "The score penalises average gross exposure above 1.5x, concentration (one asset dominating), a worst fall beyond -50%, and gains that came mostly from the best three months.", "",
         "Related: [[08 - Graveyard]] · [[00 - Survival Dashboard]]", ""]
    write("04 - Risk.md", "\n".join(risk))
    rg = S["regimes"]
    keys = [s["key"] for s in sp_rows]
    reg = head("07 - Market Regimes", ["dashboard"]) + ["Average monthly return of each species' living bots in each kind of market (labels are for research only; no bot ever sees them).", "",
        "| Regime | Months | S&P 500 | Best species | Worst species |", "|---|---|---|---|---|"]
    for k, v in sorted(rg.items()):
        vals = sorted([(kk, x) for kk, x in v["species"].items() if x is not None], key=lambda z: -z[1])
        if not vals:
            continue
        reg.append(f"| {k} | {v['months']} | {pc(v['sp500'], 2)} | [[{TITLE[vals[0][0]]}]] {pc(vals[0][1], 2)} | [[{TITLE[vals[-1][0]]}]] {pc(vals[-1][1], 2)} |")
    reg += ["", "Recessions use NBER dates; inflation means US consumer prices up more than 4% a year; crisis and bubble periods are fixed date ranges listed in evolution/analysis.py.", "",
            "Related: [[03 - Strategy Performance]] · [[05 - Research Findings]]", ""]
    write("07 - Market Regimes.md", "\n".join(reg))
    dead_by_sp = con.execute("select species, count(*) n, avg(age_years) a from graveyard group by species order by n desc").fetchall()
    gv = head("08 - Graveyard", ["dashboard"]) + [f"Every eliminated bot is kept in `evolution/ecosystem.db` (table `graveyard`, {tot['dead']:,} rows) with its strategy, history and causes of failure, "
        "and is used as research data.", "", "| Species | Dead | Average age at death (years) |", "|---|---|---|"] + \
        [f"| [[{TITLE.get(r['species'], r['species'])}]] | {r['n']:,} | {r['a']:.1f} |" for r in dead_by_sp] + \
        ["", "## Market at the time of death", "", "| Regime | Deaths |", "|---|---|"] + [f"| {k} | {v:,} |" for k, v in sorted(gy["regimes"].items(), key=lambda x: -x[1])] + \
        ["", "Related: [[04 - Risk]] · [[05 - Research Findings]]", ""]
    write("08 - Graveyard.md", "\n".join(gv))
    cg = au.get("control_group") or {}
    aud = head("06 - False Intelligence Audit", ["dashboard", "audit"]) + [
        "| Safeguard | How | Result |", "|---|---|---|",
        "| Look-ahead prevention | Decisions at the close of day t earn day t+1; indicators use data up to t; a test changes all prices after a date and checks nothing before it changes | test passes |",
        "| Walk-forward | Parents are chosen on their past only; children trade only after birth | built in |",
        f"| Untouched evaluation data | Nothing bred after 2016; candidates frozen on {au.get('freeze_date')} using data before it; 2017 onward only measures them | {ho.get('candidates', 0)} candidates |",
        f"| Multiple testing | Benjamini-Hochberg at 10% false discoveries, then a deflated Sharpe ratio counting all {au.get('trials') or 0:,} bots ever tried | {au.get('bh_significant')} significant, {au.get('dsr_above_95')} above 95% |",
        f"| Luck control group | {cg.get('random_traders', 0):,} random traders (no information) put through the same candidate test | {cg.get('pass_candidate_test', '—')} passed ({pc(cg.get('pass_rate'), 0)}); {pc(cg.get('share_significant_uncorrected'), 0)} looked significant before correction |",
        f"| Overfitting | Does a high score predict the next two years? Rank correlation per census | {', '.join(f2(p['rank_corr']) for p in S['persistence'])} |",
        f"| Monte Carlo | 5,000 ten-year paths from 12-month blocks of the diversified candidates' pre-2017 returns | {pc((ho.get('monte_carlo') or {}).get('p_loss_10y'), 0)} chance of losing money |",
        f"| Realistic costs | Spread and slippage by asset class (1-4 bp), $1 commission per asset traded, 1% a year to short, T-bill + 1% to borrow, monthly operating expenses | median ${S['benchmarks']['median_bot_expense_month']:,.0f} a month |",
        "| Reproducibility | Fixed random seed, checkpoint after every census, resume tested including a crash right after a census ([[A checkpoint must be saved after the step it records]]) | tests pass; a second seed agrees ([[10 - Robustness]]) |",
        "| Survivorship bias | Every dead bot is kept and counted | the asset list itself is funds that still exist today (a known bias, see limitations) |", "",
        "## The sealed test (2017 onward)", ""]
    if ho:
        aud += [f"{ho['candidates']} candidates chosen with data up to {au.get('freeze_date')}. From {ho['from']} to {ho['to']}: {ho['survived']} survived, {ho['positive']} made money, "
                f"median {pc(ho['median_cagr'])} a year (they had {pc(ho['pre_median_cagr'])} before), median Sharpe {f2(ho['median_sharpe'])}. "
                f"The S&P 500 fund made {pc(ho['sp500_cagr'])} a year ({pc(ho['sp500_cagr_with_costs'])} after the same expenses): "
                f"{ho['beat_sp500']} candidates beat it before costs were matched, {ho['beat_sp500_with_same_costs']} beat it after.", "",
                f"A diversified set of 10 low-correlation candidates (chosen before 2017; average correlation {f2(ho['diversified10']['avg_abs_corr'])}): "
                f"before 2017 {pc(ho['diversified10']['pre']['cagr'])} a year, Sharpe {f2(ho['diversified10']['pre']['sharpe'])}; "
                f"2017 onward {pc(ho['diversified10']['holdout']['cagr'])} a year, Sharpe {f2(ho['diversified10']['holdout']['sharpe'])}.", "",
                f"Near-duplicates among candidates (monthly correlation above 0.9 with another candidate): {ho['near_duplicates']}.", "",
                "| Bot | Species | Before 2017 | 2017 onward | Sharpe after | Worst fall after |", "|---|---|---|---|---|---|"] + \
               [f"| [[{bot_name(r['id'])}]] | {TITLE.get(r['species'], r['species'])} | {pc(r['pre_cagr'])} | {pc(r['hold_cagr'])} | {f2(r['hold_sharpe'])} | {pc(r['hold_maxdd'])} |" for r in ho["rows"][:20]]
    aud += ["", "## Limitations", "",
            "- Assets are 33 funds, futures and currencies that still exist; funds that closed are missing (asset survivorship bias). Sector and style mutual funds stand in for ETFs before ETFs existed.",
            "- Earnings, news and fundamental species are not simulated: there is no point-in-time data for them here. Value and sentiment are price and VIX proxies.",
            "- Currency bots earn spot moves only (no interest carry); gold uses front-month futures prices; mutual funds are traded at their daily close as if they were ETFs.",
            "- Daily closes only: no intraday prices, no order book, market impact is not modelled beyond the cost per unit traded (all bots are small).",
            ("- Checked against a second random seed and a 100,000-bot run: see [[10 - Robustness]]." if (ROOT / "state" / "evolution_robustness.json").exists()
             else "- One run with one random seed. A second seed would show how much of the result is the luck of the starting population."), "",
            "Related: [[05 - Research Findings]] · [[00 - Survival Dashboard]] · [[A rule picked from many tests will do worse live]]", ""]
    write("06 - False Intelligence Audit.md", "\n".join(aud))
    pers = S["persistence"]
    neg = [p for p in pers if p["rank_corr"] < 0]
    mut = S["mutations"]
    beat = [r["beat_parent"] for r in mut if r["children"] >= 30]
    shorts = next((x for x in S["species"] if x["key"] == "shortseller"), {})
    wl = ho.get("tier") == "watchlist"
    rf = head("05 - Research Findings", ["dashboard", "research"]) + [
        "> [!warning] Simulated money only. These are findings about a simulation on historical prices, not trading advice.", "",
        "## 1. No bot passed the strict test",
        f"At the freeze ({au.get('freeze_date')}), {au.get('bh_significant'):,} of {au.get('evaluated_at_freeze'):,} bots looked significant after the Benjamini-Hochberg correction. "
        f"But {au.get('trials'):,} bots had been tried, and once that is counted (deflated Sharpe ratio) the best bot scored {pc(au.get('max_dsr_at_freeze'), 0)}, short of the 95% bar. "
        "So the strict candidate list is empty. With this many tries, a Sharpe ratio near 1 over 20 years is what the luckiest bots would show anyway.", ""]
    if ho:
        rf += ["## 2. The best-looking bots halved in the sealed test",
               ("Because no bot passed, a watchlist was fixed before 2017 was looked at: the 20 best-scoring bots that did pass Benjamini-Hochberg. " if wl else "")
               + f"Before 2017 they made {pc(ho['pre_median_cagr'])} a year (median). From 2017 to {ho['to'][:4]} they made {pc(ho['median_cagr'])}: all {ho['survived']} survived and "
               f"{ho['positive']} made money, but only {ho['beat_sp500_with_same_costs']} beat simply holding the S&P 500 fund ({pc(ho['sp500_cagr'])} a year). "
               f"A diversified 10 of them went from a Sharpe of {f2(ho['diversified10']['pre']['sharpe'])} to {f2(ho['diversified10']['holdout']['sharpe'])}.", "",
               f"The Monte Carlo on their pre-2017 returns gave a {pc(ho['monte_carlo']['p_loss_10y'], 0)} chance of losing money over 10 years. That number is too comfortable: "
               "the resampled history cannot contain the decay that selection causes.", ""]
    rf += ["## 3. Random traders look skilled without correction",
           f"{cg.get('random_traders', 0):,} bots that pick random weights at every rebalance: none died, median Sharpe {f2(cg.get('median_sharpe'))}, best {f2(cg.get('best_sharpe'))}. "
           f"{pc(cg.get('share_significant_uncorrected'), 0)} of them were 'significant' at p < 0.05 because owning assets earns the market's return; after correction {pc(cg.get('share_bh_significant'), 0)}. "
           f"The best random trader scored {pc(cg.get('best_dsr'), 0)} on the deflated Sharpe test against {pc(au.get('max_dsr_at_freeze'), 0)} for the best bot: "
           f"selection found something better than chance, though part of the gap is only that the best of {au.get('evaluated_at_freeze'):,} bots is drawn from a bigger pool than the best of {cg.get('random_traders', 0):,}. Either way it is not enough to clear the 95% bar.", "",
           "## 4. Rankings hold in calm markets and break in crashes",
           f"A bot's score predicted its next two years in {len(pers) - len(neg)} of {len(pers)} windows (rank correlation up to {f2(max(p['rank_corr'] for p in pers))}). "
           "It failed in " + ", ".join(f"{p['from'][:4]}-{p['to'][:4]} ({f2(p['rank_corr'])})" for p in neg) + ": the windows of the dot-com crash and the financial crisis.", "",
           "## 5. Expenses kill more bots than markets",
           f"All {tot['dead']:,} deaths were eliminations after two censuses below 60% of starting capital; no bot went fully broke. "
           f"For {gy['reasons'].get('markets were not the problem: costs and expenses ate it', 0):,} of them the markets were not the problem: trading costs and operating expenses ate the capital.", "",
           "## 6. Mutations usually make things worse",
           f"Mutated children beat their own parent over the same two years only {pc(min(beat), 0)}-{pc(max(beat), 0)} of the time, depending on the gene. "
           f"Hybrids beat their first parent {pc(S['hybrids_beat_parent'], 0)} of the time. Parent and child returns are strongly linked (correlation {f2(S['heritability'])}): "
           "the population inherits well and improves slowly, mostly by the weak dying.", "",
           "## 7. The best species are hindsight",
           "The most profitable species (" + ", ".join(TITLE[k] for k in S["most_profitable_species"][:3]) + ") bet on the sectors that won from 1995 to 2026. "
           "The asset list was chosen today, so this partly measures that choice, not the bots' skill.", "",
           "## 8. Crash insurance has a price",
           f"Short sellers had the best months in crashes and liquidity crises (see [[07 - Market Regimes]]), but their median Sharpe over a whole life was {f2(shorts.get('median_sharpe'))}.", "",
           *(["## 9. The same in every run",
              "A second random seed and a run ten times the size gave the same answers: no bot passed the deflated Sharpe bar, the best 20 picked before 2017 "
              "roughly halved afterwards and lost to the S&P 500, rankings broke in the same two crashes, and costs killed most of the dead. See [[10 - Robustness]].", ""]
             if (ROOT / "state" / "evolution_robustness.json").exists() else []),
           "## What this means for the trading bots",
           "Nothing here is adopted. The [[Every trading idea is logged before it is tested|hypothesis ledger]] records the watchlist as a dead idea: it lost to the index after costs. "
           "Any future candidate would need to pass the deflated Sharpe bar and then the same breaker tests as every other idea.", "",
           "Related: [[06 - False Intelligence Audit]] · [[A rule picked from many tests will do worse live]] · [[00 - Survival Dashboard]]", ""]
    write("05 - Research Findings.md", "\n".join(rf))
    groups = S["groups"]
    hier = head("09 - Hierarchy", ["dashboard"]) + ["| Group | Bots | Where |", "|---|---|---|"] + [f"| {k} | {v:,} | `evolution/ecosystem.db` |" for k, v in groups.items()] + \
        ["", "| Department | What it does | Note |", "|---|---|---|",
         "| Strategy researchers | Compare species, find what keeps working | [[03 - Strategy Performance]] |",
         "| Risk management | Drawdowns, leverage, concentration, causes of death | [[04 - Risk]] |",
         "| Evolutionary researchers | Inheritance, mutations, hybrids, generations | [[02 - Financial Genetics]] |",
         "| Market regime specialists | Which species hold up in which markets | [[07 - Market Regimes]] |",
         "| Independent auditors | Multiple testing, luck control group, sealed test, overfitting | [[06 - False Intelligence Audit]] |", "",
         "Bots that pass the sealed test become research candidates for the trading bots: they are recorded in the [[Every trading idea is logged before it is tested|hypothesis ledger]] "
         "and go through the same breaker tests before the owner would ever consider one.", "", "Related: [[00 - Survival Dashboard]]", ""]
    write("09 - Hierarchy.md", "\n".join(hier))
    rob = ROOT / "state" / "evolution_robustness.json"
    if rob.exists():
        R = json.loads(rob.read_text())["runs"]
        n = lambda v: "—" if v is None else f"{v:,}"  # noqa: E731
        cols = " | ".join(f"{r['label']} (seed {r['seed']})" for r in R)
        line = lambda label, f: f"| {label} | " + " | ".join(f(r) for r in R) + " |"  # noqa: E731
        rb = head("10 - Robustness", ["dashboard", "audit"]) + [
            "The same engine, rules and prices, run again with a different random starting population and at ten times the size. "
            "A finding that shows up in only one run is luck of that run, not a property of the markets or the rules.", "",
            f"| Measure | {cols} |", "|---" * (len(R) + 1) + "|",
            line("Engine version", lambda r: r.get("version") or "earlier version (no taxes)"),
            line("Best 3 families, walk-forward (before tax)", lambda r: ", ".join(TITLE.get(k, k) for k in (r.get("picks_pre_tax") or [])) or "not ranked in this version"),
            line("Best 3 families, walk-forward (after tax)", lambda r: ", ".join(TITLE.get(k, k) for k in (r.get("picks_after_tax") or [])) or "not ranked in this version"),
            line("Bots at the start", lambda r: n(r["initial"])), line("Bots ever created", lambda r: n(r["created"])),
            line("Alive / dead", lambda r: f"{n(r['alive'])} / {n(r['dead'])}"), line("Survival", lambda r: pc(r["survival"], 0)),
            line("Generations", lambda r: str(r["generations"])),
            line("Significant before counting all tries (Benjamini-Hochberg)", lambda r: f"{n(r['bh_significant'])} of {n(r['evaluated'])}"),
            line("Passed the deflated Sharpe bar (95%)", lambda r: f"{n(r['dsr_above_95'])} (best {pc(r['max_dsr'], 0)})"),
            line("Watchlist (20 best, chosen before 2017): before 2017", lambda r: pc(r["watch_pre"])),
            line("Watchlist: 2017 to 2026", lambda r: pc(r["watch_hold"])),
            line("S&P 500 fund, 2017 to 2026", lambda r: pc(r["sp500_hold"])),
            line("Watchlist bots that beat it", lambda r: f"{r['beat_sp500']} of {r['watch_n']}"),
            line("Diversified 10: Sharpe before → after", lambda r: f"{f2(r['div_pre_sharpe'])} → {f2(r['div_hold_sharpe'])}"),
            line("Score predicted the next 2 years", lambda r: f"{r['persist_pos']} of {r['persist_n']} windows (failed {', '.join(r['persist_neg'])})"),
            line("Parent-child return correlation", lambda r: f2(r["heritability"])),
            line("Mutated children that beat their parent", lambda r: f"{pc(r['mut_beat_min'], 0)}-{pc(r['mut_beat_max'], 0)}"),
            line("Hybrids that beat their first parent", lambda r: pc(r["hybrids_beat_parent"], 0)),
            line("Most profitable species", lambda r: ", ".join(TITLE.get(k, k) for k in r["profitable"])),
            line("Random traders significant before / after correction", lambda r: "not run" if r["random_sig_uncorrected"] is None else f"{pc(r['random_sig_uncorrected'], 0)} / {pc(r['random_sig_corrected'], 0)}"),
            line("Best deflated Sharpe: bots / random traders", lambda r: f"{pc(r['max_dsr'], 0)} / {pc(r.get('random_best_dsr'), 0)}"),
            line("Deaths where costs, not markets, were the problem", lambda r: f"{n(r['deaths_from_costs'])} of {n(r['dead'])}"),
            line("Simulation time / peak memory", lambda r: f"{r['sim_seconds']:,} s / {r['run_peak_gb'] or '—'} GB" if r.get("sim_seconds") else "—"),
            line("Bot-days simulated", lambda r: n(r["bot_days"])), "",
            "The 100,000-bot column is the earlier engine (27 species, 2 Dec 2026): it has no RSI, stochastic, MACD, Rip Van Winkle, "
            "tax-loss harvester or live-CORE species, no after-tax book and no walk-forward family ranking, so it cannot confirm or "
            "contradict the picks. The two 10,000-bot runs use the current engine.", "",
            "Set-up differences: the two 10,000-bot runs could grow to 15,000 bots alive; the 100,000-bot run started at its cap of 100,000, so new bots only replaced "
            "dead ones and up to 10,000 were born per census. Its random-trader control group (20,000 traders) was run afterwards as a separate step.", "",
            "Only the main run feeds the other dashboards and the bot notes. The extra runs stay in `evolution/runs/<seed>/` (not committed).", "",
            "Related: [[06 - False Intelligence Audit]] · [[05 - Research Findings]] · [[00 - Survival Dashboard]]", ""]
        write("10 - Robustness.md", "\n".join(rb))
    fr = family_ranking_note(S, head)
    if fr:
        write("11 - Family Ranking.md", fr)
    dt = daytrade_note(head)
    if dt:
        write("12 - Day-Trading Ecosystem.md", dt)
    con.close()
    return len(list(OUT.rglob("*.md")))


if __name__ == "__main__":
    print(build(), "notes written to Evolution/")
