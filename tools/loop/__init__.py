"""tools.loop - the self-improving research loop (Financial Brain 73.0). Research and paper only; it never trades.

The loop takes ideas from a strategy library built from published research (library.py), or from the owner's own
plain-English rules once he has confirmed how they were read (english.py), and sends every one through the same
evidence pipeline (pipeline.py):

    memory check -> pre-registration (tools.evidence) -> walk-forward track with costs -> deflated Sharpe at the
    repository-wide trial count -> results by regime -> parameter-stability surface -> verdict -> experiment memory

A strategy that loses money gets a post-mortem from the critic (critic.py): the losing trades, what they had in
common (tested against the winners, Holm-corrected), one patch as a new version, and the full pipeline again. Each
patch is a new trial. Everything ever run is in the experiment memory (memory.py): one SQLite database rebuilt from
the loop's own hash-chained log and every registry the repository already keeps, which stay where they are.

What the loop never does: place, change or cancel an order; change a bot's strategy (only the owner's activation command
does, PLAYBOOK section 13); mark an idea alive; read or write a risk limit except through the read-only view
`bot.risk_lock`. It PROPOSES candidates; promotion to paper needs Claude 3's and the Auditor's reviews and the
owner's grant (PLAYBOOK sections 13 and 17).
"""
LIVE_TRADING = False
