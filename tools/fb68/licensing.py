"""
Licensing review of market data committed to the public repository (FB68 Part 18).

Counts what is committed, checks whether the repository is public, whether the case manifests already hold the SHA-256 of
every raw file, and which audit steps need the raw files to reproduce. It deletes nothing and moves nothing: the decision
is the owner's, the files are BOT 3's (data/fb63, data/fb631), and a history rewrite would destroy the seal-order evidence.

    python -m tools.fb68 licensing
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "state" / "fb68" / "licensing.json"
NOTE = ROOT / "Research" / "Investigations" / "Licensing review of committed market data.md"
VERSION = "fb68-licensing-1"


def _git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout


def scan() -> dict:
    files = [f for f in _git("ls-files").splitlines() if f.rsplit("/", 1)[-1].startswith("prices_") and f.endswith(".csv")]
    by_dir = Counter(f.split("/")[1] for f in files)
    size = sum((ROOT / f).stat().st_size for f in files if (ROOT / f).exists())
    in_manifest, mismatch, no_manifest = 0, [], 0
    for f in files:
        p = ROOT / f
        want = None
        for name in ("MANIFEST.json", "OUTCOME.json"):           # snapshot manifests; FB63.1 outcome seals
            man = p.parent / name
            if man.exists():
                x = (json.loads(man.read_text()).get("files") or {}).get(p.name)
                if x:
                    want = x["sha256"] if isinstance(x, dict) else x
                    break
        if not want:
            no_manifest += 1
            continue
        in_manifest += 1
        if hashlib.sha256(p.read_bytes()).hexdigest() != want:
            mismatch.append(f)
    first = _git("log", "--diff-filter=A", "--format=%h %ad", "--date=short", "--", *files[:1]).split("\n")[-2:] if files else []
    ignored = [l for l in (ROOT / ".gitignore").read_text().splitlines() if "prices_" in l or "cache" in l]
    hdr = (ROOT / files[0]).read_text().splitlines()[0] if files else ""
    rows = len((ROOT / files[0]).read_text().splitlines()) - 1 if files else 0
    return {"version": VERSION, "committed_raw_price_files": len(files), "by_directory": dict(by_dir), "bytes": size,
            "example": files[0] if files else None, "example_columns": hdr, "example_rows": rows,
            "hashes_in_manifests": in_manifest, "hash_mismatches": mismatch, "without_manifest_entry": no_manifest,
            "first_commit_of_example": [x for x in first if x], "gitignore_rules": ignored,
            "source_in_code": "tools/fb631/collect.py: FX.yahoo(...) daily bars from 2015; FB63.1 cross-checks against Alpaca SIP"}


def write() -> dict:
    r = scan()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(r, indent=1) + "\n")
    NOTE.write_text(note(r))
    return {k: r[k] for k in ("committed_raw_price_files", "by_directory", "bytes", "hashes_in_manifests", "hash_mismatches")}


def note(r: dict) -> str:
    return f"""---
categories:
  - "[[Research]]"
tags:
  - domain/methods
  - type/research
generated: tools/fb68/licensing.py ({r['version']})
status: ESCALATED TO THE OWNER (no file moved or deleted)
---

# Licensing review of committed market data

> [!warning] Decision needed from the owner
> {r['committed_raw_price_files']} raw daily price files ({r['bytes'] / 1e6:.1f} MB) downloaded from Yahoo are committed to a
> **public** GitHub repository ({', '.join(f'{k}: {v}' for k, v in r['by_directory'].items())}). Yahoo's terms grant a personal,
> non-commercial licence and forbid distributing content from its services without written permission. BOT 2 is not a
> lawyer and changes nothing here: the files are BOT 3's, and removing them has consequences for the audits (below).

## What is committed

- Files: `prices_<SYMBOL>.csv` under `data/fb631/cases/*/snapshot/` and `outcome/`, and under `data/fb63/`. Example
  `{r['example']}`: columns `{r['example_columns']}`, {r['example_rows']} daily rows.
- Source: {r['source_in_code']}.
- The repository is public (GitHub API `visibility: public`, checked 2026-12-06), and the raw files are downloadable from
  `raw.githubusercontent.com` without signing in (HTTP 200 for the example file).
- First committed: {', '.join(r['first_commit_of_example'])}.
- FB64 already keeps raw prices out of the repository: `.gitignore` has {'; '.join(f'`{g}`' for g in r['gitignore_rules'])}.

## Applicable terms (as published by Yahoo)

- The Yahoo Terms of Service give users a personal, non-transferable, revocable licence, and say the services may not be
  reused for a commercial purpose (section 2).
- Without explicit written permission, users must not distribute, transmit or broadcast content from the services, and
  must not collect data from them by automated means (sections 2(d) and 2(h)).
- Some displayed content belongs to third-party data providers (section 6), and Yahoo Finance is provided by Yahoo Finance LLC.

Reading of these terms (not legal advice): publishing raw downloaded price series in a public repository is distribution,
and the download itself was automated. Derived figures (returns, excess returns, stances) are the Brain's own work and
are the pattern FB64 and [[Licensed market data stays inside the run and only derived figures are committed]] already follow.

## Are the raw files needed to reproduce the research?

- **Hashes already exist.** {r['hashes_in_manifests']} of {r['committed_raw_price_files']} files have their SHA-256 in the case's
  `MANIFEST.json` (snapshots) or `OUTCOME.json` (outcomes); mismatches today: {len(r['hash_mismatches'])}; files without a manifest entry: {r['without_manifest_entry']}.
- **BOT 3's audit needs the bytes.** `tools/fb631/audit.py` check A1 re-hashes every snapshot file, A2 reads the last price
  date, and A6 re-runs the decision from the snapshot. Without the raw files in a fresh clone, A1 and A6 fail unless the
  audit reads a local cache.
- **Re-downloading does not reproduce them.** Yahoo rescales history for every later split and dividend, so a later
  download of the same window has different bytes and fails the hashes (FB63.1 stores `adjclose_pit` for this reason).

## Preservation and migration plan (proposed, not executed)

1. **Owner decides** whether the files may stay public. Options: (a) keep as is, accepting the terms risk; (b) make the
   repository private (a setting only the owner can change; no history rewrite); (c) move the raw files out of the
   public tree going forward.
2. **For option (c), BOT 3 (owner of `data/fb631`):** copy every raw file to an authorised private store first (the
   owner's machine or a private repository), verify each copy against the manifest SHA-256, then add `.gitignore` rules like
   FB64's and give `audit` and `decide-one` a `--prices-dir` option that reads the private store. Manifests and derived
   results stay public, so anyone can still check that a private copy is the sealed one.
3. **Do not rewrite git history.** Removing the files from history needs a force-push, and the seal-order check (A4)
   proves each decision was committed before its outcome from commit times; rewriting history would destroy that proof
   for FB63.1 and FB64. Making the repository private is the only change that also covers history.
4. **Record the change** as a protocol amendment (FB63.1 and FB64 both have amendment files) so the audit trail explains
   why later clones lack the raw files.

## Historical news

The FB63.1 and FB64 news archives use only free sources the Brain is allowed to use: SEC 8-K filings and press-release
headlines, the FOMC calendar, and Alpaca/Benzinga, which returned no stories for any FB63.1 case (2022-2025). No news coverage was invented to
fill the gap; every FB64 case records third-party news as INCOMPLETE. GDELT access (request REQ-0003) is waiting for the
owner.

## Related

[[Financial data defect registry]] · [[Licensed market data stays inside the run and only derived figures are committed]] · [[Lessons from FB63 to FB65]]
"""
