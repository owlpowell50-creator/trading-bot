"""Write the vault page "24 - What Works and What We Have Disproven.md" from the research index, and from nothing else.

The page answers, for a reader who has not followed the research: what has passed the evidence bar, what came closest
and by how much it missed, what is disproven and why, what has never been tested, where the registries contradict each
other, whether the registries are intact, and how to check a new idea before testing it.

Every figure and every reason on the page is copied from a registry record through tools/research_index.py. This file
holds no numbers of its own and decides nothing: "passed" appears only when a registry says so, and the ledger's
"alive" is shown as the owner's mark. It reads only; it never trades and is not wired into either bot.

  python -m tools.what_works        rewrite the note (run it after the registries change; nothing schedules it)
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path
from typing import List

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import research_index as RI  # noqa: E402

ROOT = RI.ROOT
NOTE = "24 - What Works and What We Have Disproven.md"
FAMILY_TITLES = {"long-term": "Long-term", "day-trading": "Day-trading", "company-research": "Company research", "mechanism": "Mechanism",
                 "system": "System: audit claims about the research machinery"}
KINDS = {"family": "walk-forward family", "combination": "combination", "model": "trained model", "passive": "passive benchmark",
         "factor": "stock factor", "current": "the bot's current rule, replayed (a reference)", "track": "walk-forward track"}
CHECKED_BY = {"learn": "bot/learn/core.py Log.verify", "fb46": "tools/fb46/common.py chain_verify", "fb71": "tools/fb71/registry.py Registry.verify",
              "none": "no hash chain in this file"}
RELATED = ("19 - Scoreboard", "21 - Best Strategies", "17 - Day Trader Research", "18 - Long-Term Research",
           "Every trading idea is logged before it is tested")
CASH_MODES = ("cash", "no-trade")


def _day(stamp) -> str:
    try:
        d = date.fromisoformat(str(stamp)[:10])
    except ValueError:
        return str(stamp or "an unrecorded date")
    return f"{d.day} {d.strftime('%b %Y')}"


def _clip(text, n: int) -> str:
    s = " ".join(str(text or "").split())
    return s if len(s) <= n else s[:n - 1].rstrip() + "…"


def _cell(text) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def _num(x) -> str:
    return "-" if not isinstance(x, (int, float)) else str(round(x, 3))


def _pct(x) -> str:
    return "-" if not isinstance(x, (int, float)) else f"{x * 100:.1f}%"


def _names(root: Path) -> set:
    root = Path(root)
    return {f.stem for d in (root, root / "Hypotheses", root / "Wiki") if d.is_dir() for f in d.glob("*.md")}


def _ref(source: str, id_: str, names: set) -> str:
    return f"[[{id_}]]" if source == "ledger" and id_ in names else f"`{id_}`"


def _stop(text: str) -> str:
    """One full stop at the end, and none after a clipped text or a sentence that already ends."""
    return text if text.endswith((".", "…", "!", "?")) else text + "."


def _line(e: dict, names: set, reason=500, evidence=350) -> str:
    out = f"- {_ref(e['source'], e['id'], names)} {_stop(_clip(e['title'], 200))}"
    if e["reason"]:                                              # a bare verdict is shown as a verdict, not as a reason
        label = "Verdict" if e["reason"] == e.get("source_status") else "Why"
        out += f" **{label}:** {_stop(_clip(e['reason'], reason))}"
    ev = " ".join(str(e["evidence"] or "").split())
    if ev.startswith(("{", "[")):                                # the record's own data, not a sentence
        out += f" **Recorded data:** `{_clip(ev, 220).replace('`', chr(39))}`"
    elif ev:
        out += f" **Evidence:** {_stop(_clip(ev, evidence))}"
    return out + (f" *({e['evidence_at']})*" if e["evidence_at"] else "")


def _folded(kind: str, title: str, lines: List[str]) -> List[str]:
    return [f"> [!{kind}]- {title}"] + [f"> {l}" for l in lines] + [""]


def render(index: dict, root: Path = ROOT) -> str:
    names, entries, t = _names(root), index["entries"], index["trials"]
    by_status = {}
    for e in entries:
        by_status.setdefault(e["status"], []).append(e)
    passed, adopted, rejected = by_status.get("passed", []), by_status.get("adopted", []), RI.failures(index)
    comps = [e for e in entries if e["source"] == "fb40" and e["kind"] == "competition_result"]
    bar, policy = index.get("bar") or {}, index.get("policy") or {}
    bad = {k: g for k, g in index["integrity"].items() if g["status"] in ("broken", "missing")}
    unverified = {k: g for k, g in index["integrity"].items() if g["status"] == "unknown"}
    in_cash = bool(policy) and all(p.get("mode") in CASH_MODES for p in policy.values())
    modes = " and ".join(f"{b} `{p.get('mode')}`" for b, p in policy.items())
    since = sorted({_day(p.get("since")) for p in policy.values()})
    updated = max([str(e["updated"])[:10] for e in entries if e["updated"]] or [""])

    L = ["---", "type: research", "categories:", '  - "[[Research]]"', '  - "[[Decisions]]"', f"updated: {updated}",
         "generated: tools/what_works.py", "sources:"] + [f"  - {f}" for f in index["sources"].values()] + \
        ["tags:", "  - trading-bot", "  - research", "---", "", f"# {NOTE[:-3]}", "",
         f"What {len(entries)} recorded research entries in {len(index['sources'])} registries say, as of {_day(updated)}. Every figure and every "
         "reason below is copied from a registry record by `tools/what_works.py`; nothing on this page is a new result or a new verdict.", ""]

    if bad:
        L += ["> [!danger] A registry does not match its hash chain"] + \
             [f"> `{g['file']}`: {RI.integrity_text(g)} ({g['detail']}). Its entries below cannot be trusted until this is explained." for g in bad.values()] + [""]
    if unverified:
        L += ["> [!warning] A registry could not be verified"] + [f"> `{g['file']}`: {g['detail']}. Unknown is not ok." for g in unverified.values()] + [""]

    if passed:
        L += [f"> [!success] {len(passed)} entr{'y is' if len(passed) == 1 else 'ies are'} recorded as passed by a registry",
              "> " + "; ".join(f"`{e['id']}` ({index['labels'][e['source']]})" for e in passed) + ". See the first section.", ""]
    else:
        L += ["> [!failure] Nothing has passed the evidence bar",
              f"> No registry records a strategy as passing. {len(comps)} competitions were run and "
              f"{sum(1 for c in comps if c['status'] == 'rejected')} of them list no eligible track."]
        if bar.get("text"):
            L += [f"> The bar, quoted from the registry record `{bar['from']}`: \"{_clip(bar['text'], 400)}\""]
        if in_cash and comps and all(c["status"] == "rejected" for c in comps):
            L += [f"> Both bots are in cash because no candidate met the bar: {modes} since {' / '.join(since)} (`{RI.POLICY}`)."]
        L += [""]
    if policy and not (in_cash and not passed):
        L += [f"Paper policy on record (`{RI.POLICY}`): {modes}.", ""]

    # ---------------------------------------------------------------------------------------- passed
    L += ["## What has passed the evidence bar", ""]
    if passed:
        for e in passed:
            tracks = [c["name"] for c in index["candidates"] if c["in"] == e["id"] and c["eligible"]]
            L += [f"- `{e['id']}` {_clip(e['title'], 200)}: {e['source_status']}" + (f" ({'; '.join(tracks)})" if tracks else "")
                  + f". This is recorded by the registry ({e['evidence_at']}), not judged by this page."]
    else:
        L += ["Nothing. No competition lists an eligible track, no lab experiment was promoted and no challenger was recommended."]
    L += [""]
    if policy:
        L += ["The paper policy in force, in the policy record's own words:", ""] + \
             [f"- {b} `{p.get('mode')}` since {_day(p.get('since'))}: {_clip(p.get('why'), 600)} (evidence: `{p.get('evidence')}`)" for b, p in policy.items()] + [""]
    if adopted:
        L += ["Marked *alive* in the ledger. That is the owner's mark of an adopted rule, not a test result, and this page does not turn it into one:", ""] + \
             [f"- {_ref(e['source'], e['id'], names)} {_stop(_clip(e['title'], 200))} Recorded reason: {_stop(_clip(e['reason'], 300))} Recorded evidence: {_stop(_clip(e['evidence'], 300))}"
              for e in adopted] + [""]
    supported = by_status.get("supported", [])
    if supported:
        L += [f"{len(supported)} mechanism tests and audits are recorded as supported (listed under *Open or without a verdict*). A supported mechanism "
              "is a finding about companies or about the research records; it is not a trading rule that met the bar.", ""]

    # ---------------------------------------------------------------------------------------- closest
    L += ["## Closest candidates", ""]
    near = [c for c in index["candidates"] if not c["eligible"]][:12]
    need = bar.get("deflated_sharpe_min")
    if near:
        L += ["Every track a competition scored, nearest to the bar first. Each number is the competition record's own; the bar is the "
              "deflated Sharpe test quoted at the top of this page.", "",
              "| Track | What it is | Scored in | Sharpe | Deflated Sharpe | Bar | Short by | Worst fall |", "|---|---|---|---|---|---|---|---|"]
        for c in near:
            gap = "-"
            if isinstance(need, (int, float)) and isinstance(c["deflated_sharpe"], (int, float)):
                gap = _num(need - c["deflated_sharpe"]) if c["deflated_sharpe"] < need else "met this test, not eligible"
            L += [f"| {_cell(c['name'])} | {KINDS.get(c['kind'], c['kind'])} | `{c['in']}` | {_num(c['sharpe'])} | {_num(c['deflated_sharpe'])} | "
                  f"{_num(need)} | {gap} | {_pct(c['maxdd'])} |"]
        L += [""]
        if bar.get("standard"):
            L += _folded("info", f"The whole standard a track has to meet, in the words of `{bar['from']}`",
                         [f"- {_cell(k.replace('_', ' '))}: {_clip(v, 400)}" for k, v in bar["standard"].items()])
    else:
        L += ["No competition has scored a track.", ""]
    testing = by_status.get("testing", [])
    if testing:
        L += ["Still marked as under test in their registry, with their own recorded numbers:", ""] + \
             [_line(e, names, 400, 300).replace("**Why:**", f"**{e['source_status']}:**", 1) for e in testing] + [""]

    # ---------------------------------------------------------------------------------------- disproven
    L += [f"## What is disproven ({len(rejected)} entries)", "",
          "Rejected by the registry that holds the entry: the idea failed the test its registry set. Some were shown to lose or to be "
          "a data error; others only did not clear a bar, which is weaker than being shown false. Neither is traded, and neither is "
          "retested without a new reason. The reason and the evidence are that record's own words, shortened where long; "
          "the place in brackets is where the full record is.", ""]
    for fam in RI.FAMILIES:
        got = [e for e in rejected if e["family"] == fam]
        if not got:
            continue
        L += [f"### {FAMILY_TITLES[fam]} ({len(got)})", ""]
        for src in index["sources"]:
            mine = [e for e in got if e["source"] == src]
            if not mine:
                continue
            lines = [_line(e, names) for e in mine]
            L += (lines + [""]) if len(mine) <= 3 else _folded("failure", f"{index['labels'][src]}: {len(mine)} rejected", lines)

    # ---------------------------------------------------------------------------------------- never tested
    waiting = by_status.get("idea", []) + by_status.get("registered", [])
    L += [f"## Ideas never tested ({len(waiting)})", "", "Written down, with no test result in any registry.", ""]
    for src in index["sources"]:
        mine = [e for e in waiting if e["source"] == src]
        if not mine:
            continue
        groups = {}
        for e in mine:
            head, sep, tail = e["title"].partition(": ")
            key = head if sep and e["kind"] == "idea" and src == "fb70" else None
            groups.setdefault(key, []).append((e, tail if key else e["title"]))
        lines = []
        for key, items in groups.items():
            if key:
                lines.append(f"- {key} ({len(items)}): " + "; ".join(f"`{e['id']}` {_clip(tail, 60)}" for e, tail in items))
            else:
                lines += [f"- `{e['id']}` {_clip(title, 200)} ({e['source_status']})" for e, title in items]
        L += (lines + [""]) if len(lines) <= 4 else _folded("todo", f"{index['labels'][src]}: {len(mine)} waiting", lines)

    # ---------------------------------------------------------------------------------------- open
    open_ = by_status.get("tested", []) + supported
    L += [f"## Open or without a verdict ({len(open_)})", "",
          "Ran and gave a result that is neither a pass nor a rejection: descriptive runs, inconclusive tests, and mechanism or audit verdicts.", ""]
    for src in index["sources"]:
        mine = [e for e in open_ if e["source"] == src]
        if mine:
            lines = [f"- `{e['id']}` {_clip(e['title'], 160)}: {_clip(e['source_status'], 160)}" for e in mine]
            L += (lines + [""]) if len(lines) <= 4 else _folded("info", f"{index['labels'][src]}: {len(mine)}", lines)

    # ---------------------------------------------------------------------------------------- contradictions
    cons = index["contradictions"]
    L += [f"## Contradictions to resolve ({len(cons)})", "",
          "Places where the registries disagree with themselves or with each other. They are listed as found and not resolved here: each needs "
          "a decision by whoever owns the record.", ""]
    L += [f"- **{c['kind']}**: " + ", ".join(_ref(s, i, names) for s, i in c["sides"]) + ". " + _clip(c["detail"], 700).replace("….", "…") for c in cons] or ["None found."]
    L += [""]

    # ---------------------------------------------------------------------------------------- how much
    bots = t["by_unit"].get("bot", 0)
    lead = "at least " if index["known_gaps"] else ""
    L += ["## How much has been tried", "",
          f"The registries hold {lead}{t['total']:,} trials" + ("" if t["complete"] else " (INCOMPLETE: a registry is missing or its chain is broken)")
          + f", of which {bots:,} simulated bots in the evolution runs and {t['total'] - bots:,} other configurations, tracks and statistical tests. "
          "A trial held by two registries is counted once. A deflated Sharpe ratio can use the family's count or the global one.", "",
          "| Family | Entries | Trials |", "|---|---|---|"]
    L += [f"| {FAMILY_TITLES[f].split(':')[0]} | {index['families'][f]} | {t['by_family'][f]:,} |" for f in RI.FAMILIES]
    L += ["", "| Registry | File | Entries | Trials | How a trial is counted |", "|---|---|---|---|---|"]
    L += [f"| {index['labels'][s]} | `{f}` | {sum(1 for e in entries if e['source'] == s)} | "
          f"{'not read' if t['by_source'][s] is None else format(t['by_source'][s], ',')} | {_cell(index['rules'][s])} |" for s, f in index["sources"].items()]
    L += [""]
    if index["known_gaps"]:
        L += ["Not counted:", ""] + [f"- {g}" for g in index["known_gaps"]] + [""]
    if index["problems"]:
        L += ["Problems reading the registries:", ""] + [f"- {p}" for p in index["problems"]] + [""]

    # ---------------------------------------------------------------------------------------- integrity
    L += ["## Integrity", "",
          "Each hash-chained registry is checked with its own verify function. *not chained* means a plain file in which an edit leaves no "
          "trace; *unknown* means the check could not run and is never treated as ok.", "",
          "| Registry | File | Chain | Records | Checked by |", "|---|---|---|---|---|"]
    L += [f"| {index['labels'][s]} | `{g['file']}` | {RI.integrity_text(g)} | {g['records'] if g['records'] is not None else '-'} | "
          f"{CHECKED_BY.get(g['scheme'], g['scheme'])} |" for s, g in index["integrity"].items()]
    L += [""]

    # ---------------------------------------------------------------------------------------- the guard
    m = RI.measure(index)
    missed = [f"`{r['query']}` against `{r['twin']}`" for r in m["rows"] if not r["caught"]]
    L += ["## Before testing a new idea", "", "```bash",
          'python -m tools.research_index check "your idea in a sentence"     # every registry',
          "python -c \"from bot import ledger; print(ledger.check('your idea'))\"   # the ledger's own rule: a dead idea is not retested",
          "```", "",
          "The first command exits 1 and prints the earlier twins, with the reason each was rejected, when a close one exists; it exits 0 "
          "when none does. It compares words, so read what it prints: a twin is a reason to read the earlier record, not a verdict.", "",
          f"Measured on the {m['pairs']} repeats the registries themselves document, it caught {m['caught']} of {m['pairs']} and missed {m['missed']}"
          + (": " + "; ".join(missed) + ". It misses a twin that shares fewer than two key words with the idea, or under a quarter of a long "
             "description's words, and one pushed out of the five printed by nearer look-alikes." if missed else ".")
          + " An idea is logged in the ledger before it is tested, and only the owner marks one alive.", ""]

    related = [r for r in RELATED if r in names]
    if related:
        L += ["## Related", ""] + [f"- [[{r}]]" for r in related] + [""]
    L += ["*Written by tools/what_works.py from the research index (tools/research_index.py). Change the registries, not this note.*", ""]
    return "\n".join(L)


def write(root: Path = ROOT) -> Path:
    path = Path(root) / NOTE
    path.write_text(render(RI.build(root), root), encoding="utf-8")
    return path


def main(argv: List[str]) -> int:
    path = write(ROOT)
    print(f"wrote {path.name}: {len(path.read_text().splitlines())} lines")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
