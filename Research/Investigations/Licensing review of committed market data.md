---
categories:
  - "[[Research]]"
tags:
  - domain/methods
  - type/research
generated: tools/fb68/licensing.py (fb68-licensing-1)
status: ESCALATED TO THE OWNER (no file moved or deleted)
---

# Licensing review of committed market data

> [!warning] Decision needed from the owner
> 163 raw daily price files (19.5 MB) downloaded from Yahoo are committed to a
> **public** GitHub repository (fb63: 6, fb631: 157). Yahoo's terms grant a personal,
> non-commercial licence and forbid distributing content from its services without written permission. BOT 2 is not a
> lawyer and changes nothing here: the files are BOT 3's, and removing them has consequences for the audits (below).

## What is committed

- Files: `prices_<SYMBOL>.csv` under `data/fb631/cases/*/snapshot/` and `outcome/`, and under `data/fb63/`. Example
  `data/fb63/outcome/prices_SMR.csv`: columns `date,open,high,low,close,volume,adjclose_pit`, 304 daily rows.
- Source: tools/fb631/collect.py: FX.yahoo(...) daily bars from 2015; FB63.1 cross-checks against Alpaca SIP.
- The repository is public (GitHub API `visibility: public`, checked 2026-12-06), and the raw files are downloadable from
  `raw.githubusercontent.com` without signing in (HTTP 200 for the example file).
- First committed: 3868e14 2026-12-05.
- FB64 already keeps raw prices out of the repository: `.gitignore` has `__pycache__/`; `data/series_cache.json`; `# FB63.1 caches (SEC bulk extracts, Alpaca daily bars): Actions cache only, never committed`; `data/fb631/cache/`; `# FB64: raw Yahoo/Alpaca prices stay in the run's cache, never in the repo (their SHA-256 are in the case manifests)`; `data/fb64/cases/*/snapshot/prices_*.csv`; `data/fb64/cases/*/outcome/prices_*.csv`; `# FB69.1: SEC bulk archives and the classified per-filer facts stay in the Actions cache (fb691-sec-*), never committed`.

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

- **Hashes already exist.** 163 of 163 files have their SHA-256 in the case's
  `MANIFEST.json` (snapshots) or `OUTCOME.json` (outcomes); mismatches today: 0; files without a manifest entry: 0.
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
