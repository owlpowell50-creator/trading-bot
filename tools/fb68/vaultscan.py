"""
Vault scanner (Financial Brain 68.0): counts notes, links, broken links, orphans, tags and the colour-group coverage of a
folder of Markdown notes. Standard library only, so the same file runs on the owner's Mac against the vault and here against
the repo: `python3 tools/fb68/vaultscan.py <folder> [graph.json]`.

Definitions (written once, used for every before/after comparison):
  note           a .md file outside .obsidian, .trash, .git, node_modules
  wikilink       [[target]], [[target|alias]], [[target#heading]]; embeds ![[...]] count too
  resolved       the target's last path part matches a note name (case-insensitive) or an existing non-md file
  orphan         a note with no resolved link in or out
  substantive    at least 150 words of body text outside frontmatter, code blocks and tables of links, and at least one
                 number or one link to a source (a filing, a URL, a data file)
"""
from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter

LINK = re.compile(r"!?\[\[([^\]|#^]+)(?:[#^][^\]|]*)?(?:\|[^\]]*)?\]\]")
SKIP = {".obsidian", ".trash", ".git", "node_modules", "__pycache__", ".pytest_cache"}


def walk(root: str):
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in SKIP]
        for f in fn:
            yield os.path.relpath(os.path.join(dp, f), root)


def split_frontmatter(t: str):
    if t.startswith("---"):
        parts = t.split("\n---", 1)
        if len(parts) == 2:
            return parts[0][3:], parts[1].lstrip("-\n")
    return "", t


def tags_of(t: str) -> set:
    fm, body = split_frontmatter(t)
    out = set(re.findall(r"(?:^|\s)#([A-Za-z][\w/-]+)", body))
    m = re.search(r"^tags:\s*\n((?:\s*-\s*.+\n?)+)", fm, re.M)
    if m:
        out |= {x.strip().strip('"').lstrip("#") for x in re.findall(r"-\s*(.+)", m.group(1))}
    m = re.search(r"^tags:\s*\[(.+)\]", fm, re.M)
    if m:
        out |= {x.strip().strip('"').lstrip("#") for x in m.group(1).split(",")}
    return out


def substantive(t: str) -> bool:
    fm, body = split_frontmatter(t)
    body = re.sub(r"```.*?```", " ", body, flags=re.S)
    words = re.findall(r"[A-Za-z][A-Za-z'-]+", body)
    has_evidence = bool(re.search(r"\d", body)) or "http" in body or "sec.gov" in body or ".json" in body
    return len(words) >= 150 and has_evidence


def scan(root: str, graph: str = None) -> dict:
    files = list(walk(root))
    notes = {p: open(os.path.join(root, p), encoding="utf-8", errors="replace").read() for p in files if p.endswith(".md")}
    other = {os.path.basename(p).lower() for p in files if not p.endswith(".md")}
    names = {}
    for p in notes:
        names.setdefault(os.path.basename(p)[:-3].lower(), p)
    links = resolved = 0
    broken = Counter()
    inbound, outbound = Counter(), Counter()
    broken_in = Counter()
    for p, t in notes.items():
        for m in LINK.findall(t):
            tgt = m.strip().split("/")[-1]
            low = tgt.lower()
            key = low[:-3] if low.endswith(".md") else low
            links += 1
            if key in names:
                resolved += 1
                if names[key] != p:
                    inbound[names[key]] += 1
                    outbound[p] += 1
            elif low in other:
                resolved += 1
            else:
                broken[tgt] += 1
                broken_in[p] += 1
    tagc = Counter()
    for t in notes.values():
        for x in tags_of(t):
            tagc[x] += 1
    fam = lambda pre: {k: v for k, v in sorted(tagc.items()) if k.startswith(pre)}
    res = {
        "root": os.path.abspath(root), "notes": len(notes),
        "notes_by_top_folder": dict(Counter(p.split(os.sep)[0] if os.sep in p else "(root)" for p in notes).most_common()),
        "substantive_notes": sum(1 for t in notes.values() if substantive(t)),
        "wikilinks": links, "resolved_links": resolved, "broken_links": sum(broken.values()), "broken_targets": len(broken),
        "broken_top": broken.most_common(15), "notes_with_broken_links": dict(broken_in.most_common(15)),
        "orphans": sorted(p for p in notes if inbound[p] == 0 and outbound[p] == 0),
        "domain_tags": fam("domain/"), "sector_tags": fam("sector/"), "type_tags": fam("type/"),
    }
    res["orphan_count"] = len(res["orphans"])
    if graph and os.path.exists(graph):
        g = json.load(open(graph))
        groups = g.get("colorGroups", [])
        res["colour_groups"] = len(groups)
        matched = Counter()
        for p, t in notes.items():
            tg = tags_of(t)
            for i, cgp in enumerate(groups):
                q = cgp["query"]
                if q.startswith("tag:#") and q[5:] in tg:
                    matched[q] += 1
                    break
                if q.startswith("path:") and q[5:].strip('"') and q[5:].strip('"') in p:
                    matched[q] += 1
                    break
        res["colour_groups_matching_a_note"] = len(matched)
        res["notes_coloured"] = sum(matched.values())
    return res


if __name__ == "__main__":
    r = scan(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    json.dump(r, sys.stdout, indent=1)
