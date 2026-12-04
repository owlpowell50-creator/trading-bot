# CLAUDE.md: this vault

The owner's second brain for two **paper-trading** bots. The bots live in the GitHub repo `owlpowell50-creator/trading-bot`; this vault is where their results and the lessons learned are read, linked and added to. Before any task, read `Bot/PLAYBOOK.md` (the [[PLAYBOOK]]): it has the golden rules and a **Done looks like** checklist for every recurring job. Check your work against the checklist before you report or show anything, and list each item's result in your report.

## How the vault is organised (bottom-up, kepano style)

| Folder | What goes there |
|---|---|
| Home page | The plugin view that opens on start (Vault Galaxy). Do not edit `.obsidian/plugins` unless asked. |
| `Bot/` | **Read-only** mirror of the repo's notes (docs, Research Desk, Day Trades, Brain, Journal, Hypotheses, Wiki, and `Company/`: the learning system's Command Center, lessons, reviews and challengers), refreshed from GitHub every 15 minutes. Never edit it: change the repo instead, or write your own note that links to it. |
| `Categories/` | One note per category, each embedding its base. A note joins a category through its `categories` property. |
| `Templates/` | Note templates; `Templates/Bases/` holds the `.base` files. |
| `Daily/` | Daily notes (`YYYY-MM-DD`). |
| `Notes/` | Your own notes: evergreen ideas, research, decisions, trading ideas. |
| `References/` | Things outside you: companies, people, books, sources. |
| `Clippings/` | Web pages saved with Obsidian Web Clipper. |
| `Attachments/` | Images and files. |

## Writing notes

- Obsidian Flavored Markdown: properties, `[[wikilinks]]`, embeds, callouts. The official Obsidian skills are in `.claude/skills/` (obsidian-markdown, obsidian-bases, json-canvas, obsidian-cli, defuddle); read the matching `SKILL.md` first.
- Every new note gets a `categories` property from `Categories/` and starts from the matching template.
- Evergreen notes: the title is a full claim; three sections, Idea / Why it matters / Related; at least two related links. Update an existing note rather than writing a near-duplicate.
- Capture what you learn: at the end of a session that found something reusable, add or update one evergreen note.
- Specific numbers with dates and sources. Plain English.

## Never

- Write API keys, tokens, account numbers, emails or personal details anywhere in the vault.
- Edit anything in `Bot/` (it is overwritten from GitHub).
- Switch anything to real money, place orders, or change the bots' rules, limits, schedules, kill switch or off switch from here. Ideas go to the hypothesis ledger in the repo; only the owner adopts a rule.
