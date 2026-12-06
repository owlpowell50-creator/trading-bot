---
categories:
  - "[[Evergreen]]"
created: 2026-12-06
source: "data/fb68/sec/CIK0001652044.json.gz (Alphabet companyfacts: dei holds EntityPublicFloat only); data/fb64/cases/*/results/shares_recheck.json (BOT 3, 10-K instances)"
tags:
  - evergreen
---

# Per-class share counts are missing from SEC companyfacts

## Idea

SEC companyfacts keeps only facts without dimensions. A company with several share classes reports its cover-page share count per class,
which is a dimensional fact, so the count disappears: Alphabet's companyfacts has no `EntityCommonStockSharesOutstanding` at all, only
`EntityPublicFloat`. The per-class counts are in each 10-K's own XBRL instance, which BOT 3's shares recheck reads. Even there, older cover
pages list classes without a trading symbol per class, so the Brain cannot tell which class its ticker trades as: 13 FB63.1 and FB64 cases
are UNRESOLVED or PARTIAL for this reason (GoDaddy, News Corp, Telephone and Data Systems, Estee Lauder among them).

## Why it matters

Market value is each economic class's count times its own price. Without the class mapping, a valuation either drops a class (too low) or
multiplies the wrong count by the wrong price. Weighted-average share counts for EPS are not affected: they are undimensioned.

## Related

- [[Share classes change who controls a company but not how its earnings are divided]]
- [[A ticker is an identity only on a date]]
- [[Financial data defect registry]]
