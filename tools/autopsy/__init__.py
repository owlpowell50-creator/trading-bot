"""Trade autopsy and failure log (owner request, 9 Dec 2026: "do this" on a video about a self-improving trading agent).

The video's loop is: describe a rule, stress-test it, autopsy the worst losses into named failure patterns, keep the
patterns in a database the agent reads before it writes the next strategy, patch the rule, and keep hard risk limits in
code the model cannot touch. This package builds the parts that fit this project's rules:

* autopsy  - every losing trade of a replay gets a primary failure pattern plus tags that were KNOWN AT ENTRY;
* failure log - the autopsies go into the hash-chained state/autopsy/failures.jsonl (append-only, amend to correct),
  queryable with SQL through an in-memory SQLite table (python -m tools.autopsy query);
* base rates - a tag only counts as a failure pattern if it is more common among losers than among winners, with a
  permutation test and a Holm correction for the number of tags (the video skips this step);
* patch proposals - written as HYPOTHESIS PROPOSED with forward shadow acceptance criteria fixed before any forward
  data, and blocked when the hypothesis ledger already holds the idea as dead;
* precheck - before writing a new strategy, search the ledger and the failure log for the same idea.

What it never does: trade, call a broker, change a strategy, a limit, the kill switch or the off switch, or approve
anything. The video's "deploy it live" step is not built: the bots stay on paper and strategy changes stay the owner's.
The data it reads (Dec 2025 - Dec 2026 replays) falls under the owner's rule "replay and learn, no new rules".
"""
