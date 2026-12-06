---
categories:
  - "[[Evergreen]]"
created: 2026-12-06
source: "PROJECT REALITY consensus extraction (bot/reality/consensus.py; state/reality/consensus_summary.json and consensus_*.json, built 6 Dec 2026 from the Alpaca news API, Fiscal.ai items); reviewed in Financial Brain 69.1 Phase 8"
tags:
  - evergreen
---

# An estimate quoted after the release is not what the market knew before it

## Idea

Most consensus figures in a news archive arrive inside the results article: "revenue of $X billion versus the consensus estimate of $Y billion". The figure is the pre-release consensus, but a system reading the archive could only see it after the release. Of 24 NVIDIA, Costco and Visa releases checked, 8 fall inside the feed's archive (which starts in April-May 2026) and 5 of those have a consensus estimate; only 1 was published before its release (NVIDIA, 19 May 2026, a day before its results); the other 4 came after (for Visa's 27 Oct 2026 results, the article quoting the FactSet consensus was published 26 minutes after the release).

Each estimate therefore carries its own publication time and a flag `usable_before_the_release`. A post-release estimate measures the surprise; it is never an input to a decision dated before the release.

## Why it matters

A backtest that treats the quoted consensus as known beforehand gets a perfect expectation for free and overstates any "beat the estimate" strategy. The reverse mistake also costs: dropping the post-release figures would lose the only measurement of most surprises. Keeping both, labelled by when they could be read, keeps the history honest and useful.

## Related

- [[Beating its own guidance is not a surprise to the market]]
- [[A backtest must use the numbers as first filed]]
- [[A data feed's live payload can differ from its documentation]]
- [[00 - PROJECT REALITY Command Center]]
