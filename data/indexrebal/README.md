# Index rebalancing data

- `source/*.wikitext`: the wikitext of the English Wikipedia articles "Historical components of the S&P 500" and
  "List of S&P 500 companies", at the revisions listed in `source/revisions.json`. Text by Wikipedia contributors,
  licensed CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/). Kept unchanged so every row can be traced.
- `sp500_changes.csv`: our table parsed from the first article by `tools/indexrebal/wiki.py` (a derived work, same
  licence). Announcement dates are the dates of the S&P Dow Jones Indices press releases the article cites.
- `symbols.json`: which Yahoo symbols were requested, Yahoo's name for each, first and last date. No prices.
- `cache/` (not committed): Yahoo daily bars, kept only in the GitHub Actions cache. Only our own statistics
  (abnormal returns, strategy return tracks) are committed, under `state/indexrebal/`.

S&P Dow Jones Indices' constituent histories and FTSE Russell's membership lists are licensed and are not used.
