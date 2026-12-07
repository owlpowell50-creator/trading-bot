"""
specs.py - executable strategy specifications and the lab protocol, frozen BEFORE any strategy return is computed.

Every specification carries the fields the owner's spec lists (ID, origin, timestamp, hypothesis, mechanism, data,
universe, availability constraints, signal, entry, exit, sizing, horizon, costs, risk limits, benchmark, falsification,
preregistered evaluation, version, status, reviewer, uncertainty). The signal code lives in lab.py under the same id;
a specification's hash and lab.py's hash go into the registry before the eligibility count, so a later change to
either is visible. A change after results is a NEW version with its own record, never an edit of this one.

Variants: at most two per strategy, written here before testing; they show sensitivity and they count as trials in
the deflated Sharpe ratio. The decision uses the base variant only.
"""
from __future__ import annotations

from . import VERSION, ideas as I

PROTOCOL = {
    "id": "FB72-PROTOCOL-1",
    "version": VERSION,
    "windows": {
        "development": {"formations": ["2016-12", "2020-11"], "holding_months": ["2017-01", "2020-12"],
                        "halves": [["2017-01", "2018-12"], ["2019-01", "2020-12"]]},
        "embargo": {"formations": ["2020-12", "2021-05"], "why": "six months between the windows: 3- and 6-month holdings and "
                    "annual signals formed in the last development months cannot reach the evaluation window"},
        "evaluation": {"formations": ["2021-06", "2024-04"], "holding_months": ["2021-07", "2024-05"],
                       "rule": "opened once per strategy, after its development decision is recorded; only for strategies that "
                               "passed the development gate, a preregistered child, or a confirmatory test without free parameters"},
        "hard_data_cutoff": "2024-06-28",
        "why_cutoff": "FB64's reserved cohort C has decision dates 2024-06-28 and 2024-12-31: no bar after 2024-06-28 is loaded, "
                      "so its outcomes stay untouched (the last exit is the open of 2024-06-03)",
    },
    "universe": "FB40's universe (tools/fb63/quant.universe_at: the 1,000 most traded US stocks by 3-month dollar volume, price >= $5, "
                "one symbol per filer, delisted stocks included where Alpaca maps them) minus FD-691 exclusions: a former shell "
                "(BOT 1's registry, kind 'combined') is excluded before the third month after its closing month, and before it "
                "was an operating company",
    "availability": [
        "an SEC value is used at formation month m only if first filed before the month's last day minus one (FB40 and FD-691)",
        "a former shell's values for periods ending before its closing are never used (FD-691: shell class; the accounting "
        "predecessor's restated years are dropped too, a conservative simplification)",
        "the latest fiscal year must end within 456 days of the formation date (stale data is no data)",
        "prices: FB40 monthly total-return index up to the formation month's close; daily bars up to the formation session",
        "8-K items: accepted before the formation session's close",
        "SIC codes: EDGAR's current code (not dated): a known limitation",
    ],
    "execution": {
        "fill": "the open of the first session after the formation session (never the signal bar); the exit is the open after "
                "the next formation; a stock without an open within three sessions is NOT filled (its weight stays in cash); a "
                "stock that stops trading during the holding is valued at its last close and then held in cash (Alpaca bars "
                "carry no delisting payout: a known limitation that favours strategies holding failing stocks)",
        "returns": "open to open, dividends credited through Alpaca's 'all' adjustment ratio",
        "costs_base": "10 bp per side per unit of weight traded, plus the SEC fee on sales (bot/reality/execution.DEFAULT_COSTS "
                      "sec_fee_rate); 20 bp a round trip, FB40's cost",
        "costs_level2": "BOT 1's level-2 assumptions (bot/reality/execution.DEFAULT_COSTS: 1 bp half spread, 1 bp slippage, square "
                        "root impact, 10% participation cap) for a $100,000 paper account: a LOWER-cost sensitivity",
        "costs_stress": "25 bp per side",
        "level": "level 2 at the portfolio level on daily bars (no quotes); the order-level Simulator is run on a sample of fills "
                 "as a cross-check",
        "account": "$100,000 paper account for participation checks; long only; no leverage; no shorting",
    },
    "portfolio": "equal weight within each monthly cohort; a cohort is held for the strategy's horizon and overlapping cohorts share "
                 "the capital equally (calendar-time portfolio). A cohort with fewer than 10 stocks is held in the equal-weight "
                 "universe instead (an empty month, counted and reported)",
    "min_names": 10,
    "benchmarks": ["equal-weight FB72 universe, gross of costs (the primary benchmark: the strategy is measured net, the "
                   "benchmark gross, a deliberate handicap)", "SPY total return", "factor proxies built in the same universe: "
                   "size, value (book/price), momentum (12-1), quality (gross profit/assets), investment (asset growth)"],
    "development_gate": {
        "pass_all": ["mean monthly net excess over the equal-weight universe has the hypothesis's sign with Newey-West |t| >= 1.5",
                     "the same sign in both development halves",
                     "factor-regression alpha has the same sign",
                     "placebo: the strategy's gross mean excess beats 90% of random portfolios of the same sizes (for an avoid "
                     "list: below 10%)",
                     "H72-05 only: its excess beats crashed stocks without the fundamental filter"],
        "else": "DEV FAILED (or DEV INCONCLUSIVE when the sign is right but |t| < 1.5 and nothing else fails): neither goes to "
                "the evaluation window",
    },
    "evaluation_gate": {
        "pass_all": ["mean monthly net excess has the hypothesis's sign with Newey-West |t| >= 2.0",
                     "Holm-adjusted one-sided p < 0.05 across every strategy evaluated",
                     "deflated Sharpe probability >= 0.95, with every development trial counted",
                     "factor alpha with the same sign and |t| >= 1.5",
                     "the sign survives the 25 bp cost stress",
                     "placebo: beats 95% of random portfolios (avoid list: below 5%)"],
        "pass_means": "EVIDENCE IN ONE HELD-OUT WINDOW: approved for ADDITIONAL RESEARCH only. Never approved for trading here: "
                      "that needs the owner, forward evidence and the risk officer",
        "else": "EVAL FAILED or EVAL INCONCLUSIVE",
    },
    "risk_veto": {"max_drawdown_vs_universe": 1.25, "min_avg_names": 20, "max_avg_sector_share": 0.40, "max_beta_to_universe": 1.30,
                  "worst_month_excess": -0.15,
                  "note": "the risk review runs on every tested strategy after its results and cannot be overridden by the inventor; "
                          "for an avoid list it reviews the exclusion's effect, not a position"},
    "multiple_testing": "every signal definition run in the development window (base, variants, control arms) is a trial; Holm across "
                        "evaluated strategies; deflated Sharpe with the trial count",
    "contamination": ["claude-3 has already seen FB40's yearly factor results (2017-2026: quality/value/FCF, growth/profitability, "
                      "low volatility) and the CIO strategy backtests (2017-2025). Ideas overlapping them are flagged in the critique; "
                      "the evaluation window is held out from these strategies' development, not from the researcher's general "
                      "knowledge of market history",
                      "FB64 cohort B and FB63.1 decision outcomes are NOT used as evidence for any FB72 strategy"],
    "forbidden": ["loading bars after 2024-06-28", "re-running a strategy on the evaluation window after a change",
                  "choosing variants after results", "using FB64 cohort B or cohort C", "placing or simulating live orders"],
}

AVOID = {"H72-13", "H72-15", "H72-18"}           # the hypothesis predicts UNDERperformance (sign -1)


def S(i, signal, horizon, variants, uncertainty, entry_note="", universe_note="", control=None):
    c = I.by_id()[i]
    return {"id": i, "spec_version": f"{i}.spec-1", "title": c["title"], "origin": c["origin"], "created": I.CREATED,
            "hypothesis": c["opportunity"], "mechanism": c["mechanism"], "data": c["data_required"],
            "universe": PROTOCOL["universe"] + (f"; {universe_note}" if universe_note else ""),
            "availability": PROTOCOL["availability"], "signal": signal,
            "entry": "next session's open after the month-end formation" + (f"; {entry_note}" if entry_note else ""),
            "exit": f"open after the formation {horizon} month(s) later (cohort ends)" if horizon != "1w" else "open after the next weekly formation",
            "sizing": "equal weight within the cohort; cohorts share capital equally; long only",
            "horizon": horizon, "costs": PROTOCOL["execution"]["costs_base"], "risk_limits": PROTOCOL["risk_veto"],
            "benchmark": PROTOCOL["benchmarks"], "sign": -1 if i in AVOID else 1,
            "falsification": c["disproof"], "evaluation": {"development": PROTOCOL["development_gate"], "evaluation": PROTOCOL["evaluation_gate"]},
            "variants": variants, "control_arm": control, "status": "SPECIFIED", "reviewer": "claude-3 (role-based review, one model)",
            "uncertainty": uncertainty, "trading_approval": "NOT APPROVED FOR TRADING (separate state; owner only)"}


SPECS = {s["id"]: s for s in [
    S("H72-01", "Non-financial; two annual reports; OCF_t > 0; d_cc = OCF_t/A_t - OCF_t-1/A_t-1 in the top 30% of eligible firms "
      "that month; accruals (NI-OCF)/A falling; 12-1 month return below the universe median", 3,
      {"top20": "d_cc top 20%", "top40": "d_cc top 40%"}, "OCF jumps from working-capital timing (answered by H72-14)",
      control={"id": "H72-18", "signal": "revenue growth in the top third and FCF/A falling (low-quality growth; expected to trail)"}),
    S("H72-02", "SUE = (NI_q - NI_q-4)/sd(last 8 such differences) from 10-Q quarters (80-100 days); top decile; the quarter "
      "first filed in the 61 days before the cutoff", 1, {"top20": "top quintile", "top5": "top 5%"},
      "Q4 missing; noisy surprise without analysts"),
    S("H72-03", "Diluted average shares down >= 2% year over year AND the latest cover-page count below the one filed a year "
      "earlier (counts outside 0.5-2x the diluted average are not used); buybacks_t > 0 and <= OCF_t - capex_t; liabilities/"
      "assets up no more than 5 points", 3, {"down1": "shares down >= 1%", "down4": "shares down >= 4%"},
      "share-class reporting artefacts"),
    S("H72-04", "Non-financial; debt (long + current) / assets fell >= 5 points year over year from at least 5% a year earlier; "
      "OCF_t > 0 and OCF_t/A_t >= OCF_t-1/A_t-1", 3, {"pts3": "fell >= 3 points", "pts8": "fell >= 8 points"},
      "debt concepts vary by filer; forced deleveraging"),
    S("H72-05", "Non-financial; 3-month total return <= -30%; latest annual revenue growth >= 0; OCF_t > 0; no 8-K item 1.03, 2.04, "
      "2.06, 3.01 or 4.02 accepted in the 6 months before the formation", 3, {"m25": "<= -25%", "m40": "<= -40%"},
      "annual data stale at the crash; falling knives",
      control={"id": "H72-05-control", "signal": "every universe stock with a 3-month return <= -30% (no fundamental filter)"}),
    S("H72-06", "SIC two-digit industries with >= 5 universe firms that have capex and assets for both years; aggregate capex/assets "
      "change (sum capex / sum assets) in the bottom third of industries; hold every universe firm of those industries", 6,
      {"bottom25": "bottom quarter of industries", "bottom50": "bottom half"}, "few independent industries; commodity cycles"),
    S("H72-10", "Dividends paid > 0 in the latest fiscal year and zero or absent in the two before (both of those 10-Ks exist)", 3,
      {"h6": "held 6 months", "h1": "held 1 month"}, "small sample; preferred dividends inside the concept"),
    S("H72-11", "Weekly: the 500 most traded universe stocks; bottom decile of the 5-session return to the week's last session; no "
      "8-K accepted in those 5 sessions", "1w", {"q20": "bottom quintile", "q5": "bottom 5%"}, "weekly costs",
      entry_note="weekly formation on each week's last session; fills at the next open"),
    S("H72-13", "SBC/revenue in the top decile of firms reporting SBC > 0 and revenue > 0 (an avoid list: predicted to trail)", 3,
      {"top20": "top quintile", "top5": "top 5%"}, "tech and growth concentration"),
    S("H72-14", "Non-financial; three annual reports; OCF/A rose in each of the last two years; OCF_t > 0; (receivables + inventory)"
      "/revenue not higher than a year earlier; 12-1 month return below the universe median", 3, {},
      "a revision written before its parent's results: tested once, on the evaluation window only"),
    S("H72-15", "Former shells of kind 'combined' in BOT 1's registry, held from the 4th to the 24th month after the closing month "
      "(formation months closing+3 .. closing+23); an avoid list", 1,
      {"m4_12": "months 4-12 only", "m13_24": "months 13-24 only"}, "one boom cohort (2020-2021 closings)",
      universe_note="no fundamental input: only BOT 1's registry and prices"),
]}


def spec(i: str) -> dict:
    return SPECS[i]
