---
categories:
  - "[[Evergreen]]"
created: 2026-12-06
source: "Financial Brain 69.1 (tools/fb691/facts.py check_shares, state/fb691/quality.json C_share_counts, registry amendment 11, GitHub run 47672311983, 6 Dec 2026)"
tags:
  - evergreen
---

# A share count far below the diluted average is often one class of several

## Idea

SEC cover pages and balance sheets often report shares outstanding one class at a time. A company with two share classes can tag only one of them as `dei:EntityCommonStockSharesOutstanding`. Market cap built from that count misses the other class, and every value ratio (E/P, B/P, FCF/P) comes out too high.

HEICO's cover count for 31 Oct 2025 was 55,143,000 shares. Its diluted weighted average was 140,771,000, so the cover count was 39% of it. Carlyle's was 27% (2016), Mobileye's 12% (2023). Financial Brain 69.1 (v2.1) compares each count with the latest diluted weighted average filed no later. It drops a count below half of that average. Across all SEC filers this dropped 1,049 counts and left 229,802 consistent ones. No replacement count is estimated.

## Why it matters

The first version of the rule dropped 8,566 counts. Many of them were correct: the diluted average was tagged in thousands, so a good count looked 1,000 times too large or too small (Data I/O). A gap of about 1,000 times is a scale mismatch, not a missing class. Those 4,208 counts are now kept and left to FB40's own turnover check (0.003 to 3 times market cap). Counts above twice the average (3,309) are kept and labelled. The rule removes a known failure without guessing a number.

## Related

- [[A backtest must use the numbers as first filed]]
- [[A revenue concept the shared map does not know makes the latest year look years old]]
- [[00 - Financial Brain 69.1 Data Integrity Repair]]
