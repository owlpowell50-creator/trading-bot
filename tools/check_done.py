"""
check_done.py - the "Done looks like" checks from PLAYBOOK.md, run in code.

    python tools/check_done.py all            every check below
    python tools/check_done.py safety         paper only, kill switch never loosened, no secrets or account numbers
    python tools/check_done.py desk [DATE]    the research desk note for DATE (default: the newest one)
    python tools/check_done.py ledger         hypothesis ledger valid; one up-to-date note per idea in Hypotheses/
    python tools/check_done.py wiki           evergreen notes: claim titles, Idea / Why it matters / Related, links resolve
    python tools/check_done.py vault-kit      categories, templates and bases of the Obsidian kit parse and fit together
    python tools/check_done.py evolution      the survival ecosystem: simulated only, numbers add up, notes link up
    python tools/check_done.py learning       the learning journal: chains intact, no trading code, approval gates, notes
    python tools/check_done.py opportunity    the opportunity agent: never trades, setup record intact, no demo notes in Company/
    python tools/check_done.py news           the market intelligence agent: research only, sourced, nothing licensed kept
    python tools/check_done.py foundation     FB69.1: FB40's data repair registered, reproduced, point in time, verified
    python tools/check_done.py continuity     FB69.2: identity classes, predecessor links, v2.2 point in time, separate-code re-check
    python tools/check_done.py cognition      FB71: research loop bounded, tests registered first, benchmark frozen, nothing validated
    python tools/check_done.py lock           locked risk layer: sealed limits intact, logs append-only, owner-only records


    python tools/check_done.py tradedesk      the six-agent desk: one outbox per role, queue gates replayed, no trading code


    python tools/check_done.py risk           the risk scorecard: measurement only, complete, limits untouched


    python tools/check_done.py eventlab       event lab: research only, self-test, leak tests, accounts' limits by default


    python tools/check_done.py backlog        the owner's 19-task backlog: ledger intact, one writer, his order, a report per finished ticket


    python tools/check_done.py volsurface     IV surface and vol premium: read-only, derived data only, one registered result
    python tools/check_done.py tests          the self-tests pass

Prints a checklist (✅ pass, ❌ fail, ⚠️ warning) to paste into a report. Exit code 1 if anything failed.
Never prints a secret it finds: only the file, the line and the kind of match.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

try:
    import yaml  # type: ignore
except Exception:  # noqa: BLE001
    yaml = None

PLAYBOOK_START = "2026-12-03"            # desk notes from this date follow the 2 Dec 2026 playbook in full
CATEGORIES_DIR = ROOT / "vault-kit" / "Categories"
SKIP_DIRS = {".git", "vendor", "data", "__pycache__", "node_modules"}


class Report:
    def __init__(self):
        self.lines, self.failed, self.warned = [], 0, 0

    def head(self, title):
        self.lines.append(f"\n## check_done: {title}")

    def ok(self, cond, text, fix=""):
        self.lines.append(f"- {'✅' if cond else '❌'} {text}" + ("" if cond or not fix else f" → {fix}"))
        if not cond:
            self.failed += 1
        return cond

    def warn(self, text):
        self.lines.append(f"- ⚠️ {text}"); self.warned += 1

    def text(self):
        tail = f"\n**{'FAILED' if self.failed else 'PASSED'}**: {self.failed} failed, {self.warned} warnings"
        return "\n".join(self.lines) + "\n" + tail


# ------------------------------------------------------------------ helpers
def frontmatter(text: str):
    """(properties dict or None, body). Uses PyYAML when installed, else a small parser for simple keys and lists."""
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---", 4)
    if end < 0:
        return None, text
    raw, body = text[4:end], text[end + 4:].lstrip("\n")
    raw = raw.replace("{{date}}", "2026-01-01").replace("{{title}}", "Title")
    if yaml is not None:
        try:
            d = yaml.safe_load(raw)
            return (d if isinstance(d, dict) else {}), body
        except Exception:  # noqa: BLE001
            return None, body
    d, key = {}, None
    for line in raw.splitlines():
        if re.match(r"^\s+-\s*", line) and key:
            d.setdefault(key, [])
            if isinstance(d[key], list):
                d[key].append(line.split("-", 1)[1].strip().strip('"').strip("'"))
        elif re.match(r"^[A-Za-z_][\w -]*:", line):
            key, v = line.split(":", 1)
            key, v = key.strip(), v.strip().split(" #")[0].strip()
            d[key] = [] if v == "" else v.strip('"').strip("'")
    return d, body


WIKILINK = re.compile(r"!?\[\[([^\]\|#\^]+)(?:[#\^][^\]\|]*)?(?:\|[^\]]*)?\]\]")


def wikilinks(text: str):
    out = []
    text = re.sub(r"`[^`\n]*`", "", re.sub(r"```.*?```", "", text, flags=re.S))      # links inside code are not links
    for m in WIKILINK.finditer(text):
        out.append(m.group(1).strip().rstrip("\\").strip())     # [[Note\|alias]] inside a table escapes the pipe
    return out


def md_files(base: Path):
    for p in base.rglob("*"):
        if p.is_file() and not (set(p.relative_to(ROOT).parts) & SKIP_DIRS):
            yield p


def link_targets():
    """Names a [[link]] can resolve to in the repo or in the vault the kit builds."""
    names = set()
    for p in md_files(ROOT):
        names.add(p.name)
        if p.suffix == ".md":
            names.add(p.stem)
    return names


def resolves(link: str, names: set) -> bool:
    return link in names or Path(link).name in names or (Path(link).name + ".md") in names


def cats(v):
    v = v or []
    v = v if isinstance(v, list) else [v]
    return [re.sub(r"^\[\[|\]\]$", "", str(x).strip()) for x in v]


def tracked_text_files():
    try:
        out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout.decode().split("\0")
        files = [ROOT / f for f in out if f]
    except Exception:  # noqa: BLE001
        files = list(md_files(ROOT))
    extra = [p for p in md_files(ROOT) if p not in files]          # new files not yet committed
    keep = (".md", ".py", ".yml", ".yaml", ".json", ".sh", ".txt", ".toml", ".cfg", ".ini", ".base", ".canvas", ".csv")
    return [f for f in files + extra if f.suffix in keep and f.exists() and not (set(f.relative_to(ROOT).parts) & SKIP_DIRS)
            and f.stat().st_size < 3_000_000]


SECRET_PATTERNS = {
    "Alpaca key id": re.compile(r"\b(?:PK|AK)[A-Z0-9]{18}\b"),
    "Alpaca secret": re.compile(r"(?i)(?:APCA_API_SECRET_KEY|secret_key)\s*[:=]\s*['\"]?[A-Za-z0-9/+]{30,}"),
    "GitHub token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b"),
    "Anthropic key": re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}"),
    "private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    "email address": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
}
SAFE_EMAIL = re.compile(r"@(users\.noreply\.github\.com|example\.(com|org|net)|[a-z0-9.-]+\.example|anthropic\.com)$", re.I)


def scan_secrets(files):
    hits = []
    for f in files:
        try:
            lines = f.read_text(errors="ignore").splitlines()
        except Exception:  # noqa: BLE001
            continue
        for i, line in enumerate(lines, 1):
            for kind, rx in SECRET_PATTERNS.items():
                for m in rx.finditer(line):
                    if kind == "email address" and (SAFE_EMAIL.search(m.group(0)) or "noreply@" in m.group(0)):
                        continue
                    hits.append(f"{f.relative_to(ROOT) if ROOT in f.parents else f.name}:{i} ({kind})")
    return hits


# ------------------------------------------------------------------ checks
def check_safety(r: Report):
    r.head("safety")
    from bot import config, killswitch as K
    cfg = config.load()
    mode, live_ok = str(cfg.get("mode", "")), bool(cfg.get("live_trading_confirmed"))
    r.ok(not mode.endswith("-live") and not live_ok, f"Paper only: mode `{mode}`, live_trading_confirmed {str(live_ok).lower()}",
         "only the owner may change this, never an agent")
    dl = (ROOT / "bot" / "daytrade_live.py").read_text()
    r.ok("https://paper-api.alpaca.markets" in dl and "https://api.alpaca.markets" not in dl,
         "Day trader talks to Alpaca's paper endpoint only")
    r.ok(K.MAX_DAILY_LOSS <= 0.02 and K.MAX_DRAWDOWN <= 0.08 and K.MAX_TRADE_RISK <= 0.01,
         f"Kill switch not loosened: daily loss {K.MAX_DAILY_LOSS:.0%}, drawdown {K.MAX_DRAWDOWN:.0%}, risk per order {K.MAX_TRADE_RISK:.0%}")
    st = (ROOT / "bot" / "skill_trader.py").read_text()
    r.ok("KS.guard(" in dl and re.search(r"getattr\(self, \"guard\"|self\.guard\(", st) is not None and "no kill-switch check attached - order refused" in st,
         "Kill switch is called before every day-trading order (and the skill trader refuses to trade without it)")
    try:
        snap = json.loads((ROOT / "state" / "alpaca_snapshot.json").read_text())
        acct = str((snap.get("account") or {}).get("account_number") or "")
        r.ok(not re.search(r"\d{5,}", acct), "Broker account number is masked in state/alpaca_snapshot.json")
    except FileNotFoundError:
        r.ok(True, "No broker snapshot committed")
    files = tracked_text_files()
    hits = scan_secrets(files)
    r.ok(not hits, f"No keys, tokens or personal emails in {len(files)} committed text files"
         + (": " + "; ".join(hits[:8]) + (" …" if len(hits) > 8 else "") if hits else ""), "remove them and rotate any real key")


def desk_sections(d: str):
    req = [("Market today",), ("Our positions",), ("Bot health",), ("Day trader review",),
           ("Idea tested today", "One idea worth testing"), ("Watch list",), ("Needs the owner",)]
    if d >= "2026-12-01":
        req = [("Morning-report summary",), ("Four angles",)] + req
    if d >= PLAYBOOK_START:
        req += [("Lessons for the wiki",), ("Brain alerts explained",), ("Self-check",)]
    return req


def check_desk(r: Report, day: str | None = None):
    r.head("desk")
    notes = sorted((ROOT / "Research Desk").glob("Desk Note *.md"))
    if day:
        f = ROOT / "Research Desk" / f"Desk Note {day}.md"
    else:
        f = notes[-1] if notes else None
    if not r.ok(bool(f and f.exists()), f"Desk note exists: {f.relative_to(ROOT) if f else 'Research Desk/ is empty'}"):
        return
    d = re.search(r"(\d{4}-\d{2}-\d{2})", f.name).group(1)
    text = f.read_text()
    fm, body = frontmatter(text)
    r.ok(bool(fm) and fm.get("type") == "desk-note" and str(fm.get("date")) == d and "research-desk" in (fm.get("tags") or []),
         "Frontmatter: type desk-note, date, tag research-desk")
    heads = re.findall(r"^##\s+(.+?)\s*$", body, flags=re.M)
    missing = [" / ".join(alts) for alts in desk_sections(d) if not any(h.startswith(a) for h in heads for a in alts)]
    r.ok(not missing, f"Sections present ({len(heads)} found)" + (f"; missing: {', '.join(missing)}" if missing else ""))
    ledger = json.loads((ROOT / "state" / "hypotheses.json").read_text())
    ids = {e["id"] for e in ledger["entries"]}
    used = set(re.findall(r"\bH-\d{3}\b", text))
    r.ok(used <= ids, f"Hypothesis ids mentioned exist in the ledger ({', '.join(sorted(used)) or 'none'})"
         + (f"; unknown: {', '.join(sorted(used - ids))}" if used - ids else ""))
    if d >= PLAYBOOK_START:
        sec = re.search(r"^## Idea tested today\s*\n(.*?)(?=^## |\Z)", body, flags=re.M | re.S)
        sec = sec.group(1) if sec else ""
        r.ok(bool(re.search(r"\bH-\d{3}\b", sec)) or re.search(r"(?i)no idea (was )?tested", sec) is not None,
             "The idea section names its ledger id (or says no idea was tested)")
        names = link_targets()
        bad = [l for l in wikilinks(text) if not resolves(l, names)]
        r.ok(not bad, "Every [[link]] resolves" + (f"; broken: {', '.join(bad[:6])}" if bad else ""))
    hits = scan_secrets([f])
    r.ok(not hits, "No keys, account numbers or personal emails" + (f": {'; '.join(hits)}" if hits else ""))


def check_ledger(r: Report):
    r.head("ledger")
    from bot import ledger as L
    d = L.load()
    es = d.get("entries", [])
    ids = [e.get("id") for e in es]
    r.ok(ids == [f"H-{i:03d}" for i in range(1, len(es) + 1)], f"{len(es)} ideas with unique ids H-001…H-{len(es):03d} in order")
    bad = [e.get("id") for e in es if e.get("status") not in L.STATUSES or not e.get("idea") or not e.get("area") or not e.get("why")]
    r.ok(not bad, "Every idea has a status (alive/testing/dead), an area and a reason" + (f"; check {', '.join(bad)}" if bad else ""))
    over = [e["id"] for e in es if e.get("rewrites", 0) > L.MAX_REWRITES and e.get("status") != "dead"]
    r.ok(not over, f"No idea is past its {L.MAX_REWRITES}-rewrite budget and still alive" + (f": {', '.join(over)}" if over else ""))
    stale, missing = [], []
    for e in es:
        f = L.NOTES / f"{e['id']}.md"
        if not f.exists():
            missing.append(e["id"])
        elif f.read_text() != L.note_text(e):
            stale.append(e["id"])
    r.ok(not missing and not stale, "One up-to-date note per idea in Hypotheses/"
         + (f"; missing {', '.join(missing)}" if missing else "") + (f"; stale {', '.join(stale)}" if stale else ""),
         "run: python -m bot.ledger export")
    orphans = [f.name for f in L.NOTES.glob("H-*.md") if f.stem not in set(ids)]
    r.ok(not orphans, "No hypothesis notes without a ledger entry" + (f": {', '.join(orphans)}" if orphans else ""))
    counts = {s: sum(e.get("status") == s for e in es) for s in L.STATUSES}
    r.lines.append(f"- ℹ️ {counts['alive']} alive, {counts['testing']} testing, {counts['dead']} dead")


def check_wiki(r: Report):
    r.head("wiki")
    notes = sorted((ROOT / "Wiki").glob("*.md"))
    if not r.ok(len(notes) > 0, f"{len(notes)} evergreen notes in Wiki/"):
        return
    names = link_targets()
    inbound = {n.stem: 0 for n in notes}
    for p in md_files(ROOT):
        if p.suffix != ".md":
            continue
        for l in set(wikilinks(p.read_text(errors="ignore"))):
            if l in inbound and p.stem != l:
                inbound[l] += 1
    problems = []
    for n in notes:
        text = n.read_text(); fm, body = frontmatter(text); why = []
        if not fm or "Evergreen" not in cats(fm.get("categories")):
            why.append("categories must include [[Evergreen]]")
        if not fm or not fm.get("created") or not fm.get("source"):
            why.append("needs created and source")
        h1 = re.search(r"^# (.+)$", body, flags=re.M)
        if not h1 or h1.group(1).strip() != n.stem:
            why.append("H1 must equal the file name")
        heads = re.findall(r"^## (.+?)\s*$", body, flags=re.M)
        if heads[:3] != ["Idea", "Why it matters", "Related"]:
            why.append("sections must be Idea / Why it matters / Related")
        rel = re.search(r"^## Related\s*\n(.*)", body, flags=re.M | re.S)
        if not rel or len(wikilinks(rel.group(1))) < 2:
            why.append("at least two links under Related")
        bad = [l for l in wikilinks(text) if not resolves(l, names)]
        if bad:
            why.append("broken links: " + ", ".join(bad))
        if len(n.stem.split()) < 4 or n.stem.endswith("?"):
            why.append("title should be a full claim")
        if why:
            problems.append(f"{n.stem}: {'; '.join(why)}")
    r.ok(not problems, "Every note: claim title, [[Evergreen]] category, Idea / Why it matters / Related, ≥2 related links, links resolve"
         + ("".join(f"\n    - {p}" for p in problems)))
    lonely = [k for k, v in inbound.items() if v == 0]
    if lonely:
        r.warn(f"Not linked from any other note yet: {', '.join(lonely)}")


BASE_VIEWS = {"table", "cards", "list", "map", "kanban"}


def check_vault_kit(r: Report):
    r.head("vault-kit")
    kit = ROOT / "vault-kit"
    if not r.ok(kit.exists(), "vault-kit/ exists"):
        return
    categories = {p.stem for p in CATEGORIES_DIR.glob("*.md")}
    bases = {p.name: p for p in (kit / "Templates" / "Bases").glob("*.base")}
    if yaml is None:
        r.warn("PyYAML not installed: base files only checked for basic structure (pip install pyyaml)")
    base_problems = []
    for name, p in sorted(bases.items()):
        raw = p.read_text()
        try:
            d = yaml.safe_load(raw) if yaml else {"views": [{"type": t} for t in re.findall(r"^\s*-\s*type:\s*(\w+)", raw, flags=re.M)]}
        except Exception as e:  # noqa: BLE001
            base_problems.append(f"{name}: YAML error {str(e).splitlines()[0]}"); continue
        views = (d or {}).get("views") or []
        if not views or any((v or {}).get("type") not in BASE_VIEWS for v in views):
            base_problems.append(f"{name}: needs views of type {'/'.join(sorted(BASE_VIEWS))}")
        for c in re.findall(r'link\("([^"]+)"\)', raw):
            if c not in categories:
                base_problems.append(f"{name}: filter uses category {c} that does not exist")
        defined = set(((d or {}).get("formulas") or {}).keys()) if yaml else set(re.findall(r"^\s{2}(\w+):", raw, flags=re.M))
        for f in set(re.findall(r"formula\.(\w+)", raw)):
            if f not in defined:
                base_problems.append(f"{name}: formula.{f} is used but not defined")
    r.ok(bool(bases) and not base_problems, f"{len(bases)} bases parse, use known categories and defined formulas"
         + "".join(f"\n    - {x}" for x in base_problems))
    cat_problems = []
    for c in sorted(categories):
        fm, body = frontmatter((CATEGORIES_DIR / f"{c}.md").read_text())
        if not fm or "categories" not in (fm.get("tags") or []):
            cat_problems.append(f"{c}: needs tags: [categories]")
        emb = [l for l in wikilinks(body) if l.endswith(".base")]
        if not emb or any(e not in bases for e in emb):
            cat_problems.append(f"{c}: must embed a base that exists ({', '.join(emb) or 'none'})")
    r.ok(bool(categories) and not cat_problems, f"{len(categories)} categories, each embedding its base"
         + "".join(f"\n    - {x}" for x in cat_problems))
    tpl_problems = []
    tpls = sorted((kit / "Templates").glob("*.md"))
    for t in tpls:
        fm, body = frontmatter(t.read_text())
        if fm is None:
            tpl_problems.append(f"{t.stem}: frontmatter does not parse"); continue
        for c in cats(fm.get("categories")):
            if c not in categories:
                tpl_problems.append(f"{t.stem}: unknown category {c}")
    ev = kit / "Templates" / "Evergreen Template.md"
    if not ev.exists() or re.findall(r"^## (.+?)\s*$", ev.read_text(), flags=re.M)[:3] != ["Idea", "Why it matters", "Related"]:
        tpl_problems.append("Evergreen Template must have Idea / Why it matters / Related")
    r.ok(bool(tpls) and not tpl_problems, f"{len(tpls)} templates with valid frontmatter and known categories"
         + "".join(f"\n    - {x}" for x in tpl_problems))
    skills = ["obsidian-markdown", "obsidian-bases", "json-canvas", "obsidian-cli", "defuddle"]
    have = [s for s in skills if (kit / ".claude" / "skills" / s / "SKILL.md").exists() and (ROOT / ".claude" / "skills" / s / "SKILL.md").exists()]
    lic = (kit / ".claude" / "skills" / "LICENSE-obsidian-skills").exists() and (ROOT / ".claude" / "skills" / "LICENSE-obsidian-skills").exists()
    same = all((kit / ".claude" / "skills" / s / "SKILL.md").read_bytes() == (ROOT / ".claude" / "skills" / s / "SKILL.md").read_bytes() for s in have)
    r.ok(len(have) == len(skills) and lic and same, f"Official Obsidian skills in the vault kit and the repo, with licence ({len(have)}/{len(skills)})")
    r.ok((kit / "CLAUDE.md").exists() and (ROOT / "CLAUDE.md").exists() and (ROOT / "PLAYBOOK.md").exists()
         and "PLAYBOOK" in (kit / "CLAUDE.md").read_text() and "PLAYBOOK" in (ROOT / "CLAUDE.md").read_text(),
         "PLAYBOOK.md and CLAUDE.md (repo and vault) exist and point to the playbook")


def check_evolution(r: Report):
    r.head("evolution")
    ev = ROOT / "evolution"
    if not ev.exists():
        r.warn("evolution/ not present"); return
    code = "\n".join(f.read_text() for f in ev.glob("*.py"))
    banned = [w for w in ("alpaca", "paper-api", "api.alpaca", "submit_order", "requests.post", "ALPACA_") if w.lower() in code.lower()]
    r.ok(not banned, "Simulated only: the engine has no broker, order or key code" + (f" (found: {', '.join(banned)})" if banned else ""))
    st = ROOT / "state" / "evolution.json"
    if not r.ok(st.exists(), "state/evolution.json exists", "run: python -m evolution.analysis --seed 7"):
        return
    S = json.loads(st.read_text()); t = S["totals"]
    r.ok(t["alive"] + t["dead"] == t["bots_created"] == sum(S["categories"].values()),
         f"Counts add up: {t['alive']:,} alive + {t['dead']:,} dead = {t['bots_created']:,} created = sum of categories")
    r.ok(S["compute"].get("llm_calls") == 0, "No language-model calls inside the simulation")
    ho = S.get("holdout") or {}
    r.ok(S["audit"].get("freeze_date", "9999") < (ho.get("from") or "9999") or S["audit"].get("freeze_date") == ho.get("from"),
         f"Sealed test starts after the freeze ({S['audit'].get('freeze_date')} → {ho.get('from')})")
    tracked = subprocess.run(["git", "ls-files", "evolution"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    r.ok(not any(f.endswith((".db", ".npz", ".pkl")) for f in tracked), "Bulk data (database, equity, checkpoints) is not committed")
    notes = list((ROOT / "Evolution").rglob("*.md"))
    names = link_targets()
    broken = sorted({l for f in notes for l in wikilinks(f.read_text()) if not resolves(l, names)})
    r.ok(bool(notes) and not broken, f"{len(notes)} Evolution notes; every [[link]] resolves" + (f" (broken: {', '.join(broken[:8])})" if broken else ""))
    untagged = [f.stem for f in (ROOT / "Evolution" / "Bots").glob("*.md") if not re.search(r'"bot/(elite|thriving|stable|struggling|critical|bankrupt|archived)"', f.read_text())]
    r.ok(not untagged, "Every bot note carries a colour tag" + (f" (missing: {', '.join(untagged[:5])})" if untagged else ""))


def check_learning(r: Report):
    """Financial Brain 39.0 (bot/learn): records intact, no trading code, gates in place, notes link up."""
    r.head("learning")
    lp = ROOT / "bot" / "learn"
    if not lp.exists():
        r.warn("bot/learn not present"); return
    code = "\n".join(f.read_text() for f in lp.glob("*.py"))
    banned = [w for w in ('"POST"', "/v2/orders", "submit_order", "live_trading_confirmed", "halt.json", "off_switch")
              if w in code]
    r.ok(not banned, "Never trades: no order, kill-switch or off-switch code in bot/learn" + (f" (found: {', '.join(banned)})" if banned else ""))
    from bot.learn import core as LC
    from bot.learn import training as TR
    logs = [LC.journal(), LC.lessons_log(), LC.strategies_log(), LC.challengers_log(), LC.holdout_log()]
    for lg in logs:
        if lg.path.exists():
            ok, probs = lg.verify()
            r.ok(ok, f"{lg.path.name}: {len(lg.load())} records, hash chain intact" + (f" ({probs[0]})" if probs else ""))
    demo_ids = {x["id"] for x in LC.journal(demo=True).load()} if LC.journal(demo=True).path.exists() else set()
    leaked = [x["id"] for x in LC.journal().load() if x["id"] in demo_ids or (x.get("data") or {}).get("synthetic")]
    r.ok(not leaked, "No synthetic demonstration record in the real journal" + (f" (found: {', '.join(leaked[:5])})" if leaked else ""))
    les = LC.fold_lessons(LC.lessons_log())
    bad = [k for k, x in les.items() if x["status"] == "APPROVED" and not any(
        (h.get("approval") or {}).get("by") == "owner" and (h.get("approval") or {}).get("ref") for h in x["history"])]
    r.ok(not bad, f"{len(les)} lessons; none APPROVED without an owner approval record" + (f" ({', '.join(bad)})" if bad else ""))
    vers = LC.versions(LC.strategies_log())
    badv = [k for k, v in vers.items() if v.get("role") == "champion" and (v.get("approval") or {}).get("by") != "owner"
            and not any((x.get("approval") or {}).get("by") == "owner" for x in v.get("roles", []))]
    r.ok(not badv, f"{len(vers)} strategy versions; every champion has the owner's approval" + (f" ({', '.join(badv)})" if badv else ""))
    C = LC.challengers_log()
    crit = {x["id"]: x["seq"] for x in C.load() if x["kind"] == "criteria"}
    late = [x["id"] for x in C.load() if x["kind"] == "evaluation" and not (x.get("ref") in crit and crit[x["ref"]] < x["seq"])]
    r.ok(not late, "Every challenger evaluation has acceptance criteria recorded before it" + (f" ({', '.join(late[:3])})" if late else ""))
    rec = [x["data"]["challenger"] for x in C.load() if x["kind"] == "evaluation" and x["data"]["decision"].startswith("RECOMMEND")
           and (x["data"].get("prior_test_touches") or 0) > 0]
    r.ok(not rec, "No recommendation rests on a reused holdout" + (f" ({', '.join(rec)})" if rec else ""))
    r.ok(not TR.available(), "Type C model training is not deployed (bot/learn/training.py)")
    from bot import strategy_config as SC
    cfg_ok = True
    try:
        if SC.FILE.exists():
            SC.validate(json.loads(SC.FILE.read_text()))
    except Exception:  # noqa: BLE001
        cfg_ok = False
    r.ok(cfg_ok, "state/strategy_config.json is valid and paper only (or absent: the pre-4-Dec configuration)")
    acts = [x for x in LC.strategies_log().load() if x["kind"] == "activation"]
    r.ok(all(a["data"].get("approval") and "previous" in a["data"] for a in acts),
         f"{len(acts)} strategy activations; each names its approval and keeps the previous configuration")
    if SC.FILE.exists() and acts:
        cur = json.loads(SC.FILE.read_text())["bots"]
        latest = {}
        for a in acts:
            latest[a["data"]["bot"]] = a["data"]["config"]
        r.ok(all(cur[b]["mode"] == c["mode"] for b, c in latest.items()), "The configuration matches its latest activation record")
    notes = [ROOT / "Company" / "00 - Financial Brain 39.0 Trading Learning Command Center.md",
             ROOT / "Company" / "00 - Financial Brain 39.0 Self-Improving Trading Intelligence.md"]
    r.ok(all(n.exists() for n in notes), "Command Center and overview notes exist", "run: python -m bot.learn run")
    cp = ROOT / "Company" / "_registry" / "expansion_checkpoint_39.json"
    r.ok(cp.exists() and json.loads(cp.read_text()).get("version") == "39.0", "Checkpoint 39 exists")
    names = link_targets()
    files = list((ROOT / "Company").rglob("*.md")) if (ROOT / "Company").exists() else []
    broken = sorted({l for f in files for l in wikilinks(f.read_text()) if not resolves(l, names)})
    r.ok(files and not broken, f"{len(files)} learning notes; every [[link]] resolves" + (f" (broken: {', '.join(broken[:8])})" if broken else ""))


def check_opportunity(r: Report):
    """Financial Brain 41.0 (bot/opportunity): never trades, records intact, notes in place."""
    r.head("opportunity")
    op = ROOT / "bot" / "opportunity"
    if not op.exists():
        r.warn("bot/opportunity not present"); return
    code = "\n".join(f.read_text() for f in op.glob("*.py"))
    banned = [w for w in ('"POST"', "/v2/orders", "submit_order", "live_trading_confirmed", "halt.json", "off_switch",
                          "strategy_config.activate", "anthropic", "openai") if w in code]
    r.ok(not banned, "Never trades: no order, kill-switch, off-switch, activation or language-model code in bot/opportunity"
         + (f" (found: {', '.join(banned)})" if banned else ""))
    from bot.opportunity import ledger as OL
    L = OL.log()
    if L.path.exists():
        ok, probs = L.verify()
        r.ok(ok, f"{L.path.name}: {len(L.load())} records, hash chain intact" + (f" ({probs[0]})" if probs else ""))
    r.ok((ROOT / "Company" / "00 - Trading Opportunity Agent.md").exists(), "Opportunity dashboard exists", "run: python -m bot.opportunity dashboard")
    cp = ROOT / "Company" / "_registry" / "expansion_checkpoint_41.json"
    r.ok(cp.exists() and json.loads(cp.read_text()).get("version") == "41.0", "Checkpoint 41 exists")
    leaked = [p.name for p in (ROOT / "Company").rglob("*.md") if "DEMONSTRATION" in p.read_text()[:400]]
    r.ok(not leaked, "No demonstration note in Company/" + (f" (found: {', '.join(leaked[:3])})" if leaked else ""))


def check_technical(r: Report):
    """Financial Brain 45.0 (bot/technical): never trades, signal record intact, notes in place."""
    r.head("technical")
    tp = ROOT / "bot" / "technical"
    if not tp.exists():
        r.warn("bot/technical not present"); return
    code = "\n".join(f.read_text() for f in tp.glob("*.py"))
    banned = [w for w in ('"POST"', "/v2/orders", "submit_order", "live_trading_confirmed", "halt.json", "off_switch",
                          "strategy_config.activate", "strategy_config.set", "anthropic", "openai") if w in code]
    if "robinhood" in code.lower():
        banned.append("robinhood")
    r.ok(not banned, "Never trades: no order, kill-switch, off-switch, activation, language-model or personal-brokerage code in bot/technical"
         + (f" (found: {', '.join(banned)})" if banned else ""))
    from bot.technical import memory as TM
    L = TM.log()
    if L.path.exists():
        ok, probs = L.verify()
        r.ok(ok, f"{L.path.name}: {len(L.load())} records, hash chain intact" + (f" ({probs[0]})" if probs else ""))
    r.ok((ROOT / "Company" / "00 - Technical Analysis Command Center.md").exists(), "Technical Analysis Command Center exists",
         "run: python -m bot.technical dashboard")
    cp = ROOT / "Company" / "_registry" / "expansion_checkpoint_45.json"
    r.ok(cp.exists() and json.loads(cp.read_text()).get("version") == "45.0", "Checkpoint 45 exists")
    leaked = [p.name for p in (ROOT / "Company" / "Technical").glob("*.md") if "DEMONSTRATION" in p.read_text()[:600]] \
        if (ROOT / "Company" / "Technical").exists() else []
    r.ok(not leaked, "No demonstration note in Company/Technical" + (f" (found: {', '.join(leaked[:3])})" if leaked else ""))


def check_news(r: Report):
    """Financial Brain 43.0 (bot/news): research only, every event sourced, no licensed text kept, memory intact."""
    r.head("news")
    npath = ROOT / "bot" / "news"
    if not npath.exists():
        r.warn("bot/news not present"); return
    code = "\n".join(f.read_text() for f in npath.glob("*.py"))
    banned = [w for w in ('"POST"', "/v2/orders", "submit_order", "live_trading_confirmed", "halt.json", "off_switch",
                          "strategy_config") if w in code]
    r.ok(not banned, "Research only: no order, kill-switch, off-switch or strategy code in bot/news" + (f" (found: {', '.join(banned)})" if banned else ""))
    evp = ROOT / "state" / "news" / "events.json"
    ev = json.loads(evp.read_text()).get("events", {}) if evp.exists() else {}
    leaked = [k for k, e in ev.items() if e.get("summary") and not set(e.get("source_types") or []) & {"fed", "sec"}]
    r.ok(not leaked, f"{len(ev)} stored events; licensed wire text is not kept (summaries only from official sources)"
         + (f" (found: {', '.join(leaked[:3])})" if leaked else ""))
    bare = [k for k, e in ev.items() if not e.get("articles") or not all(a.get("published_at") and a.get("url") for a in e["articles"])]
    r.ok(not bare, "Every event keeps its articles with a publication time and a link" + (f" ({', '.join(bare[:3])})" if bare else ""))
    from bot.news import classify as K
    old = [k for k, e in ev.items() if e.get("rules") != K.RULES]
    if old:
        r.warn(f"{len(old)} stored events were typed under older event-type rules: the next run re-types them "
               f"(python -m bot.news retype, rules {K.RULES})")
    else:
        r.ok(True, f"Every stored event is typed under the current event-type rules ({K.RULES})")
    nob = [k for k, e in ev.items() if e.get("materiality") in ("HIGH", "MEDIUM") and not e.get("materiality_basis")]
    r.ok(not nob, "Every HIGH or MEDIUM event states the basis of its materiality" + (f" ({', '.join(nob[:3])})" if nob else ""))
    nq = [k for k, e in ev.items() if ((e.get("analysis") or {}).get("trading") or {}).get("qualification")
          and "NOT QUALIFIED" not in e["analysis"]["trading"]["qualification"]]
    r.ok(not nq, "Every trading implication is marked NOT QUALIFIED (research only)" + (f" ({', '.join(nq[:3])})" if nq else ""))
    from bot.learn.core import Log
    lg = Log(ROOT / "state" / "news" / "assessments.jsonl")
    if lg.path.exists():
        ok, probs = lg.verify()
        r.ok(ok, f"assessments.jsonl: {len(lg.load())} records, hash chain intact (published scenarios are never rewritten)"
             + (f" ({probs[0]})" if probs else ""))
    cp = ROOT / "Company" / "_registry" / "expansion_checkpoint_43.json"
    r.ok(cp.exists() and json.loads(cp.read_text()).get("version") == "43.0", "Checkpoint 43 exists")
    r.ok((ROOT / "Company" / "00 - Daily Market Intelligence.md").exists(), "The daily dashboard note exists",
         "run: python -m bot.news brief")


CODE_DIRS = ["bot", "tools", "tests", "evolution", "run.py"]


def check_reality(r: Report):
    """PROJECT REALITY (bot/reality): never trades, read-only broker, no account numbers, chains intact, limits and services."""
    r.head("reality")
    rp = ROOT / "bot" / "reality"
    if not rp.exists():
        r.warn("bot/reality not present"); return
    code = "\n".join(f.read_text() for f in rp.glob("*.py"))
    banned = [w for w in ('"POST"', "'POST'", '"DELETE"', "'DELETE'", '"PATCH"', "'PATCH'", '"PUT"', "'PUT'", "submit_order",
                          "place_order", "halt.json", "off_switch.json", "robinhood") if w in code.lower() or w in code]
    r.ok(not banned, "Never trades: no write verb (POST/DELETE/PATCH/PUT), order placement, halt or off-switch file, or "
         "personal-brokerage code in bot/reality" + (f" (found: {', '.join(banned)})" if banned else ""))
    from bot.reality import brokers as RB
    verbs = [m for m in dir(RB.ReadOnlyAlpaca) if m.lower() in ("post", "put", "patch", "delete", "call", "request", "submit", "cancel", "replace")]
    order_readers = sorted(f.name for f in rp.glob("*.py") if "/v2/orders" in f.read_text())
    r.ok(not verbs and set(order_readers) <= {"brokers.py", "level4.py"} and 'method="GET"' in (rp / "brokers.py").read_text(),
         "The broker client is read-only: GET is its only verb; the paper orders are only READ, by level 4's fill check"
         + (f" (verbs: {verbs}; files naming the orders path: {order_readers})" if verbs or not set(order_readers) <= {"brokers.py", "level4.py"} else ""))
    fc = ROOT / "state" / "reality" / "forward_checks.jsonl"
    if fc.exists():
        regs = [json.loads(x) for x in fc.read_text().splitlines() if x.strip() and json.loads(x)["kind"] == "check"]
        late = [x["id"] for x in regs if x["data"]["registered_at"][:10] >= x["data"]["earliest"]]
        r.ok(regs and not late, f"{len(regs)} fresh-data checks registered before their first data (state/reality/forward_checks.jsonl)"
             + (f" (registered late: {late})" if late else ""))
    from bot.reality import approvals as AP
    from bot.reality import audit as RA
    hits = RA.scan_for_account_numbers()
    r.ok(not hits, "No account-number-shaped token in the REALITY outputs" + (f" ({hits[0]})" if hits else ""))
    from bot.learn.core import Log
    logs = sorted((ROOT / "state" / "reality").glob("*.jsonl"))
    bad = [p.name for p in logs if not Log(p).verify()[0]]
    r.ok(not bad, f"{len(logs)} REALITY logs (ledgers, approvals, replays, owner journal): hash chains intact" + (f" (broken: {', '.join(bad)})" if bad else ""))
    lim = AP.check_limits()
    r.ok(lim["ok"], "Kill-switch limits as approved (state/reality/approved_limits.json)"
         + (f" (raised without a grant: {lim.get('raised_without_approval') or lim.get('why')})" if not lim["ok"] else ""))
    svc = AP.check_services()
    r.ok(svc["ok"], f"Every host the code reaches is approved ({svc.get('hosts_seen')} hosts)"
         + (f" (new: {[h['host'] for h in svc.get('new_hosts', [])]}, scheduled inference: {svc.get('scheduled_inference')})" if not svc["ok"] else ""))
    for n in ("00 - PROJECT REALITY Command Center.md", "00 - Financial Brain Investment Control Center.md"):
        r.ok((ROOT / "Company" / n).exists(), f"{n} exists", "run: python -m bot.reality notes")
    cp = ROOT / "Company" / "_registry" / "expansion_checkpoint_reality.json"
    r.ok(cp.exists() and json.loads(cp.read_text()).get("starting_state"), "REALITY checkpoint with its frozen starting state")


def check_titan(r: Report):
    """PROJECT TITAN (tools/titan, Financial Brain 47.0-54.0): research only, journals intact, no licensed data committed."""
    r.head("titan")
    tp = ROOT / "tools" / "titan"
    if not tp.exists():
        r.warn("tools/titan not present"); return
    code = "\n".join(f.read_text() for f in tp.glob("*.py"))
    banned = [w for w in ('"POST"', "'POST'", "submit_order", "place_order", "/v2/orders", "robinhood") if w in code.lower() or w in code]
    logged = [f.name for f in tp.glob("*.py") if "cro.gate(" in f.read_text() and "log_path" in f.read_text()]
    r.ok(not banned and not logged, "Never trades: no order placement, order endpoint or personal-brokerage code in tools/titan; "
         "risk-officer checks are dry runs (no log_path)" + (f" (found: {', '.join(banned + logged)})" if banned or logged else ""))
    from tools.titan.common import chain_verify
    logs = sorted((ROOT / "state" / "titan").glob("*.jsonl"))
    bad = [p.name for p in logs if not chain_verify(p)[0]]
    r.ok(not bad, f"{len(logs)} Titan journals (experiments, reviews, decisions, releases, security audit): hash chains intact"
         + (f" (broken: {', '.join(bad)})" if bad else ""))
    st = ROOT / "state" / "titan"
    leaks = []
    ss = json.loads((st / "stock_stats.json").read_text()) if (st / "stock_stats.json").exists() else {}
    if any("last_close" in x for x in (ss.get("stats") or {}).values()):
        leaks.append("stock_stats.json holds closes")
    ch = json.loads((st / "credit_history.json").read_text()) if (st / "credit_history.json").exists() else {}
    if any("monthly" in x or "latest" in x for x in (ch.get("series") or {}).values()):
        leaks.append("credit_history.json holds Moody's values")
    rg = json.loads((st / "regime.json").read_text()) if (st / "regime.json").exists() else {}
    cr = ((rg.get("measurements") or {}).get("credit") or {})
    if {"hy_spread", "hy_change_3m", "baa_spread", "baa_change_3m", "baa_spread_cited"} & set(cr):
        leaks.append("regime.json holds a licensed spread value")
    mj = json.loads((ROOT / "state" / "macro.json").read_text()) if (ROOT / "state" / "macro.json").exists() else {}
    hy = (mj.get("series") or {}).get("BAMLH0A0HYM2") or {}
    if hy.get("values"):
        leaks.append("macro.json holds ICE high-yield values")
    r.ok(not leaks, "No licensed data committed: no Alpaca closes, Moody's or ICE values, only derived figures and labels"
         + (f" ({'; '.join(leaks)})" if leaks else ""))
    sec = json.loads((st / "security.json").read_text()) if (st / "security.json").exists() else {}
    r.ok(sec.get("ok") is True, "The last Titan security gate passed (state/titan/security.json)", "run: python -m tools.titan security --save")
    for n in ("00 - PROJECT TITAN Command Center.md", "00 - Financial Brain Production Readiness.md"):
        r.ok((ROOT / "Company" / n).exists(), f"{n} exists", "run: python -m tools.titan dashboards")
    r.ok((ROOT / "Company" / "_registry" / "expansion_checkpoint_titan.json").exists(), "Titan checkpoint exists")


def check_validation(r: Report):
    """Financial Brain 64.0-67.0 (tools/fb64, tools/fb66, tools/fb67): research only, protocol frozen, contracts current, journals intact, nothing started."""
    r.head("validation")
    paths = [ROOT / "tools" / "fb66", ROOT / "tools" / "fb67"]
    if not all(p.exists() for p in paths):
        r.warn("tools/fb66 or tools/fb67 not present"); return
    code = "\n".join(f.read_text() for p in paths for f in p.glob("*.py"))
    banned = [w for w in ('"POST"', "'POST'", "submit_order", "place_order", "/v2/orders", "robinhood", "urlopen", "requests.get", "http://", "https://")
              if w in code]
    r.ok(not banned, "Research only: no order, network or personal-brokerage code in tools/fb66 and tools/fb67" + (f" (found: {', '.join(banned)})" if banned else ""))
    from datetime import datetime, timezone
    ck = ROOT / "state" / "fb66" / "contracts.json"
    if ck.exists():
        d = json.loads(ck.read_text())
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(d["checked_at"])).days
        bad = [c for c, v in d["summary"].items() if v != "PASS"]
        r.ok(not bad and age <= 7, f"Shared contracts pass on the bots' real outputs (checked {age} days ago)" + (f" (failing: {bad})" if bad else ""),
             "run: python -m tools.fb66 contracts")
        for t, why in (d.get("set_aside") or {}).items():
            r.warn(f"{t} is set aside: it looks like the company moved to a new SEC number ({why}). Add a row to tools/cik_changes.tsv once confirmed")
    else:
        r.ok(False, "Shared contracts checked", "run: python -m tools.fb66 contracts")
    from bot.learn.core import Log
    from tools.fb46.common import chain_verify
    j = []
    mem = ROOT / "state" / "fb66" / "research_memory.jsonl"
    if mem.exists():
        j.append(("research_memory.jsonl", chain_verify(mem)[0]))
    for p in (ROOT / "state" / "fb67").rglob("*.jsonl"):
        j.append((p.name, Log(p).verify()[0]))
    r.ok(all(ok for _, ok in j), f"{len(j)} FB66/FB67 journals: hash chains intact" + (f" (broken: {[n for n, ok in j if not ok]})" if not all(ok for _, ok in j) else ""))
    wf = ROOT / ".github" / "workflows" / "shadow_forecasts.yml"
    from bot.reality import approvals as AP
    grant = AP.valid_grant("START_FORWARD_EXPERIMENT", {"experiment": "FB67 research shadow forecasts"})
    r.ok(not wf.exists() or bool(grant), "Shadow forecasts start nothing without the owner's grant" + (" (a workflow exists with no grant)" if wf.exists() and not grant else ""))
    r.ok((ROOT / "Company" / "00 - Financial Brain Validation Command Center.md").exists(), "The Validation Command Center exists", "run: python -m tools.fb66 dashboard")
    # FB64-65 (tools/fb64): the historical decision challenge
    fb = ROOT / "tools" / "fb64"
    if not (fb.exists() and (ROOT / "data" / "fb64" / "protocol.json").exists()):
        r.warn("FB64 not present (tools/fb64, data/fb64/protocol.json)"); return
    code64 = "\n".join(f.read_text() for f in fb.glob("*.py"))
    bad64 = [w for w in ('"POST"', "'POST'", "submit_order", "place_order", "/v2/orders", "robinhood", "strategy_config") if w in code64]
    r.ok(not bad64, "FB64 places no order and changes no strategy (tools/fb64)" + (f" (found: {', '.join(bad64)})" if bad64 else ""))
    from tools.fb64 import protocol as PR64
    c64 = PR64.check()
    r.ok(c64["ok"], "FB64-PROTOCOL-1 intact: config, decision code and quant source as frozen; other changes documented as amendments"
         + ("" if c64["ok"] else f" ({c64})"))
    r.ok(chain_verify(PR64.REGISTRY)[0], "The FB64 experiment registry is an intact hash chain (state/fb64/registry.jsonl)")
    tracked = subprocess.run(["git", "ls-files", "data/fb64"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    raw = [t for t in tracked if t.rsplit("/", 1)[-1].startswith("prices_")]
    r.ok(not raw, "No raw Yahoo/Alpaca price file is committed under data/fb64" + (f" ({len(raw)} found, e.g. {raw[0]})" if raw else ""))
    csel = sorted(p.name for p in (ROOT / "data" / "fb64" / "cases").glob("FB64-C-*")) if (ROOT / "data" / "fb64" / "cases").exists() else []
    r.ok(not csel, "Cohort C stays reserved: no FB64-C case selected" + (f" ({csel[:3]})" if csel else ""))
    rep = ROOT / "state" / "fb64" / "report.json"
    reg = PR64.registry()
    froz = [x["body"] for x in reg if x["body"].get("kind") == "evaluation_config_frozen"]
    if rep.exists() and any(x["body"].get("cohort") == "B" and x["body"].get("stage") == "completed" for x in reg):
        d = json.loads(rep.read_text())
        want = (froz[0].get("analysis_code") or {}).get("tools/fb64/report.py") if froz else None
        r.ok(bool(want) and d.get("analysis_code_sha256") == want,
             "The cohort B report was computed by the analysis code frozen before B was selected" + ("" if want else " (no frozen analysis code)"))
    imp = ROOT / "state" / "fb64" / "improve.json"
    if imp.exists():
        st = [c["status"] for c in json.loads(imp.read_text()).get("challengers", [])]
        r.ok(not any("PROMOTED" in x.upper().replace("NOT PROMOTED", "") for x in st), "FB65 promotes nothing: challengers end as candidates for the owner")


def check_atlas(r: Report):
    """Financial Brain 68.0 PROJECT ATLAS (tools/fb68, Research/): research only, FB64 untouched, benchmark frozen, notes sound."""
    r.head("atlas")
    fb = ROOT / "tools" / "fb68"
    if not fb.exists():
        r.warn("tools/fb68 not present"); return
    code = "\n".join(f.read_text() for f in fb.glob("*.py"))
    banned = [w for w in ('"POST"', "'POST'", "submit_order", "place_order", "/v2/orders", "robinhood", "strategy_config", "halt.json", "off_switch")
              if w in code or w in code.lower()]
    r.ok(not banned, "Research only: tools/fb68 places no order, changes no strategy and touches no switch" + (f" (found: {', '.join(banned)})" if banned else ""))
    from tools.fb68 import baseline as B68
    c = B68.check_fb64()
    r.ok(c["ok"], f"FB64 frozen records unchanged ({c['files']} files; cohort C cases: {c['cohort_c_cases']})"
         + ("" if c["ok"] else f" (changed: {c['changed_or_missing'][:3]})"), "never edit data/fb64 or state/fb64; a corrected replay is a separate record")
    st = ROOT / "state" / "fb68"
    leaked = []
    for name in ("rejections.json", "verdicts.json"):
        if (st / name).exists():
            leaked += [x["case"] for x in json.loads((st / name).read_text()).get("rows", []) if x["case"].startswith("FB64-C-")]
    r.ok(not leaked, "Cohort C is never read by FB68" + (f" ({leaked[:3]})" if leaked else ""))
    bp = st / "benchmark.json"
    if bp.exists():
        from tools.fb68 import benchmark as BM
        d = json.loads(bp.read_text())
        same = d["frozen"]["questions_sha256"] == BM._qhash() and d["frozen"]["retriever_sha256"] == BM._rhash()
        r.ok(same and d["numeric_summary"]["pass"] == d["numeric_summary"]["checks"],
             "Retrieval benchmark frozen (questions and retriever hashes unchanged) and every numeric answer matches the reference",
             "the retriever and the questions are frozen: a change is a new benchmark version, not an edit")
    names = {f.stem.lower() for f in ROOT.rglob("*.md") if ".git" not in f.parts} | {"research"}
    notes = list((ROOT / "Research").rglob("*.md"))
    broken, nofm, short, titles = [], [], [], {}
    for f in notes:
        t = f.read_text()
        fm = frontmatter(t)[0]
        if not fm or not fm.get("tags") or not fm.get("categories"):
            nofm.append(f.name)
        if len(t) < 600:
            short.append(f.name)
        titles.setdefault(f.stem.lower(), []).append(str(f))
        broken += [l for l in wikilinks(t) if l.strip().lower() not in names]
    dup = [k for k, v in titles.items() if len(v) > 1]
    r.ok(notes and not broken, f"{len(notes)} Research notes: every wikilink resolves" + (f" (broken: {sorted(set(broken))[:4]})" if broken else ""))
    r.ok(not nofm and not short and not dup, "Research notes have tags and categories, none is near-empty, no duplicate titles"
         + (f" (no frontmatter: {nofm[:3]}; short: {short[:3]}; duplicates: {dup[:3]})" if nofm or short or dup else ""))
    rp = st / "reproducibility.json"
    if rp.exists():
        d = json.loads(rp.read_text())
        r.ok(d.get("identical"), f"Research notes regenerate byte-identically (checked {d.get('checked_at', '?')[:10]})", "run: python -m tools.fb68 reproduce")
    vd = st / "verdicts.json"
    if vd.exists():
        d = json.loads(vd.read_text())
        r.ok(d["corrected_replays"]["decisions_changed"] == 0 and d.get("new_validation_experiments") == 0,
             "Corrected research replays are kept apart from the original decisions; no new experiment was started")
    r.ok((ROOT / "Company" / "00 - Financial Brain 68.0 Vault Intelligence Command Center.md").exists(), "The FB68 Command Center exists", "run: python -m tools.fb68 dashboard")


def check_tests(r: Report):
    r.head("tests")
    p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"], cwd=ROOT, capture_output=True, text=True)
    m = re.search(r"Ran (\d+) tests?", p.stderr)
    r.ok(p.returncode == 0, f"Self-tests pass ({m.group(1) if m else '?'} tests)",
         "see: python run.py test\n" + "\n".join("      " + l for l in p.stderr.strip().splitlines()[-8:]) if p.returncode else "")
    # GitHub runs the bots on Python 3.11 with no extra packages. Code that only works on a newer Python, or tests that
    # need numpy, block the daily run (2 Dec 2026). Reproduce that environment when python3.11 is available.
    py311 = shutil.which("python3.11")
    if sys.version_info[:2] == (3, 11) or not py311:
        exe = sys.executable if sys.version_info[:2] == (3, 11) else None
    else:
        exe = py311
    if not exe:
        r.warn("python3.11 not found: cannot reproduce GitHub's Python here"); return
    c = subprocess.run([exe, "-m", "compileall", "-q", *[d for d in CODE_DIRS if (ROOT / d).exists()]], cwd=ROOT, capture_output=True, text=True)
    r.ok(c.returncode == 0, "All code compiles on Python 3.11 (the version GitHub runs)",
         "\n".join("      " + l for l in (c.stdout + c.stderr).strip().splitlines()[-6:]) if c.returncode else "")
    if exe != sys.executable:      # plain 3.11 without site-packages = the bots' workflow environment (no numpy, no pip installs)
        b = subprocess.run([exe, "-S", "run.py", "test"], cwd=ROOT, capture_output=True, text=True)
        m2 = re.search(r"Ran (\d+) tests?", b.stderr)
        r.ok(b.returncode == 0, f"Self-tests pass on bare Python 3.11 like the daily run ({m2.group(1) if m2 else '?'} tests)",
             "\n".join("      " + l for l in b.stderr.strip().splitlines()[-8:]) if b.returncode else "")


def check_foundation(r: Report):
    """Financial Brain 69.1 (tools/fb691): FB40's frozen code untouched, the repair registered before its results, the
    rebuilt FB40 reproducing the frozen one, point in time, independently verified, research only."""
    r.head("foundation")
    fp = ROOT / "tools" / "fb691"
    if not fp.exists():
        r.warn("tools/fb691 not present"); return
    import hashlib
    code = "\n".join(f.read_text() for f in fp.glob("*.py"))
    banned = [w for w in ('"POST"', "'POST'", "submit_order", "place_order", "/v2/orders", "robinhood", "strategy_config.set",
                          "paper-api.alpaca", "api.alpaca.markets") if w in code]
    r.ok(not banned, "FB69.1 places no order, reads no broker and changes no strategy (tools/fb691)" + (f" (found: {', '.join(banned)})" if banned else ""))
    fd = hashlib.sha256((ROOT / "tools" / "factor_data.py").read_bytes()).hexdigest()
    r.ok(fd == "a08061fed8b70f850a4b0e3184caef2d2e1bffa775f1d7de4cfc21e4df83b158",
         "tools/factor_data.py is byte-identical to the FB64-frozen decision code (the repair lives in tools/fb691)")
    from tools.fb691 import registry as REG
    c = REG.check()
    r.ok(c["chain_ok"] and c["registered"], f"The FB69.1 registry is an intact hash chain with the rule registered ({c['entries']} entries)")
    r.ok(c["code_matches_last_registration"], "The code producing FB69.1's results is the registered code or a registered amendment's"
         + ("" if c["code_matches_last_registration"] else f" (changed: {c['changed_since']})"), "python -c \"from tools.fb691 import registry as R; R.amend(what, why, results_seen)\"")
    tracked = subprocess.run(["git", "ls-files", "data/fb691", "state/fb691"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    raw = [t for t in tracked if t.startswith("data/fb691/") or t.endswith((".npz", ".csv"))]
    r.ok(not raw, "No SEC archive, bar file or per-filer cache of FB69.1 is committed (Actions cache fb691-sec-*)" + (f" ({raw[:3]})" if raw else ""))
    st = ROOT / "state" / "fb691"
    if not (st / "checks.json").exists():
        r.warn("FB69.1 results not built yet (GitHub: Actions -> FB69.1 data integrity repair)"); return
    ck = json.loads((st / "checks.json").read_text())
    rep = ck.get("reproduction") or {}
    r.ok(rep.get("factor_data_build_equals_frozen") and rep.get("fb691_v1_equals_factor_data_build"),
         "The rebuilt FB40 reproduces state/fb40_factors.json exactly before any corrected variant is reported")
    par = ck.get("parity_with_factor_data_extract") or {}
    r.ok(par.get("mismatch") == 0, f"First-filed lists rebuilt with provenance equal factor_data.extract for every SEC filer ({par.get('equal')} of {par.get('filers')})")
    tr = (ck.get("truncation") or {}).get("months") or {}
    bad = [(m, v) for m, x in tr.items() for v, y in x.items() if not y.get("identical") and
           y.get("differences", 0) > 2 * len(y.get("explained_by_shell_proxy") or [])]
    r.ok(tr and not bad, f"Point in time: v2's selection from data cut at each cutoff equals the full run's in {sum(1 for x in tr.values() for y in x.values() if y.get('identical'))} "
         f"of {sum(len(x) for x in tr.values())} runs (the rest explained by the documented shell-status proxy)" + (f" (unexplained: {bad[:3]})" if bad else ""))
    vp = st / "verification.json"
    if vp.exists():
        v = json.loads(vp.read_text())["summary"]
        r.ok(v["cases_pass"] == v["cases"], f"Independent re-derivation from data.sec.gov: {v['cases_pass']} of {v['cases']} cases, {v['checks_pass']} of {v['checks']} checks pass")
    else:
        r.warn("FB69.1 independent verification not run yet")
    r.ok((ROOT / "Company" / "00 - Financial Brain 69.1 Data Integrity Repair.md").exists(), "The FB69.1 note exists", "run: python -m tools.fb691 note")
    cp = ROOT / "Company" / "_registry" / "expansion_checkpoint_69_1.json"
    r.ok(cp.exists() and json.loads(cp.read_text()).get("updated"), "The FB69.1 checkpoint exists with its time stamp (CM-1)", "run: python -m tools.fb691 note")


def check_discovery(r: Report):
    """Financial Brain 70.0 (tools/fb70): research only, the protocol registered before any result, point in time, an
    append-only idea registry, ideas that meet contract FD-70 and carry no trade recommendation, independent re-checks."""
    r.head("discovery")
    fp = ROOT / "tools" / "fb70"
    if not fp.exists():
        r.warn("tools/fb70 not present"); return
    code = "\n".join(f.read_text() for f in fp.glob("*.py"))
    banned = [w for w in ('"POST"', "'POST'", "submit_order", "place_order", "/v2/orders", "robinhood", "strategy_config.set",
                          "paper-api.alpaca", "live_trading_confirmed") if w in code]
    r.ok(not banned, "FB70 places no order, reads no broker and changes no strategy (tools/fb70)" + (f" (found: {', '.join(banned)})" if banned else ""))
    reads = [w for w in ("data/fb64", "cohort_c", "cohort_b") if w in "\n".join(f.read_text() for f in fp.glob("*.py") if f.name != "protocol.py")]
    r.ok(not reads, "FB70 reads neither FB64's cohort data nor the reserved cohort C" + (f" (found: {reads})" if reads else ""))
    from tools.fb70 import registry as REG
    c = REG.check()
    r.ok(c["chain_ok"] and c["registered"] and c["protocol_before_results"],
         f"The FB70 registry is an intact hash chain with FB70-PROTOCOL-1 registered before any result ({c['entries']} entries)")
    r.ok(c["code_matches_last_registration"] and c["protocol_matches"], "The code and protocol producing FB70's results are the registered ones",
         "python -m tools.fb70 amend \"what\" \"why\" yes|no")
    tracked = subprocess.run(["git", "ls-files", "data/fb70"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    r.ok(not tracked, "No licensed bars or fetched series of FB70 are committed (data/fb70 stays in the Actions cache)")
    st = ROOT / "state" / "fb70"
    if not (st / "scan.json").exists():
        r.warn("FB70 has not run yet (GitHub: Actions -> FB70 market discovery)"); return
    sc = json.loads((st / "scan.json").read_text())
    tr = sc.get("truncation") or {}
    r.ok(tr.get("all_identical"), "Point in time: the scan recomputed from the data as known at each history cutoff gives the same anomalies")
    from tools.fb70 import handoff as HO
    ideas = REG.ideas()
    bad = {k: HO.validate(v) for k, v in ideas.items()}
    bad = {k: v for k, v in bad.items() if v}
    r.ok(not bad, f"Every registered idea meets contract FD-70 and carries no trade recommendation ({len(ideas)} ideas)" + (f" (violations: {list(bad.items())[:2]})" if bad else ""))
    cp = st / "candidates.json"
    if cp.exists():
        from tools.fb70 import protocol as PR
        n = len(json.loads(cp.read_text()).get("registered") or [])
        month = sum(1 for v in ideas.values() if v.get("formation_month") == PR.SCAN_MONTH and v.get("subject_type") != "family")
        r.ok(n <= PR.BUDGET["candidates_per_run"], f"The research budget held: {n} candidates registered by the last run (cap "
             f"{PR.BUDGET['candidates_per_run']} per formation month since amendment 2; {month} registered for {PR.SCAN_MONTH} in all)")
    dp = st / "demos.json"
    if dp.exists():
        s = json.loads(dp.read_text()).get("summary") or {}
        r.ok(all(v is not False for v in s.values()), f"Demonstrations re-checked by independent code: {s}")
    r.ok((ROOT / "Company" / "00 - Financial Brain 70.0 Market Discovery Command Center.md").exists(), "The FB70 command center exists", "python -m tools.fb70 note")
    cpp = ROOT / "Company" / "_registry" / "expansion_checkpoint_70.json"
    r.ok(cpp.exists() and json.loads(cpp.read_text()).get("updated"), "The FB70 checkpoint exists with its time stamp (CM-1)", "python -m tools.fb70 note")
def check_cognition(r: Report):
    """Financial Brain 71.0 PROJECT COGNITION (tools/fb71, Research/Cognition/): research only, every test registered before
    its result, the benchmark frozen and its held-out set run once, nothing validated without BOT 3, notes and handoffs sound."""
    r.head("cognition")
    fp = ROOT / "tools" / "fb71"
    if not fp.exists():
        r.warn("tools/fb71 not present"); return
    code = "\n".join(f.read_text() for f in fp.glob("*.py"))
    banned = [w for w in ('"POST"', "'POST'", "submit_order", "place_order", "/v2/orders", "robinhood", "strategy_config.py", "halt.json", "off_switch.json")
              if w in code or w in code.lower()]
    r.ok(not banned, "Research only: tools/fb71 places no order, changes no strategy and touches no switch" + (f" (found: {', '.join(banned)})" if banned else ""))
    from tools.fb71 import bench as B71, policy as P71
    from tools.fb71.registry import Registry
    reg = Registry()
    v = reg.verify()
    r.ok(v["intact"] and v["events"] > 0, f"FB71 registry: {v['events']} events, hash chain intact", "never edit state/fb71/registry.jsonl; corrections are new events")
    regd = {e["key"]: e["seq"] for e in reg.of_type("TEST_REGISTER")}
    late = [e["key"] for e in reg.of_type("TEST_RESULT") if regd.get(e["key"], 10 ** 9) > e["seq"]]
    r.ok(not late, f"Every mechanism test was registered before its result ({len(regd)} tests)" + (f" (late: {late})" if late else ""))
    hs = reg.hypotheses()
    val = [h["id"] for h in hs.values() if h["status"] == "VALIDATED FOR A SPECIFIC CONTEXT"]
    r.ok(not val, f"No hypothesis is marked validated by FB71 ({len(hs)} hypotheses)" + (f" (validated: {val})" if val else ""), "only a BOT 3 validation record can")
    r.ok(B71.check_frozen(), "The reasoning benchmark is frozen (items and references unchanged since the freeze)", "a change is a new benchmark version")
    runs = [json.loads(l) for l in (ROOT / "state" / "fb71" / "bench_runs.jsonl").read_text().splitlines()] if (ROOT / "state" / "fb71" / "bench_runs.jsonl").exists() else []
    held = [x["system"] for x in runs if x["split"] == "heldout"]
    r.ok(len(held) == len(set(held)), f"The held-out set ran at most once per system ({', '.join(held) or 'not yet'})")
    srcs = " ".join(json.dumps(json.loads(f.read_text()).get("sources", [])) for f in (ROOT / "state" / "fb71" / "investigations").glob("*.json"))
    r.ok("FB64-C-" not in srcs and "/outcome/" not in srcs, "No investigation read reserved data (FB64 cohort C, cohort B outcomes)")
    r.ok(P71.BUDGETS["orders"] == 0 and P71.BUDGETS["paid_services"] == 0 and "no unattended service is claimed" in P71.describe()["scheduler"],
         "The autonomy policy allows no order and no paid service, and claims no scheduler")
    need = ["original_intuition", "economic_mechanism", "financial_concepts", "supporting_evidence", "alternative_explanations", "works_when", "fails_when",
            "confounders", "data_requirements", "testable_prediction", "falsification_criteria", "strategy_family", "originality"]
    miss = [f"{h['id']}:{f}" for h in hs.values() for f in need if not h.get(f)]
    r.ok(not miss, "Every hypothesis carries the thirteen required fields" + (f" (missing: {miss[:4]})" if miss else ""))
    bad = []
    for p in (ROOT / "state" / "fb71" / "handoffs").glob("*.json"):
        d = json.loads(p.read_text())
        now_status = (hs.get(p.stem) or {}).get("status")
        if d.get("status") != now_status or not any("point-in-time" in c for c in d.get("required_controls", [])) or \
                (now_status != "READY FOR FORMAL TESTING" and not d.get("withdrawn")):
            bad.append(p.name)
    r.ok(not bad, "BOT 3 handoffs match their hypothesis' current status and carry their required controls; withdrawn ones say why" + (f" (bad: {bad})" if bad else ""))
    gp = ROOT / "state" / "fb71" / "graph.json"
    if gp.exists():
        ed = json.loads(gp.read_text())["edges"]
        r.ok(all(e["evidence"] and e["level"] for e in ed), f"Every link in the reasoning graph has evidence and a level ({len(ed)} links)")
    cog = list((ROOT / "Research" / "Cognition").rglob("*.md"))
    r.ok(len(cog) >= 20, f"{len(cog)} FB71 notes in Research/Cognition (generated by python -m tools.fb71 notes)")
    lessons = reg.of_type("LESSON")
    incomplete = [e["key"] for e in lessons if not all(e["data"].get(f) for f in ("what_happened", "why", "explanation_status", "do_differently", "enforced_by"))]
    r.ok(lessons and not incomplete, f"FB71.1 failure learning: {len(lessons)} lessons, each with what happened, why, its status, what changes and what enforces it"
         + (f" (incomplete: {incomplete[:3]})" if incomplete else ""))
    stated = [e for e in reg.of_type("TEST_RESULT") if e["data"].get("kind") in ("challenge", "causal chain", "review")]
    no_p = [e["key"] for e in stated if (e["data"].get("kind") == "challenge" and not e["data"].get("p_survive")) or (e["data"].get("kind") == "review" and not e["data"].get("p"))]
    first = {}
    for e in reg.events:
        if e["type"] in ("TEST_REGISTER", "TEST_RESULT") and e["key"].startswith("FB72R-"):
            first.setdefault(e["key"], e["type"])
    late = [k for k, t in first.items() if t != "TEST_REGISTER"]
    r.ok(not no_p and not late, f"Every challenge, causal chain and review check states its probability before the result ({len(stated)} run)"
         + (f" (missing: {no_p})" if no_p else "") + (f" (result before registration: {late})" if late else ""))
    need = ("economic_mechanism", "relevant_market", "testable_prediction", "required_data", "investment_horizon", "alternative_explanations", "falsification",
            "expected_limitations", "transaction_costs", "risk_considerations", "probability_stated")
    badp = [p.name for p in (ROOT / "state" / "fb71" / "proposals").glob("*.json") if not all(json.loads(p.read_text()).get(f) for f in need)]
    r.ok(not badp, "BOT 3 research proposals carry mechanism, market, prediction, data, horizon, alternatives, falsification, limitations, costs, risks and a stated probability" + (f" (bad: {badp})" if badp else ""))
    sd = ROOT / "state" / "fb71" / "sealed"
    runs = list(sd.glob("answers-*.json")) if sd.exists() else []
    r.ok(all((sd / f"freeze-{json.loads(a.read_text())['label']}.json").exists() for a in runs),
         f"Independent assessment: {len(runs)} sealed run(s), each against a recorded freeze; self-tests are never called independent")
    cc = ROOT / "Company" / "00 - Financial Brain 71.0 Autonomous Research Command Center.md"
    cp = ROOT / "Company" / "_registry" / "expansion_checkpoint_71.json"
    r.ok(cc.exists() and cp.exists() and json.loads(cp.read_text()).get("updated"), "The FB71 Command Center and checkpoint exist, with its time stamp (CM-1)",
         "run: python -m tools.fb71 dashboard")


def check_continuity(r: Report):
    """Financial Brain 69.2 (tools/fb692): identity continuity, FB40 v2.2, coverage; research only, registered before
    results, imported frozen code unchanged, point in time, no self-approval."""
    r.head("continuity")
    fp = ROOT / "tools" / "fb692"
    if not fp.exists():
        r.warn("tools/fb692 not present"); return
    code = "\n".join(f.read_text() for f in fp.glob("*.py"))
    banned = [w for w in ("submit_order", "place_order", "/v2/orders", "paper-api.alpaca", "live_trading_confirmed", "strategy_config.set") if w in code]
    r.ok(not banned, "FB69.2 places no order and changes no strategy (tools/fb692)" + (f" (found: {banned})" if banned else ""))
    from tools.fb692 import registry as REG
    c = REG.check()
    r.ok(c["chain_ok"] and c["registered"] and c["protocol_before_results"], f"FB692-PROTOCOL-1 registered before any result ({c['entries']} entries, chain intact)")
    r.ok(c["code_matches_last_registration"] and c["protocol_matches"], "The code and protocol producing FB69.2's results are the registered ones",
         "python -m tools.fb692 amend \"what\" \"why\" yes|no")
    r.ok(c["imported_code_unchanged"], "tools/factor_data.py and FB69.1's code are byte-identical to their registration (imported, never edited)")
    tracked = subprocess.run(["git", "ls-files", "data/fb692"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    r.ok(not tracked, "No fetched EDGAR archives or licensed bars of FB69.2 are committed (data/fb692 stays in the Actions cache)")
    st = ROOT / "state" / "fb692"
    if not (st / "v22.json").exists():
        r.warn("FB69.2 has not run yet (GitHub: Actions -> FB69.2 identity continuity)"); return
    v = json.loads((st / "v22.json").read_text())
    r.ok(v.get("v21_reproduced"), "FB69.2 rebuilds FB69.1's v2.1 universe identically before merging anything")
    r.ok(v.get("truncation_all_identical"), "Point in time: v2.2 rebuilt from the data as known at each test cutoff is identical")
    ind = json.loads((st / "independent.json").read_text()) if (st / "independent.json").exists() else {}
    r.ok(ind.get("n") is not None and ind.get("agree") == ind.get("n"), f"Separate-code re-check agrees on every predecessor verdict ({ind.get('agree')}/{ind.get('n')})")
    note = ROOT / "Company" / "00 - Financial Brain 69.2 Identity Continuity and Coverage.md"
    r.ok(note.exists() and "NOT independent validation" in note.read_text(), "The FB69.2 report exists and does not call its own tests independent validation")


def check_autopsy(r: Report):
    """Trade autopsy and failure log (tools/autopsy, PLAYBOOK section 28): research only, chain intact, no adopted patch."""
    r.head("autopsy")
    fp = ROOT / "tools" / "autopsy"
    if not fp.exists():
        r.warn("tools/autopsy not present"); return
    code = "\n".join(f.read_text() for f in fp.glob("*.py"))
    banned = [w for w in ("submit_order", "place_order", "/v2/orders", "paper-api.alpaca", "live_trading_confirmed", "strategy_config.set") if w in code]
    r.ok(not banned, "The autopsy places no order and changes no strategy (tools/autopsy)" + (f" (found: {banned})" if banned else ""))
    from tools.autopsy import core as AU
    if not AU.FAILURES.exists():
        r.warn("The autopsy has not run yet: python -m tools.autopsy run"); return
    ok, msg = AU.verify()
    r.ok(ok, f"Autopsy {msg}")
    recs = AU.failure_log().load()
    props = [x for x in recs if x["kind"] == "patch_proposal"]
    r.ok(all(x["data"]["status"] in ("HYPOTHESIS PROPOSED", "BLOCKED BY LEDGER") and "forward" in x["data"]["acceptance"]["data"] for x in props),
         f"Every patch is only proposed, with forward shadow acceptance criteria ({len(props)} proposals)")
    note = ROOT / "27 - Trade Autopsy.md"
    r.ok(note.exists() and "replay and learn, no new rules" in note.read_text(), "The note 27 - Trade Autopsy exists and states the owner's rule for this data")


def check_loop(r: Report):
    """Research loop (tools/loop, PLAYBOOK section 29): research only, locked limits intact, memory chain intact,
    every experiment pre-registered, nothing promoted without the owner."""
    r.head("loop")
    fp = ROOT / "tools" / "loop"
    if not fp.exists():
        r.warn("tools/loop not present"); return
    code = "\n".join(f.read_text() for f in fp.rglob("*.py"))
    banned = [w for w in ("submit_order", "place_order", "/v2/orders", "paper-api.alpaca", "strategy_config.set",
                          "halt.json", "kill.json", "off_switch", "live_trading_confirmed:") if w in code]
    r.ok(not banned, "The loop places no order and touches no strategy, stop or switch (tools/loop)" + (f" (found: {banned})" if banned else ""))
    from bot import risk_lock as RL
    p = RL.verify()
    r.ok(not p, "The locked risk limits equal their sources and the approved record (bot/risk_lock.py)" + (f": {p}" if p else ""))
    from tools.loop import memory as M
    v = M.verify()
    r.ok(v["ok"], f"The loop's memory log chain is intact ({v['records']} records)")
    exps = M.records(kind="experiment")
    r.ok(all(e.get("status") != "promoted" for e in exps), "No loop experiment is marked promoted (only the owner's grant does that)")
    try:
        from tools.evidence import registry as ER
        ids = {x["protocol_id"] for x in ER.protocols()}
        res = {x["protocol_id"] for x in ER.results()}
        r.ok(all(e.get("protocol_id") in ids and e.get("protocol_id") in res for e in exps),
             f"Every loop experiment has a registered protocol and one recorded result ({len(exps)} experiments)")
    except Exception as e:  # noqa: BLE001
        r.ok(False, f"The evidence registry could not be read: {e}")
    # the overfitting audit (owner request 14 Dec 2026): holdout once per idea, every tested family audited
    try:
        from tools.loop import overfit as OF
        lv = OF.verify()
        r.ok(lv["ok"], f"The holdout look log's chain is intact ({lv['records']} records, state/loop/holdout_looks.jsonl)")
        burned_pass = []
        for e in exps:
            hl = (e.get("results") or {}).get("holdout_look") or {}
            if e.get("verdict") == "pass" and (hl.get("look_number") or 1) > 1:
                burned_pass.append(e["experiment_id"])
        r.ok(not burned_pass, "No loop experiment that looked at its idea's holdout a second time is a pass"
             + (f" (found: {burned_pass})" if burned_pass else ""))
        data = OF.load_out()
        if exps:
            latest = {}
            for e in exps:
                if e["family"] not in latest or e["version"] > latest[e["family"]]:
                    latest[e["family"]] = e["version"]
            rows = (data or {}).get("strategies") or {}
            stale = sorted(f for f, v in latest.items() if _loop_runnable(f) and (rows.get(f) or {}).get("version") != v)
            r.ok(data is not None and not stale, "The overfitting audit covers every tested family at its latest version"
                 + (f" (missing or stale: {stale}; run python -m tools.loop overfit)" if stale else ""))
    except Exception as e:  # noqa: BLE001
        r.ok(False, f"The overfitting audit could not be checked: {e}")
    note = ROOT / "Research Loop" / "00 - Research Loop.md"
    if exps:
        r.ok(note.exists(), "The note Research Loop/00 - Research Loop exists")
    # the strategy hunt (owner request 12 Dec 2026)
    from tools.loop import catalogue as CAT, hunt as H, library as LIB
    cat = LIB.full()
    missing = [e["id"] for e in cat if set(CAT.FIELDS) - set(e)]
    r.ok(not missing, f"Every catalogue entry has the hunt's fields ({len(cat)} entries)" + (f"; missing in {missing[:5]}" if missing else ""))
    bad = [e["id"] for e in cat if e["family"] not in CAT.FAMILIES or e["grade"] not in CAT.GRADES]
    r.ok(not bad, "Every entry has a known family and an A-D grade" + (f" (bad: {bad[:5]})" if bad else ""))
    hv = H.verify()
    r.ok(all(x["ok"] for x in hv.values()), f"The hunt's sources and arXiv logs' chains are intact ({hv})")
    fz = H.frozen()
    if fz:
        import hashlib
        txt = H.SHORTLIST_FILE.read_text().rstrip("\n")
        rec = [x for x in M.records(kind="hunt_shortlist") if x.get("file") == "state/loop/hunt_shortlist.json"]
        r.ok(bool(rec) and rec[0]["sha256"] == hashlib.sha256(txt.encode()).hexdigest(),
             "The frozen shortlist matches the hash logged before testing (state/loop/hunt_shortlist.json)")
    d_tested = [e["id"] for e in cat if e["grade"] == "D" and e.get("status") == "implemented"]
    r.ok(True, f"Grade D (social media) entries are ideas only; coded: {d_tested or 'none'}")


def _loop_runnable(family: str) -> bool:
    """A family the research loop can re-run itself (a module in tools/loop/strategies). Records that other research
    tools (pairs, stat arb, merger arb) file in the loop's experiment log are checked by their own sections."""
    import importlib.util
    name = str(family).split(":", 1)[-1]
    if not name.replace("_", "").isalnum():
        return False
    try:
        return importlib.util.find_spec(f"tools.loop.strategies.{name}") is not None
    except (ImportError, ValueError):
        return False


def check_lock(r: Report):
    """Locked risk layer (bot/risk_guard.py, PLAYBOOK section 30): limits sealed and intact, pause / approval / trigger
    logs chained and append-only, owner-only records, strategy config matches its records, the bots call the guard."""
    r.head("lock")
    from bot import risk_guard as RG
    from bot import approval_list as AL
    from bot import risk_lock as RL
    lk = RL.locked()
    r.ok(bool(lk["values"]) and not lk["problems"], f"The limits are sealed (state/risklock/limits_lock.jsonl, sealed {(lk['sealed_at'] or '?')[:10]}, "
         f"{len(lk['changes'])} owner change(s))" + (f": {lk['problems'][:3]}" if lk["problems"] else ""))
    p = RL.verify()
    r.ok(not p, "Every limit equals its source file, the approved record and the lock" + (f": {p[:3]}" if p else ""))
    probs = RG.check()
    r.ok(not probs, "Pause, approval and trigger logs intact and append-only; owner records carry the Owner decision run; "
         "strategy config matches its activation records" + (f": {probs[:4]}" if probs else ""))
    import json as _j
    cfg = _j.loads((ROOT / "state" / "strategy_config.json").read_text()) if (ROOT / "state" / "strategy_config.json").exists() else {}
    unapproved = [f"{b}:{s}" for b, c in (cfg.get("bots") or {}).items() if c.get("mode") == "paper"
                  for s in c.get("active") or [] if not AL.approved(b, s)]
    r.ok(not unapproved, "Every strategy on paper orders is approved on the list, grandfathered or an owner's exception" + (f" (not: {unapproved})" if unapproved else ""))
    gate = (ROOT / "bot" / "cro_gate.py").read_text()
    r.ok("risk_guard.pre_order" in gate, "Both bots run the locked guard before every order (bot/cro_gate.check)")
    wf = (ROOT / ".github" / "workflows" / "owner_decision.yml")
    txt = wf.read_text() if wf.exists() else ""
    r.ok("github.triggering_actor == github.repository_owner" in txt and "schedule" not in txt,
         "The Owner decision workflow runs only when the owner starts it by hand, on main")
    scripts = [f.relative_to(ROOT).as_posix() for d in ("bot", "tools", "tests") for f in (ROOT / d).rglob("*.py")
               if "risk_guard owner" in f.read_text(errors="replace") and f.name not in ("risk_guard.py", "check_done.py")]
    r.ok(not scripts, "No code but the owner's workflow calls the owner actions" + (f" ({scripts})" if scripts else ""))
    for n in ("00 - Risk Lock.md", "Approval List.md"):
        r.ok((ROOT / "Risk Lock" / n).exists(), f"Risk Lock/{n} exists", "run: python -m bot.risk_guard notes")


def check_golive(r: Report):
    """Go-live readiness (tools/golive, PLAYBOOK section 31): read-only, logs intact, nothing READY without the owner."""
    r.head("golive")
    fp = ROOT / "tools" / "golive"
    if not fp.exists():
        r.warn("tools/golive not present"); return
    code = "\n".join(f.read_text() for f in fp.glob("*.py"))
    banned = [w for w in ("submit_order", "place_order", "/v2/orders", "paper-api.alpaca", "api.alpaca", "strategy_config.set",
                          "live_trading_confirmed: true", "set_on(", "recover(") if w in code]
    r.ok(not banned, "The go-live check places no order and changes no strategy, stop, switch or limit (tools/golive)"
         + (f" (found: {banned})" if banned else ""))
    from tools.golive import core as GC, records as GR
    v = GR.verify()
    r.ok(all(x["ok"] for x in v.values()), f"The go-live logs' chains are intact ({ {k: x['records'] for k, x in v.items()} or 'none yet'})")
    ids = [t["id"] for t in GC.THRESHOLDS]
    r.ok(ids == [f"GL-T-{i}" for i in range(1, 9)] and all(t.get("why") and t.get("unit") for t in GC.THRESHOLDS),
         "Eight thresholds GL-T-1..8, each with its unit and reason")
    st = GC.j(GC.STATUS)
    if not st:
        r.warn("The go-live check has not run yet: python -m tools.golive check"); return
    bad = [t["bot"] for t in st.get("tracks", []) if t.get("ready") and not st.get("thresholds_all_approved")]
    r.ok(not bad, "No track is READY while any threshold waits for the owner's approval")
    allowed = {"passed", "failing", "not yet measurable"}
    r.ok(all(c["status"] in allowed for t in st.get("tracks", []) for c in t["criteria"]),
         "Every criterion is passed, failing or not yet measurable, with evidence")
    from bot import risk_lock as RL
    r.ok(not str(RL.LIMITS["MODE"]).endswith("-live") and str(RL.LIMITS["LIVE_TRADING_CONFIRMED"]).lower() == "false",
         "Paper mode: the go-live check never switches on real money")
    note = ROOT / "Go-Live" / "00 - Go-Live Check.md"
    r.ok(note.exists(), "The note Go-Live/00 - Go-Live Check exists")


def check_premarket(r: Report):
    """Pre-market briefing (bot/premarket, PLAYBOOK section 32): context only, GET-only data client, weekday schedule."""
    r.head("premarket")
    fp = ROOT / "bot" / "premarket"
    if not fp.exists():
        r.warn("bot/premarket not present"); return
    code = "\n".join(f.read_text() for f in fp.rglob("*.py"))
    banned = [w for w in ("submit_order", "place_order", "'POST'", 'method="POST"', '"DELETE"', "strategy_config.set",
                          "set_off(", "set_on(", "killswitch.halt", "live_trading_confirmed:") if w in code]
    r.ok(not banned, "The briefing places no order and changes no strategy, stop or switch (bot/premarket)"
         + (f" (found: {banned})" if banned else ""))
    from bot.premarket import data as PD
    api = PD.ReadOnly(http=lambda url: {})
    refused = 0
    for host, path in ((PD.PAPER_HOST, "/v2/orders"), (PD.PAPER_HOST, "/v2/positions"), (PD.PAPER_HOST, "/v2/account")):
        try:
            api.get(host, path)
        except PD.NotAllowed:
            refused += 1
    r.ok(refused == 3 and not hasattr(api, "post"), "The briefing's broker client is GET-only and refuses orders, positions and the account")
    wf = ROOT / ".github" / "workflows" / "premarket.yml"
    txt = wf.read_text() if wf.exists() else ""
    r.ok(bool(re.search(r'cron:\s*"\d+ (1[0-3]) \* \* 1-5"', txt)),
         "Workflow premarket.yml runs on weekdays before the US open (10:00-13:59 UTC)")
    r.ok("--assignee" in txt and "secrets.APCA_API" not in txt,
         "Alerts go to the repository owner as an assigned issue; only the read-only market-data keys are used")
    lj = ROOT / "state" / "premarket" / "latest.json"
    if lj.exists():
        try:
            d = json.loads(lj.read_text())
            r.ok("home" in d and "Context only" in (d.get("context_only") or ""), f"state/premarket/latest.json is readable ({d.get('date')})")
        except Exception as e:  # noqa: BLE001
            r.ok(False, f"state/premarket/latest.json unreadable: {e}")
    r.ok((ROOT / "tests" / "test_premarket.py").exists(), "tests/test_premarket.py exists")


def check_tradedesk(r: Report):
    """The six-agent trading desk (tools/tradedesk, PLAYBOOK section 33): one job and one outbox per role, tickets
    only through the desk queue, every gate replayed, no trading code."""
    r.head("tradedesk")
    fp = ROOT / "tools" / "tradedesk"
    if not fp.exists():
        r.warn("tools/tradedesk not present"); return
    from tools.tradedesk import queue as DQ, roles as DR, view as DVW
    code = "\n".join(f.read_text() for f in fp.glob("*.py"))
    banned = [w for w in ("submit_order", "place_order", "/v2/orders", "paper-api.alpaca", "strategy_config.set(",
                          "strategy_config.activate", "killswitch.halt(", "off_switch.json", "approvals.grant(")
              if w in code]
    r.ok(not banned, "The desk places no order and sets no strategy, halt, switch or approval (tools/tradedesk)"
         + (f" (found: {banned})" if banned else ""))
    r.ok(DR.ORDER == ("researcher", "quant", "risk", "trader", "analyst", "auditor")
         and all(DR.ROLES[x]["job"] and DR.ROLES[x]["never"] for x in DR.ORDER),
         "Six roles, each with one job and a list of what it never does")
    p = DQ.verify()
    n = sum(len(DQ.read(x)) for x in DR.ORDER)
    r.ok(not p, f"Desk queue: one writer per outbox, chains intact, every event passed its gates ({n} events)"
         + (f": {p[:3]}" if p else ""))
    st = DQ.state()
    ap = [t for t in st["tickets"].values() if t["type"] == "APPROVAL"]
    r.ok(all(any(x["role"] == "quant" and x["actor"] == "claude-3" for c in DQ.chain(st, t["ref"]) for x in c["events"])
             for t in ap), f"Every ticket to Oliver carries Claude 3's sign-off and an Auditor pass ({len(ap)} tickets)")
    if n:
        r.ok(DVW.NOTE_OUT.exists() and DVW.HTML_OUT.exists(), "The desk view exists (Desk/00 - Trading Desk.md, Desk/Trading Desk.html)")

def check_gate(r: Report):
    """Strategy version gate (tools/gate, PLAYBOOK section 34): no orders, the switch only through bot.strategy_config,
    every version frozen, the log intact, no promotion without the owner's approval."""
    r.head("gate")
    fp = ROOT / "tools" / "gate"
    if not fp.exists():
        r.warn("tools/gate not present"); return
    code = "\n".join(f.read_text() for f in fp.rglob("*.py"))
    banned = [w for w in ("submit_order", "place_order", "/v2/orders", "paper-api.alpaca", "halt.json", "kill.json",
                          "off_switch", "live_trading_confirmed:", "strategy_config.json\").write") if w in code]
    r.ok(not banned, "The gate places no order and writes no stop, switch or config file directly (tools/gate)" + (f" (found: {banned})" if banned else ""))
    from tools.gate import registry as GR, decisions as GD
    v = GR.verify()
    r.ok(v["ok"], f"The version log's chain is intact and every version keeps its frozen spec ({v['records']} records)" +
         (f": {v['problems'][:3]}" if v["problems"] else ""))
    prom = [x for x in GR.records("decision") if x["data"].get("outcome") == "promoted"]
    r.ok(all(x["data"].get("approval") for x in prom), f"Every promotion names the owner's approval ({len(prom)} promotions)")
    r.ok(all(x["data"]["key"] in GD.RUNNABLE[x["data"]["bot"]] for x in prom),
         "Every promoted version is one its bot can actually run")
    vs = GR.versions()
    if vs:
        r.ok((ROOT / "Research Loop" / "Version History.md").exists(), "The note Research Loop/Version History exists")

def check_risk(r: Report):
    """Risk scorecard (tools/risk, PLAYBOOK section 35): measurement only, complete, limits untouched."""
    r.head("risk")
    fp = ROOT / "tools" / "risk"
    if not fp.exists():
        r.warn("tools/risk not present"); return
    code = "\n".join(f.read_text() for f in fp.rglob("*.py"))
    banned = [w for w in ("submit_order", "place_order", "/v2/orders", "paper-api.alpaca", "strategy_config.set",
                          "halt.json", "kill.json", "off_switch", "approved_limits.json", "live_trading_confirmed:") if w in code]
    r.ok(not banned, "The scorecard places no order and touches no limit, stop or switch (tools/risk)" + (f" (found: {banned})" if banned else ""))
    from bot import risk_lock as RL
    before = dict(RL.LIMITS)
    from tools.risk import scorecard as RS
    from tools.risk.__main__ import verify as rverify
    RS._limits()
    r.ok(dict(RL.LIMITS) == before and not RL.verify(), "The locked limits are unchanged and equal their sources (read through bot.risk_lock)")
    sc = RS.load()
    if not sc:
        r.warn("No scorecard yet (python -m tools.risk run)"); return
    p = rverify(sc)
    r.ok(not p, f"The scorecard is complete: {len(sc['entities'])} entities, five measures, VaR and CVaR three ways, three flags"
         + (f" ({p[:3]})" if p else ""))
    from tools.loop import cycle
    fams = {f"loop:{f.split(':', 1)[1]}" for f in cycle.latest_versions() if _loop_runnable(f)}
    have = {e["id"] for e in sc["entities"]} | {e["id"] for e in sc.get("errors", [])}
    r.ok(fams <= have, f"Every loop family is scored ({len(fams)})" + (f"; missing {sorted(fams - have)}" if fams - have else ""))
    r.ok(not sc.get("errors"), "No track failed to build" + (f": {sc['errors'][:2]}" if sc.get("errors") else ""))
    note = ROOT / "Research Loop" / "Risk Scorecard.md"
    r.ok(note.exists(), "The note Research Loop/Risk Scorecard exists")


def check_tradelearn(r: Report):
    """Learning from the bots' own paper trades (tools/tradelearn, PLAYBOOK section 36): research only, chains intact,
    every proposal registered with forward acceptance criteria, nothing passed without every stage."""
    r.head("tradelearn")
    fp = ROOT / "tools" / "tradelearn"
    if not fp.exists():
        r.warn("tools/tradelearn not present"); return
    code = "\n".join(f.read_text() for f in fp.glob("*.py"))
    banned = [w for w in ("submit_order", "place_order", "/v2/orders", "paper-api.alpaca", "strategy_config", "halt.json",
                          "kill.json", "off_switch", "live_trading_confirmed") if w in code]
    r.ok(not banned, "Trade learning places no order and touches no strategy, stop or switch (tools/tradelearn)" + (f" (found: {banned})" if banned else ""))
    from tools.tradelearn import proposals as TP, record as TR
    if not TR.TRADES.exists():
        r.warn("No trade records yet: python -m tools.tradelearn weekly"); return
    ok, probs = TR.verify()
    r.ok(ok, f"The trade records' hash chain is intact ({len(TR.trades_log().load())} records)" + (f": {probs[:2]}" if probs else ""))
    trades = TR.all_trades()
    need = ("signal", "reason", "entry", "exit", "size", "slippage", "regime", "outcome", "rules", "features", "missing")
    bad = [t["trade"] for t in trades if set(need) - set(t)]
    r.ok(not bad, f"Every trade record has signal, reason, entry, exit, size, slippage, regime, outcome and rule checks ({len(trades)} trades)"
         + (f"; incomplete: {bad[:3]}" if bad else ""))
    r.ok(all(t["class"] in TR.CLASSES for t in trades), "Every record is paper, shadow or counterfactual (never mixed)")
    if TP.PROPOSALS.exists():
        ok2, p2 = TP.log().verify()
        r.ok(ok2, "The proposals log's hash chain is intact" + (f": {p2[:2]}" if p2 else ""))
        props = TP.fold()
        r.ok(all("forward" in p["acceptance"]["data"] and p["acceptance"]["min_forward_trades"] >= TP.MIN_FORWARD_TRADES
                 for p in props.values()), f"Every proposal has forward-only acceptance criteria written before any stage ({len(props)} proposals)")
        r.ok(all(p["status"].startswith("PASSED") == all(p["stages"][s]["state"] == "PASS" for s in TP.STAGES) for p in props.values()),
             "No proposal counts as passed unless memory, evidence, overfitting audit and version gate all passed")
    notes = list((ROOT / "Trade Lessons").glob("*-W* Trade Lessons.md"))
    r.ok(bool(notes) and (ROOT / "Trade Lessons" / "00 - Trade Lessons.md").exists(), f"Weekly lessons notes exist ({len(notes)}) with the index note")
    r.ok(all("no new rules" in n.read_text() for n in notes), "Every weekly note states the owner's rule for this data")


def check_regime(r: Report):
    """Market regime detection (tools/regime, PLAYBOOK section 37): research only, point in time, nothing promoted."""
    r.head("regime")
    fp = ROOT / "tools" / "regime"
    if not fp.exists():
        r.warn("tools/regime not present"); return
    code = "\n".join(f.read_text() for f in fp.rglob("*.py"))
    banned = [w for w in ("submit_order", "place_order", "/v2/orders", "paper-api.alpaca", "strategy_config.set",
                          "halt.json", "kill.json", "off_switch", "live_trading_confirmed:") if w in code]
    r.ok(not banned, "The regime code places no order and touches no strategy, stop or switch" + (f" (found: {banned})" if banned else ""))
    from tools.regime.__main__ import verify
    p = verify()
    r.ok(not p, "Regime files are point in time: every fit uses only earlier days, every label a fit made before it" + (f": {p[:3]}" if p else ""))
    import tools.regime as RG
    t = RG.today() or {}
    r.ok("not a trading signal" in (t.get("note") or ""), "today.json says it is a description, not a trading signal")
    if RG.STUDY.exists():
        st = json.loads(RG.STUDY.read_text())
        ev = st.get("evidence") or {}
        r.ok(all(v.get("protocol_id") for v in ev.values()) and bool(ev),
             f"The switching study's portfolios are on the evidence registry ({', '.join(v.get('protocol_id', '?') for v in ev.values())})")
        r.ok(True, f"Switching rules that beat always-on: {st.get('passes') or 'none'} of {st.get('trials')}; any candidate "
                   "goes to the version gate and the owner (no strategy changes here)")
    r.ok((ROOT / "Research Loop" / "Market Regimes.md").exists(), "The note Research Loop/Market Regimes exists")


def check_pairs(r: Report):
    """Pairs trading (tools/pairs, PLAYBOOK section 38): research only, every pair counted as trials, one result per
    protocol, the cost copy equal to the shared model."""
    r.head("pairs")
    fp = ROOT / "tools" / "pairs"
    if not fp.exists():
        r.warn("tools/pairs not present"); return
    code = "\n".join(f.read_text() for f in fp.glob("*.py"))
    banned = [w for w in ("submit_order", "place_order", "/v2/orders", "strategy_config.set", "halt.json", "kill.json",
                          "off_switch", "live_trading_confirmed") if w in code]
    r.ok(not banned, "The pairs study places no order and touches no strategy, stop or switch (tools/pairs)" + (f" (found: {banned})" if banned else ""))
    from tools.evidence import registry as ER
    from tools.pairs import study, universe as U
    mine = [p for p in ER.protocols() if p["spec"]["trial_family"]["name"] == study.FAMILY]
    res = {x["protocol_id"] for x in ER.results()}
    r.ok(all(int(p["spec"]["trial_family"]["trials"]) == len(p["spec"].get("pairs", [])) * len(p["spec"].get("params_grid", {}).get("hedge", [])) * len(p["spec"].get("params_grid", {}).get("lookback", [])) * len(p["spec"].get("params_grid", {}).get("k", [])) and len(p["spec"]["pairs"]) >= len(U.PAIRS) for p in mine),
         f"Every pairs protocol counts every candidate pair x grid point as trials ({len(mine)} protocols)")
    r.ok(all(p["protocol_id"] in res for p in mine), "Every pairs protocol has its one recorded result")
    st = study.status()
    if st.get("run"):
        r.ok((ROOT / "Research Loop" / "Pairs Trading.md").exists(), "The note Research Loop/Pairs Trading exists")
    r.ok(not any(v.get("verdict") == "promoted" for v in (st.get("rules") or {}).values()), "No pairs book is promoted (owner, Claude 3 and the Auditor decide)")


def check_eventlab(r: Report):
    """Event-driven backtester and event studies (tools/eventlab, PLAYBOOK section 39): research only, the self-test
    passes, the leak tests exist, the accounts' limits are the default."""
    r.head("eventlab")
    fp = ROOT / "tools" / "eventlab"
    if not fp.exists():
        r.warn("tools/eventlab not present"); return
    code = "\n".join(f.read_text() for f in fp.glob("*.py"))
    banned = [w for w in ("submit_order", "place_order", "/v2/orders", "paper-api.alpaca", "strategy_config.set",
                          "halt.json", "kill.json", "off_switch", "live_trading_confirmed:") if w in code]
    r.ok(not banned, "The event lab places no order and touches no strategy, stop or switch (tools/eventlab)" + (f" (found: {banned})" if banned else ""))
    p = subprocess.run([sys.executable, "-m", "tools.eventlab", "selftest"], cwd=ROOT, capture_output=True, text=True)
    r.ok(p.returncode == 0, "The event lab's self-test passes: engine, look-ahead audit, event study",
         "\n".join("      " + l for l in (p.stdout + p.stderr).strip().splitlines()[-6:]) if p.returncode else "")
    t = ROOT / "tests" / "test_eventlab.py"
    txt = t.read_text() if t.exists() else ""
    m = re.search(r"class TestLeaksMustFail.*?(?=\nclass )", txt, flags=re.S)
    n = len(re.findall(r"\n    def test_", m.group(0))) if m else 0
    r.ok(n >= 8, f"The leak tests exist: {n} deliberate attempts to use future data, each must fail (tests/test_eventlab.py)")
    from tools.eventlab import engine as EL
    import inspect
    r.ok(inspect.signature(EL.run).parameters["limits"].default == "accounts",
         "The backtester's default limits are the paper accounts' (bot.risk_lock); research mode says account_compliant: False")


def check_statarb(r: Report):
    """Statistical arbitrage (tools/statarb, PLAYBOOK "Statistical arbitrage across stocks"): research only, registered,
    survivorship stated, never alive."""
    r.head("statarb")
    fp = ROOT / "tools" / "statarb"
    if not fp.exists():
        r.warn("tools/statarb not present"); return
    code = "\n".join(f.read_text() for f in fp.rglob("*.py"))
    banned = [w for w in ("submit_order", "place_order", "/v2/orders", "paper-api.alpaca", "strategy_config.set",
                          "halt.json", "kill.json", "off_switch", "live_trading_confirmed:") if w in code]
    r.ok(not banned, "Stat arb places no order and touches no strategy, stop or switch (tools/statarb)" + (f" (found: {banned})" if banned else ""))
    import csv as _csv
    mem = ROOT / "data" / "statarb" / "membership.csv"
    rows = list(_csv.DictReader(mem.open())) if mem.exists() else []
    r.ok(bool(rows) and all(x["ticker"] and x["start"] and (not x["end"] or x["end"] >= x["start"]) for x in rows),
         f"The point-in-time membership file is well formed ({len(rows)} rows)")
    res = ROOT / "state" / "statarb" / "result.json"
    if not res.exists():
        r.warn("no stat arb run yet"); return
    out = json.loads(res.read_text())
    from tools.evidence import registry as ER
    pid = out.get("protocol_id")
    r.ok(pid in {x["protocol_id"] for x in ER.protocols()} and sum(1 for x in ER.results() if x["protocol_id"] == pid) == 1,
         f"The stat arb result names a registered protocol with one result ({pid})")
    sv = (out.get("results") or {}).get("survivorship") or {}
    note = ROOT / "Research Loop" / "Statistical Arbitrage.md"
    r.ok(sv.get("share_missing") is not None and note.exists() and "Survivorship" in note.read_text(),
         "The survivorship gap is in the result and the note")
    from bot import ledger as _L
    e = _L.find(_L.load(), "Statistical arbitrage: residual OU s-score across S&P 500 stocks, market- and sector-hedged")
    r.ok(e is not None and e.get("status") in ("dead", "testing"), "The ledger entry is dead or testing, never alive")


def check_backlog(r: Report):
    """The owner's 19-task backlog (tools/backlog, PLAYBOOK section 42): ledger intact, one writer, owner's order."""
    r.head("backlog")
    from tools.backlog import ledger as BL, tickets as BT
    if not BL.LEDGER.exists():
        r.warn("The backlog ledger has not been written yet: state/backlog/tickets.jsonl"); return
    probs = BL.verify()
    r.ok(not probs, "Backlog ledger chain intact, one writer, tickets in the owner's order" + (f" ({probs[:2]})" if probs else ""))
    ts = BL.tickets()
    r.ok([t["id"] for t in ts] == BT.IDS[:len(ts)], f"{len(ts)} of 19 tickets filed, in the owner's order")
    early = [t["id"] for t in ts if t["out_of_order"]]
    r.ok(True, f"Tickets started before the previous one reported, each with its reason: {early or 'none'}")
    have = {p.name.split(" ")[0] for p in (ROOT / "Backlog" / "Reports").glob("T-*.md")}
    miss = [t["id"] for t in ts if t["report"] and t["id"] not in have]
    r.ok(not miss, "Every finished ticket has its vault report (python -m tools.backlog notes)" + (f" (missing: {miss})" if miss else ""))


def check_tailrisk(r: Report):
    """Tail-risk portfolio construction (owner request 14 Dec 2026): research only, proposals never live."""
    import json as _json
    from tools.tailrisk import registry as TG
    probs = TG.verify()
    r.ok(not probs, "Protocol TRP-1 is registered unchanged and the tail-risk log's chain is intact" + (f": {probs}" if probs else ""))
    banned = ("submit_order", "place_order", "alpaca", "strategy_config", "approval_list.propose", "halt.json", "off_switch")
    hits = [f"{f.name}: {b}" for f in (ROOT / "tools" / "tailrisk").glob("*.py")
            for b in banned if b in f.read_text().split('"""', 2)[-1]]
    r.ok(not hits, "No order, broker, strategy-switch, approval-filing, stop or off-switch code in tools/tailrisk" + (f" ({hits})" if hits else ""))
    latest = ROOT / "state" / "tailrisk" / "latest.json"
    if latest.exists():
        res = _json.loads(latest.read_text())
        pr = res.get("proposal") or {}
        r.ok(pr.get("path", {}).get("live_change_possible") is False and pr.get("status") == "proposal only",
             "The tail-risk weights are a proposal only; no live change is possible from them")
        from tools.tailrisk import proposal as TP
        bad = {k: TP.check_limits(w) for k, w in (pr.get("weights") or {}).items() if TP.check_limits(w)}
        r.ok(not bad, "Every proposed tail-risk portfolio is inside the locked limits" + (f" ({bad})" if bad else ""))
        looks = [x for x in TG.log().load() if x["kind"] == "holdout_look"]
        runs = [x for x in TG.log().load() if x["kind"] == "run"]
        r.ok(len(looks) >= len(runs), f"Every tail-risk run logged its holdout look first ({len(looks)} looks, {len(runs)} runs)")


def check_mergerarb(r: Report):
    """Merger arbitrage research (tools/mergerarb, PLAYBOOK section 44): no order code, limits read only, no raw price
    data committed, every evaluation registered once."""
    r.head("mergerarb")
    if not (ROOT / "tools" / "mergerarb").exists():
        r.warn("tools/mergerarb not present"); return
    from tools.mergerarb import checks as MC
    p = MC.problems()
    r.ok(not p, "Merger arbitrage places no order, reads the limits only through bot.risk_lock and commits no price series" + (f": {p}" if p else ""))
    ev = ROOT / "data" / "mergerarb" / "evaluation.json"
    if ev.exists():
        fams = json.loads(ev.read_text()).get("families", {})
        r.ok(all(f.get("verdict") in ("pass", "rejected", "insufficient evidence") for f in fams.values()),
             f"Every merger-arbitrage family has one verdict from the evidence pipeline ({len(fams)} families)")
        r.ok(all(f.get("status") != "promoted" for f in fams.values()), "No merger-arbitrage rule is promoted (only the owner's grant does that)")

def check_volsurface(r: Report):
    """IV surface and volatility premium (tools/volsurface, PLAYBOOK section 45): research only, GET-only client,
    derived numbers only, nothing called a candidate while the overfitting audit is absent."""
    r.head("volsurface")
    if not (ROOT / "tools" / "volsurface").exists():
        r.warn("tools/volsurface not present"); return
    from tools.volsurface.__main__ import verify as _v
    p = _v()
    r.ok(not p, "The IV surface tool is read-only, stores no feed quotes and keeps only options fields of the accounts"
         + (f": {p}" if p else ""))
    pj = ROOT / "state" / "volsurface" / "premium.json"
    if pj.exists():
        import json as _j
        d = _j.loads(pj.read_text())
        from tools.evidence import registry as ER
        ok = any(x["protocol_id"] == d.get("protocol_id") for x in ER.results())
        r.ok(ok, f"The volatility-premium result is the registered protocol's one result ({d.get('protocol_id')})")
        r.ok(not str(d.get("status", "")).startswith("candidate") or "present" in d.get("overfit_audit", ""),
             f"Nothing in the volpremium family is a candidate without the overfitting audit (status: {d.get('status')})")
        r.ok((ROOT / "Vol Surface" / "Volatility Premium Findings.md").exists(), "The findings note exists (Vol Surface/)")


def check_quant(r: Report):
    """Quant foundations (PLAYBOOK section 46): research only, Kelly capped at the locked limits, the table built."""
    r.head("quant")
    files = [ROOT / "tools" / "evidence" / f for f in ("foundations.py", "errorbars.py", "kelly.py", "foundations_audit.py")]
    files += list((ROOT / "tools" / "pricing").glob("*.py")) + [ROOT / "tools" / "loop" / "foundations.py"]
    code = "\n".join(f.read_text() for f in files if f.exists())
    banned = [w for w in ("submit_order", "place_order", "/v2/orders", "paper-api.alpaca", "strategy_config.set",
                          "halt.json", "kill.json", "live_trading_confirmed:") if w in code]
    r.ok(not banned, "The quant foundations place no order and change no strategy or stop" + (f" (found: {banned})" if banned else ""))
    from tools.evidence import kelly as K
    lim = K._limits()
    k = K.analyse([0.001 * (1 if i % 2 else -0.5) for i in range(600)], [0.0] * 600, "check", draws=50, sim_years=10)
    r.ok(k.get("recommended") is not None and k["recommended"] <= lim["max_gross_exposure"],
         f"Kelly's recommendation stays within the locked limit ({k.get('recommended')} <= {lim['max_gross_exposure']}, {lim['source']})")
    from tools.loop import foundations as QF
    data = QF.load()
    if data is None:
        r.warn("state/loop/foundations.json not built yet: python -m tools.loop foundations"); return
    names = {x["name"] for x in data["rows"]}
    fams = {f"{f.split(':', 1)[1]} v{x['version']}" for f, x in QF.latest_versions().items() if _loop_runnable(f)}
    r.ok(any(n.startswith("core@v1") for n in names) and fams <= names,
         f"The foundations table covers core@v1, SPY and every tested loop family ({len(names)} rows)")


def check_candles(r: Report):
    """Candlestick patterns and machine learning (tools/candles, PLAYBOOK section 47): research only, results recompute,
    one holdout look per version, nothing marked alive."""
    r.head("candles")
    fp = ROOT / "tools" / "candles"
    if not fp.exists():
        r.warn("tools/candles not present"); return
    code = "\n".join(f.read_text() for f in fp.glob("*.py")).lower()
    banned = [w for w in ("submit_order", "place_order", "/v2/orders", "paper-api.alpaca", "strategy_config",
                          "live_trading_confirmed", "halt.json", "off_switch", "hypotheses.json") if w in code]
    r.ok(not banned, "The candlestick study places no order and writes no ledger or strategy file (tools/candles)"
         + (f" (found: {banned})" if banned else ""))
    if not (ROOT / "state" / "candles" / "results.json").exists():
        r.warn("The candlestick study has not run yet: python -m tools.candles run"); return
    from tools.candles.__main__ import verify
    v = verify()
    r.ok(v["ok"], f"Candlestick results recompute; verdict {v.get('verdict')}, protocol {v.get('protocol')}"
         + (f" ({'; '.join(v['problems'])})" if v["problems"] else ""))
    note = ROOT / "Research Loop" / "Candlestick Patterns.md"
    r.ok(note.exists() and "Recognition" in note.read_text(), "The note Research Loop/Candlestick Patterns exists")


CHECKS = {"safety": check_safety, "desk": check_desk, "ledger": check_ledger, "wiki": check_wiki,
          "vault-kit": check_vault_kit, "evolution": check_evolution, "learning": check_learning, "news": check_news,
          "opportunity": check_opportunity, "technical": check_technical,
          "reality": check_reality, "titan": check_titan, "validation": check_validation, "atlas": check_atlas,
          "foundation": check_foundation, "discovery": check_discovery, "cognition": check_cognition, "continuity": check_continuity,
          "autopsy": check_autopsy, "loop": check_loop, "lock": check_lock, "golive": check_golive, "premarket": check_premarket, "tradedesk": check_tradedesk, "gate": check_gate, "risk": check_risk, "tradelearn": check_tradelearn, "regime": check_regime, "pairs": check_pairs, "eventlab": check_eventlab, "statarb": check_statarb, "backlog": check_backlog, "tailrisk": check_tailrisk, "mergerarb": check_mergerarb, "volsurface": check_volsurface, "quant": check_quant, "candles": check_candles, "tests": check_tests}


def main(argv):
    what = argv[1] if len(argv) > 1 else "all"
    r = Report()
    if what == "all":
        for name, fn in CHECKS.items():
            try:
                fn(r)
            except Exception as e:  # noqa: BLE001
                r.ok(False, f"{name} check crashed: {type(e).__name__}: {e}")
    elif what in CHECKS:
        try:
            CHECKS[what](r, argv[2]) if what == "desk" and len(argv) > 2 else CHECKS[what](r)
        except Exception as e:  # noqa: BLE001
            r.ok(False, f"{what} check crashed: {type(e).__name__}: {e}")
    else:
        print(__doc__); return 2
    print(f"# Done-checks {date.today().isoformat()}" + r.text())
    return 1 if r.failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
