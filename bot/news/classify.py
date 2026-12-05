"""
bot/news/classify.py - what an item is about, whether it is new, how much it may matter, and who it concerns.

Rules, not a language model: every label comes with the words or facts that produced it, so a reader can check it.
A category says what kind of event it is; materiality says how likely it is to matter (HIGH / MEDIUM / LOW /
INSUFFICIENT EVIDENCE) and why; a direction hint says what the text claims (beat, cut, downgrade...), never what the
price will do. High materiality is not a trading signal.
"""
from __future__ import annotations

import hashlib
import re
from datetime import datetime, timedelta

# ------------------------------------------------------------------------------------------------ event types
# Version of the event-type rules below. Stored on every event; when it changes, stored events are re-classified from
# their headline (and SEC item numbers) and analysed again, with the change recorded in each event's `versions`.
RULES = "2026-12-05f"

# Words that name banks, brokers and research houses: a headline that starts with one of them followed by "expects",
# "sees", "says"... is somebody's forecast or opinion, not news about the company or the economy.
BANKS = (r"(?:BofA(?: Securities| Global Research)?|Bank of America|Goldman(?: Sachs)?|JPMorgan|JP Morgan|J\.P\. Morgan|Morgan Stanley|"
         r"Citi(?:group)?|UBS|Barclays|Deutsche Bank|Wells Fargo|Jefferies|Nomura|HSBC|BNP Paribas|Soci[eé]t[eé] G[eé]n[eé]rale|"
         r"SocGen|RBC(?: Capital Markets)?|TD Securities|TD Cowen|BMO(?: Capital Markets)?|Evercore(?: ISI)?|Bernstein|Wedbush|"
         r"Mizuho|Piper Sandler|Raymond James|KeyBanc|Truist|Oppenheimer|Needham|Stifel|Cowen|Baird|Macquarie|Capital Economics|"
         r"Pantheon(?: Macroeconomics)?|ING|Commerzbank|Natixis|Rabobank|Scotiabank|CIBC|Canaccord(?: Genuity)?|B\. Riley|BTIG|"
         r"Cantor(?: Fitzgerald)?|Rosenblatt|Loop Capital|Guggenheim|Wolfe(?: Research)?|Redburn|Berenberg|Peel Hunt|"
         r"Freedom Capital(?: Markets)?|LifeSci Capital|H\.C\. Wainwright|Craig-Hallum|Ladenburg(?: Thalmann)?|Northland|"
         r"Susquehanna|D\.?A\. Davidson|Telsey|Argus|CFRA|Morningstar|Fundstrat|Yardeni(?: Research)?|Ned Davis|"
         r"Moody'?s Analytics|Oxford Economics|Fitch Solutions|Bloomberg (?:Economics|Intelligence)|IMF|World Bank|OECD)")
CB_US = r"(?:Fed|Federal Reserve|FOMC)"
CB_OTHER = (r"(?:ECB|European Central Bank|BoE|Bank of England|BoJ|BOJ|Bank of Japan|SNB|Swiss National Bank|RBA|RBNZ|RBI|"
            r"Reserve Bank of (?:Australia|New Zealand|India)|Bank of Canada|BoC|PBOC|PBoC|People's Bank of China|Riksbank|"
            r"Norges Bank|Banxico|Bank of Mexico|Bank of Korea|BOK|Central Bank of \w+|\w+ central bank)")
DECIDE = (r"(?:holds|keeps|leaves|raises|hikes|lowers|cuts|reduces|trims|increases|maintains|delivers|announces|"
          r"held|kept|left|raised|hiked|lowered|reduced|trimmed|increased|maintained|delivered)")
RATE = r"(?:interest rates?|rates?|policy rates?|benchmark(?: rate)?|key rate|deposit rate|repo rate|cash rate|funds rate|hike|cut)"
DATA_MOVE = (r"(?:rises?|rose|falls?|fell|jumps?|jumped|slows?|slowed|cools?|cooled|eases?|eased|accelerates?|accelerated|"
             r"climbs?|climbed|increases?|increased|decreases?|decreased|declines?|declined|unchanged|steady|holds|hits|"
             r"comes? in|came in|beats?|misses?|missed|tops?|topped|exceeds?|exceeded|surges?|surged|dips?|dipped|edges?|"
             r"edged|grows?|grew|expands?|expanded|contracts?|contracted|shrinks?|shrank|plunges?|plunged|drops?|dropped|"
             r"improves?|improved|weakens?|weakened|strengthens?|strengthened|picks? up|picked up|rebounds?|rebounded|"
             r"[+-]?\d+(?:\.\d+)?\s?(?:%|percent|pct))")
FOREIGN = (r"\b(?:UK|U\.K\.|British|Britain|Euro(?:zone|pe|pean)|Euro area|German[y]?|France|French|Ital(?:y|ian)|Spain|Spanish|"
           r"Japan(?:ese)?|China|Chinese|Hong Kong|Canad(?:a|ian)|Australia(?:n)?|New Zealand|India(?:n)?|Brazil(?:ian)?|"
           r"Mexic(?:o|an)|Swiss|Switzerland|Swed(?:en|ish)|Norw(?:ay|egian)|Denmark|Danish|Pol(?:and|ish)|Hungar(?:y|ian)|"
           r"Turk(?:ey|ish|iye)|Russia(?:n)?|South Africa(?:n)?|Korea(?:n)?|Taiwan(?:ese)?|Singapore(?:an)?|Indonesia(?:n)?|"
           r"Philippines?|Thai(?:land)?|Malaysia(?:n)?|Vietnam(?:ese)?|Argentin(?:a|ian|e)|Chile(?:an)?|Colombia(?:n)?|"
           r"Peru(?:vian)?|Israel(?:i)?|Saudi|Egypt(?:ian)?|Nigeria(?:n)?|Czech|Austria(?:n)?|Belgi(?:um|an)|Dutch|Netherlands|"
           r"Ireland|Irish|Portug(?:al|uese)|Greek|Greece|Finland|Finnish)\b")
US_MARK = r"\b(?:U\.S\.|US|United States|American|Fed|Federal Reserve|BLS|Commerce Department|Labor Department)\b"
GRADE = r"(?:buy|sell|hold|neutral|overweight|underweight|outperform|underperform|equal[- ]weight|market perform|sector perform|in[- ]line|peer perform|accumulate|reduce)"
FIGURE = r"(?:€|\$|£|US\$|C\$|A\$)\s?[\d.,]+\s*(?:million|billion|bn|mln|m|b)\b"

# Tier 1, checked first and in this order: commentary, notices and updates. Their headlines often contain event words
# ("...Price Target Following Q3 Earnings", "...Shareholders Approve Merger"), so they must win over tier 2.
TIER1 = [
    ("law-firm solicitation",
     r"\blaw firm\b|\blitigation firm\b|\bshareholder rights\b|\binvestor alert\b|\blead plaintiff\b|"
     r"\binvestors? who (?:lost|purchased|bought|acquired)\b|\bclass action (?:lawsuit )?(?:has been )?(?:filed|reminder|deadline|alert)\b|"
     r"\bencourages?\b.{0,60}\b(?:investors|shareholders)\b|\binvestigat\w* (?:on behalf of|claims|of possible)\b|"
     r"\bsecurities class action\b|\b(?:losses|lost money) (?:on|in)\b", "LOW", None),
    ("credit rating",
     r"\b(?:Moody'?s(?: Investors Service| Ratings)?|S&P(?! ?(?:500|400|600|MidCap|SmallCap|Dow Jones|Index|Futures))(?: Global)?(?: Ratings)?|"
     r"Fitch(?: Ratings)?|DBRS(?: Morningstar)?|KBRA|AM Best)\b.{0,40}\b(?:downgrades?|downgraded|upgrades?|upgraded|cuts|lowers|"
     r"lowered|raises|raised|places|placed|puts|withdraws)\b.{0,80}\b(?:ratings?|outlook|notch(?:es)?|credit|debt|bonds?|junk|"
     r"investment[- ]grade|IDR|watch|[ABC]{1,3}[+-]?|Aa\d|A\d|Baa\d|Ba\d|B\d|Caa\d)\b|\b(?:downgraded|upgraded)\b.{0,30}\bby "
     r"(?:Moody'?s|S&P|Fitch)\b|\bjunk (?:status|rating)\b|\b(?:loses|lost) (?:its )?(?:AAA|investment[- ]grade)\b", "MEDIUM", None),
    ("credit rating affirmation",
     r"\b(?:Moody'?s(?: Investors Service| Ratings)?|S&P(?! ?(?:500|400|600|MidCap|SmallCap|Dow Jones|Index|Futures))(?: Global)?(?: Ratings)?|"
     r"Fitch(?: Ratings)?|DBRS(?: Morningstar)?|KBRA|AM Best)\b.{0,60}\b(?:affirms?|affirmed|assigns?|assigned|rates|rated|"
     r"revises?|revised|outlook)\b|\bcredit ratings?\b|\b(?:AAA|AA|A|BBB|BB|B|CCC)[+-]? (?:rating|ratings)\b", "LOW", None),
    ("analyst action",
     r"\bprice targets?\b|\b(?:upgrades?|downgrades?|upgraded|downgraded)\b(?!.{0,30}\b(?:guidance|outlook|forecast|network|platform|system|facilit\w+|software)\b)|"
     r"\binitiat\w*\s+(?:coverage|at|with)\b|\breiterates?\b(?!.{0,40}\b(?:guidance|outlook|forecast|targets?|commitment)\b)|"
     r"\bmaintains\b.{0,40}\b(?:" + GRADE + r"|rating)\b|\b" + GRADE + r"\s+rating\b|\b(?:conviction|top picks?|focus) list\b", "LOW", None),
    ("third-party forecast",
     r"^\W*" + BANKS + r"\b.{0,40}?\b(?:expects?|sees|predicts?|forecasts?|says|projects?|warns?|estimates?|thinks|believes|"
     r"anticipates|recommends?|favou?rs|likes|prefers|turns|is (?:bullish|bearish))\b(?!.{0,40}\b(?:EPS|revenue|sales|NII|"
     r"net interest income|expenses|deposits|loan growth|guidance)\b)|"
     r"^\W*" + BANKS + r"\b.{0,15}\b(?:raises|lifts|cuts|lowers|boosts|trims|ups)\b.{0,40}\b(?:forecasts?|targets?|estimates?|"
     r"calls?|views?|projections?)\b|"
     r"^\W*(?:(?:wall street|street|top|some|most|many|several)\s+)?(?:analysts?|economists?|strategists?|forecasters?|traders?|"
     r"investors?|experts?|fund managers?|money managers?)\b|"
     r",\s*(?:" + BANKS + r"|analysts?|economists?|strategists?)(?:\s+\w+){0,2}\s+(?:says|said|writes|notes|argues|warns|predicts|"
     r"expects|forecasts)\s*$", "LOW", None),
    ("earnings date",
     r"\b(?:schedules?|scheduled|sets?\s+(?:the\s+)?(?:date|time)|release date|reporting date|announces?\s+(?:the\s+)?(?:release\s+)?"
     r"(?:date|timing)|date for|to (?:release|report|announce|host|hold|discuss)|will (?:release|report|announce|host|hold|discuss)|"
     r"conference call|earnings call|webcast|investor call)\b", "LOW", None),
    ("deal break",
     r"\bterminat\w*\b.{0,40}\b(?:merger|acquisition|takeover|business combination|deal to (?:acquire|buy|sell))\b|"
     r"\b(?:merger|acquisition|takeover|deal)\b.{0,30}\b(?:terminated|called off|abandoned|collapses?|collapsed|falls? through|"
     r"fell through|blocked)\b|\b(?:blocks?|sues? to block|moves? to block)\b.{0,40}\b(?:merger|acquisition|takeover|deal)\b|"
     r"\brejects?\b.{0,40}\b(?:takeover|buyout|acquisition) (?:offer|bid|proposal)\b|\bwalks? away from\b.{0,30}\b(?:deal|merger|"
     r"acquisition|talks)\b", "HIGH", "negative"),
    ("deal update",
     r"\b(?:completes?|completed|completion of|closes|closed|closing of|consummat\w*|finali[sz]es|finali[sz]ed)\b.{0,50}\b(?:"
     r"acquisition|merger|sale|purchase|divestiture|deal|tender offer|transaction|business combination)\b|"
     r"\b(?:shareholders?|stockholders?|unitholders?)\b.{0,30}\bapprov\w*\b|"
     r"\b(?:approves?|approved|approval|approvals|clears?|cleared|clearance)\b.{0,50}\b(?:merger|acquisition|purchase|deal|"
     r"takeover|business combination)\b|\bextends?\b.{0,20}\b(?:tender |exchange )?offer\b|\bextends?\b.{0,40}\b(?:outside date|"
     r"merger|acquisition)\b|"
     r"\b(?:files?|filed|amends?|amended)\b.{0,40}\b(?:proxy|S-4|F-4|registration statement|solicitation|tender offer|"
     r"schedule (?:TO|14D))\b|\b(?:pending|proposed|planned|announced)\s+(?:\S+\s+){0,3}(?:merger|acquisition|deal|takeover|"
     r"combination)\b|\bmerger update\b|\bupdate (?:on|regarding)\b.{0,40}\b(?:merger|acquisition|transaction)\b|"
     r"\bpetitions?\b.{0,60}\b(?:merger|acquisition)\b|\b(?:merger|acquisition)\b.{0,40}\b(?:review|vote|hearing|timeline|"
     r"schedule)\b|\bcombined\b.{0,30}\b(?:company|entity|group)\b", "LOW", None),
    ("guidance reaffirmed",
     r"\b(?:reaffirms?|reaffirmed|reiterates?|reiterated|affirms?|affirmed|maintains|maintained|confirms?|confirmed)\b.{0,40}"
     r"\b(?:guidance|outlook|forecast|targets)\b", "LOW", None),
    ("insider transaction",
     r"\binsiders?\b.{0,40}\b(?:sells?|sold|buys?|bought|purchases?|purchased|executes?|acquires?|trades?|exercises?)\b|"
     r"\b(?:director|officer|CEO|CFO|chair\w*)s?\b.{0,30}\b(?:dealing|buys? shares|sells? shares|share purchase|share sale)\b|"
     r"\bForm 4\b|\bPDMR\b", "LOW", None),
    ("holdings disclosure",
     r"\bvoting rights\b|\bearly warning report\b|\bForm 8\.[3-5]\b|\bSchedule 13[DG]\b|\b13[DG] filing\b|"
     r"\bholdings? in (?:the )?company\b|\bmajor (?:shareholding|holdings?)\b|\btotal number of (?:shares|voting rights)\b|"
     r"\bshare capital\b|\btransactions? in own shares\b|\bnet asset value\b|\bblock listing\b", "LOW", None),
]
# Tier 2: events. The one named earliest in the headline is the primary type (ties: this order).
TIER2 = [
    ("rate decision",
     r"\b" + CB_US + r"\b(?:\s+\w+){0,3}?\s+" + DECIDE + r"\b.{0,40}\b" + RATE + r"\b|\bFOMC statement\b|"
     r"\bmonetary policy (?:statement|decision)\b|\bfederal funds rate\b|\b" + CB_US + r" (?:rate|policy) decision\b", "HIGH", None),
    ("foreign rate decision",
     r"\b" + CB_OTHER + r"\b(?:\s+\w+){0,3}?\s+" + DECIDE + r"\b.{0,40}\b" + RATE + r"\b|\b" + CB_OTHER + r"\b.{0,20}\b"
     r"(?:rate|policy) decision\b", "MEDIUM", None),
    ("inflation release",
     r"\b(?:CPI|consumer prices?|consumer price index|PCE|personal consumption expenditures|PPI|producer prices?|"
     r"producer price index|core inflation|inflation)\b.{0,40}\b" + DATA_MOVE, "HIGH", None),
    ("employment release",
     r"\b(?:non-?farm payrolls?|payrolls|jobs report|employment report|employment situation|unemployment rate|jobless rate)\b",
     "HIGH", None),
    ("labour indicator",
     r"\b(?:jobless claims|initial claims|continuing claims|JOLTS|job openings|ADP\b.{0,20}\b(?:employment|payrolls|jobs|report)|"
     r"Challenger\b.{0,20}\b(?:job cuts|layoffs))\b", "MEDIUM", None),
    ("growth release",
     r"\b(?:GDP|gross domestic product|retail sales|ISM\b.{0,15}\b(?:manufacturing|services|PMI|index)|PMI|industrial production|"
     r"durable goods|housing starts|building permits|consumer (?:confidence|sentiment)|existing[- ]home sales|new[- ]home sales|"
     r"trade (?:deficit|balance)|factory orders|business inventories|Philly Fed|Empire State)\b.{0,50}\b" + DATA_MOVE, "MEDIUM", None),
    ("central bank",
     r"\bPowell\b|\bFed(?:'s|\s+(?:Chair(?:man|woman)?|Governor|Vice Chair|President|officials?|minutes|speakers?))\b|"
     r"\bFOMC minutes\b|\bbeige book\b|\b" + CB_US + r"\b.{0,30}\b(?:signals?|signaled|pledges?|warns?|says|balance sheet|"
     r"quantitative)\b", "MEDIUM", None),
    ("foreign central bank",
     r"\b" + CB_OTHER + r"\b.{0,40}\b(?:says|signals?|warns?|minutes|pledges?|officials?|governor|president|chief)\b", "LOW", None),
    ("bankruptcy",
     r"\bchapter (?:7|11|15)\b|\bfiles? for (?:bankruptcy|insolvency|creditor protection)\b|\bbankruptcy (?:filing|protection|"
     r"petition)\b|\binsolvency (?:filing|proceedings|application)\b|\breceivership\b|\bCCAA\b|\benters? administration\b|"
     r"\bappoints? administrators?\b", "HIGH", "negative"),
    ("credit event",
     r"\bdefaults? on\b|\bmiss(?:es|ed)? (?:an? )?(?:interest|coupon|debt|bond) payments?\b|\bgrace period\b|\bforbearance\b|"
     r"\bgoing[- ]concern\b|\bdebt restructuring\b|\bdistressed exchange\b|\bcovenant (?:breach|waiver|violation)\b", "MEDIUM", "negative"),
    ("restatement or auditor",
     r"\brestate(?:s|d|ment)\b|\bnon-reliance\b|\bauditor\b.{0,30}\b(?:resign\w*|dismiss\w*|terminat\w*|quits?|withdraws?)\b|"
     r"\b(?:resignation|dismissal|termination) of (?:the |its )?auditor\b|\bmaterial weakness\b|\baccounting (?:irregularit\w*|"
     r"probe|investigation|review)\b|\bdelays? (?:filing of )?(?:its )?(?:10-[KQ]|annual report|quarterly report)\b|"
     r"\bNT 10-[KQ]\b", "HIGH", "negative"),
    ("guidance change",
     r"\b(?:raises|raised|lifts|lifted|boosts|boosted|ups|hikes|hiked|increases|increased|cuts|lowers|lowered|slashes|slashed|"
     r"reduces|reduced|trims|trimmed|withdraws|withdrew|withdrawn|suspends|suspended|revises|revised|updates|updated|narrows|"
     r"narrowed|initiates|issues|provides|announces|sets|introduces|gives)\s+(?:(?:its|their|the|full[- ]year|annual|fiscal|"
     r"year|FY\s?'?\d{0,4}|20\d\d(?:-\d{2,4})?|Q[1-4]|H[12]|first|second|third|fourth|quarter(?:ly)?|half|adjusted|adj\.?|"
     r"core|sales|revenues?|profit|earnings|EPS|AFFO|FFO|EBITDA|EBIT|operating|margins?|production|output|capex|capital|"
     r"spending|acquisition|financial|cash flow|free cash flow|FCF|shipments?|deliver(?:y|ies)|volumes?|long-term|"
     r"medium-term|mid-term|and|&)[\s,]+){0,6}(?:guidance|outlook|forecasts?|projections?)\b|"
     r"\b(?:sees|expects|forecasts|guides|projects|anticipates)\s+(?:(?:FY|F?Y?\d{2,4}|20\d\d|fiscal|full[- ]year|annual|"
     r"Q[1-4]|H[12]|first|second|third|fourth|quarter(?:ly)?|year|adj\.?|adjusted|core|organic|GAAP|non-GAAP)\s+){1,4}"
     r"(?:EPS|revenues?|sales|earnings|profit|loss|margins?|EBITDA|AFFO|FFO|production|deliveries|shipments)\b", "HIGH", None),
    ("earnings",
     r"\b(?:Q[1-4]|H[12]|quarter(?:ly)?|fiscal|first|second|third|fourth|full[- ]year|annual|half[- ]year|interim|"
     r"nine[- ]months?|year[- ]end)\b.{0,60}\b(?:earnings|results|EPS|revenues?|sales|profit|loss|income)\b|"
     r"\bbeats?\b.{0,30}\b(?:estimates?|expectations|consensus|views?)\b|\bmiss(?:es)?\b.{0,30}\b(?:estimates?|expectations|"
     r"consensus|views?)\b|\b(?:reports?|reported|announces?|posts?|posted|releases?|delivers?|delivered)\b.{0,40}\b(?:financial|"
     r"operating|interim|unaudited|annual|preliminary|quarterly|half[- ]year(?:ly)?|fiscal|year[- ]end|full[- ]year)\b.{0,20}"
     r"\b(?:results|earnings)\b|\b(?:reports?|posts?|delivers?)\b.{0,20}\bearnings\b|\bresults of operations\b|"
     r"\bnet (?:income|loss|profit)\b", "MEDIUM", None),
    ("merger or acquisition",
     r"\b(?:to|will|would|plans to|agrees? to|agreed to|offers? to|proposes? to|seeks? to|bids? to|moves? to|set to|poised to)\s+"
     r"(?:acquire|buy|purchase|merge|combine|take over|take private|be acquired|be bought|sell)\b|"
     r"\b(?:in|enters?|holds?|held|opens?)\s+(?:advanced |exclusive |preliminary |early |late-stage )?(?:talks|discussions|"
     r"negotiations)\b.{0,40}\b(?:acquire|buy|merge|merger|deal|takeover|stake|sale|combination|bid)\b|\bnears? (?:a )?(?:deal|"
     r"agreement)\b|\bdefinitive (?:merger |acquisition |purchase |arrangement )?agreement\b|\b(?:enters?|signs?|signed|entered) "
     r"(?:into )?(?:an? )?(?:definitive |binding )?(?:merger|acquisition|purchase|share purchase|stock purchase|asset purchase|"
     r"business combination|arrangement|transaction) agreement\b|\btakeover (?:bid|offer|approach|proposal|battle)\b|"
     r"\b(?:unsolicited|hostile|all-cash|all-stock|cash-and-stock|non-binding)\s+(?:\w+\s+)?(?:offer|proposal|bid)\b|"
     r"\b(?:tender|takeover|buyout|acquisition) (?:offer|proposal|bid)\b|\bbuyout\b|\bgo(?:ing|es)?[- ]private\b|"
     r"\bacquisition of\b|\bacquires\b|\bacquired by\b|\bmerger\b|\bmerg(?:e|es|ing) with\b|\bcontrolling (?:stake|interest)\b|"
     r"\bsale process\b|\bstrategic alternatives\b|\bdivest(?:s|iture|ing|ment)?\b|\bsale of (?:its|the)\b", "MEDIUM", None),
    ("index change",
     r"\b(?:to join|set to join|will join|joins?|joining|added to|to be added to|will be added to|removed from|to be removed "
     r"from)\b.{0,30}\b(?:S&P (?:500|MidCap 400|SmallCap 600)|Nasdaq[- ]100|Dow Jones Industrial Average)\b|"
     r"\bindex (?:inclusion|deletion)\b", "MEDIUM", None),
    ("restructuring",
     r"\blayoffs?\b|\blay(?:s|ing)? off\b|\bjob cuts\b|\bcut(?:s|ting)? (?:about |around |some |nearly |over |more than )?"
     r"[\d,]+%? (?:of (?:its )?)?(?:jobs|positions|staff|workers|employees|workforce)\b|\bworkforce reduction\b|"
     r"\breduc\w* (?:its |the )?(?:global )?workforce\b|\brestructur(?:es|ing)\b|\breorgani[sz]ation\b|\bspin-?off\b|"
     r"\bspins? off\b|\bimpairment\b|\bwrite-?(?:down|off)s?\b|\bexit(?:s|ing)? (?:the |its )?(?:\w+ ){0,3}business\b|"
     r"\bwind(?:s|ing)? down\b|\b(?:plant|store|factory|facility) closures?\b|\bclos(?:es|ing) (?:\d+ )?(?:stores|plants|"
     r"factories|facilities|locations|branches)\b|\bstrategic review\b|\bcost[- ](?:cutting|reduction) (?:plan|program)\b",
     "MEDIUM", "negative"),
    ("FDA or regulatory decision",
     r"\b(?:FDA|EMA|CHMP|European Commission|Health Canada|MHRA|PMDA|NMPA)\b.{0,40}\b(?:approv\w*|clears?|cleared|clearance|"
     r"rejects?|rejected|declines?|complete response|CRL|refus\w*|authori[sz]\w*|grants?|granted|accepts?|accepted|recommends?|"
     r"positive opinion|negative opinion|breakthrough(?: therapy)? designation|fast track|priority review|orphan drug)\b|"
     r"\b(?:approv\w*|clearance|authori[sz]ation|complete response letter|CRL|positive opinion)\b.{0,40}\b(?:FDA|EMA|CHMP|"
     r"European Commission|Health Canada|MHRA)\b|\b(?:delays?|delayed|withdraws?|withdrew|pulls?)\b.{0,40}\b(?:regulatory|FDA|"
     r"BLA|NDA|sNDA|MAA|marketing) (?:submission|filing|application)s?\b", "MEDIUM", None),
    ("clinical trial result",
     r"\b(?:Phase (?:1|2|3|I|II|III)|pivotal|late-stage|registrational)\b.{0,50}\b(?:trial|study|data|results)\b.{0,40}"
     r"\b(?:meets?|met|fails?|failed|misses?|missed|positive|negative|topline|primary endpoint|statistically)\b|"
     r"\b(?:topline|top-line) (?:data|results)\b|\bprimary endpoint\b", "MEDIUM", None),
    ("enforcement or litigation",
     r"\b(?:SEC|DOJ|Justice Department|Department of Justice|FTC|CFPB|FCA|EU|European Commission|CMA|attorneys? general|"
     r"prosecutors?|regulators?|authorities)\b.{0,40}\b(?:charges?|charged|sues?|sued|probes?|probing|investigat\w*|fines?|"
     r"fined|penali[sz]\w*|raids?|raided|subpoena\w*|blocks?|blocked|launch(?:es)?|orders?|ordered|bans?|banned)\b|"
     r"\b(?:sues|sued|files? (?:a )?(?:lawsuit|suit|complaint) against|lawsuit against|indicted|charged with|fined|pleads? guilty|"
     r"verdict|jury (?:awards?|finds?|orders?)|judge (?:rules?|orders?|blocks?)|court (?:rules?|orders?|blocks?|upholds?|"
     r"rejects?))\b|" + FIGURE + r".{0,30}\b(?:fine|penalty|settlement|verdict|judgment|damages|award)\b|"
     r"\b(?:fine|penalty|settlement|verdict|judgment|damages)\b.{0,30}" + FIGURE + r"|\bantitrust\b", "MEDIUM", "negative"),
    ("delisting notice",
     r"\b(?:deficiency|delisting|non-?compliance|noncompliance) (?:notice|letter|notification|determination)\b|"
     r"\bminimum bid (?:price )?(?:requirement|rule)\b|\bto be delisted\b|\bdelist(?:s|ed|ing)?\b|\bregain(?:s|ed)? compliance\b",
     "MEDIUM", None),
    ("geopolitics or trade",
     r"\bsanctions?\b|\btariffs?\b|\bexport (?:ban|controls?|curbs|restrictions)\b|\btrade (?:war|deal|talks|truce|agreement|"
     r"dispute)\b|\bwar\b|\bmilitary (?:strike|action|escalation|operation)\b|\bmissiles?\b|\bairstrikes?\b|\binvasion\b|"
     r"\bceasefire\b|\bembargo\b|\bblockade\b|\bcoup\b", "MEDIUM", None),
    ("commodity supply",
     r"\bOPEC\+?\b.{0,40}\b(?:cuts?|raises?|boosts?|hikes?|agrees?|extends?|keeps?|holds?|output|production|quotas?)\b|"
     r"\b(?:output|production|supply) (?:cuts?|increases?|disruptions?|outages?|halts?|shut-?ins?)\b|\bpipeline\b.{0,30}"
     r"\b(?:shut|outage|leak|explosion|attack)\w*\b|\brefinery\b.{0,30}\b(?:outage|fire|shut|explosion|closure)\w*\b|"
     r"\b(?:crude|oil|gasoline|natural gas) (?:inventor(?:y|ies)|stockpiles?|stocks)\b|\bstrategic petroleum reserve\b", "MEDIUM", None),
    ("dividend cut",
     r"\b(?:cuts?|suspends?|suspended|eliminates?|slashes?|lowers?|reduces?|omits?|halts?)\b.{0,30}\b(?:dividend|distribution|"
     r"payout)s?\b", "MEDIUM", "negative"),
    ("capital return",
     r"\b(?:increases?|raises?|hikes?|boosts?|declares?|announces?|approves?|initiates?|reinstates?)\b.{0,30}\b(?:dividend|"
     r"distribution|payout)s?\b|\b(?:share|stock) (?:buyback|repurchase)s?\b|\bbuybacks?\b|\brepurchase (?:program|plan|"
     r"authori[sz]ation)\b|\bspecial dividend\b", "LOW", None),
    ("financing",
     r"\b(?:senior |convertible |secured |unsecured |exchangeable |green )?(?:notes?|bonds?|debentures?) (?:offering|issuance)\b|"
     r"\bprivate placement\b|\b(?:public|registered direct|secondary|follow-on|equity|underwritten|at-the-market|ATM|rights|"
     r"share|stock|registered) offerings?\b|\bat-the-market\b|\bATM (?:program|facility)\b|\bcredit (?:facility|agreement|line)\b|"
     r"\bterm loan\b|\bloan (?:agreement|facility)\b|\bPIPE\b|\bbridge (?:financing|loan)\b|\bpricing of\b|\bprices? (?:its )?"
     r"(?:" + FIGURE + r" )?(?:offering|notes|IPO)\b|\b(?:raises?|secures?) " + FIGURE + r"|\bfinancing (?:round|agreement)\b|"
     r"\b(?:Series [A-F]|seed) (?:round|funding|financing)\b|\bIPO\b|\binitial public offering\b|\bwarrants?\b", "LOW", None),
    ("stock split", r"\b(?:reverse )?(?:stock |share )?split\b|\bshare consolidation\b", "LOW", None),
    ("management change",
     r"\b(?:CEO|CFO|COO|CTO|chair(?:man|woman|person)?|president|chief \w+ officer|directors?|board members?|executives?|founder)\b"
     r".{0,40}\b(?:steps? down|resigns?|resigned|resignation|departs?|departure|to retire|retires?|retirement|appoint\w*|named|"
     r"names|hires?|hired|succeed\w*|replaced?|ousted|fired|leaves|leaving|exits?)\b|\b(?:appoints?|names|hires|elects?|"
     r"promotes?)\b.{0,50}\b(?:CEO|CFO|COO|CTO|chair(?:man|woman|person)?|president|chief \w+ officer|directors?|board)\b|"
     r"\b(?:retirement|resignation|departure|appointment|succession) of\b.{0,40}\b(?:CEO|CFO|chair\w*|president|directors?|"
     r"chief|executives?)\b", "LOW", None),
    ("contract award",
     r"\b(?:awarded|wins?|won|secures?|secured|lands?|landed|books?|booked)\b.{0,40}\b(?:contracts?|orders?|tenders?)\b|"
     r"\bcontract (?:award|win)\b", "LOW", None),
    ("technology or product",
     r"\blaunch(?:es|ed|ing)?\b|\bunveil\w*\b|\bintroduc(?:es|ed|ing)\b|\brolls? out\b|\bdebuts?\b|\bcommercial (?:availability|"
     r"launch)\b|\bgeneral availability\b|\bAI (?:chip|model|agent|platform)s?\b|\bbreakthrough\b|\bpartnership\b|"
     r"\bpartners? with\b|\bcollaborat\w*\b|\brecalls?\b|\brecalled\b|\bgrand opening\b|\bopens?\b.{0,30}\b(?:store|plant|"
     r"facility|factory|data center|office|location|campus|mine)\b", "LOW", None),
    ("regulatory or legal update",
     r"\bregulat\w*\b|\bsettle(?:s|d|ment)\b|\blitigation\b|\barbitration\b|\bpatents?\b|\bcourt\b|\bruling\b|\bcompliance\b|"
     r"\blicen[cs](?:e|es|ed|ing)\b|\bcertification\b|\bclearance\b|\bpermits?\b|\bapprovals?\b|\bauthori[sz]ation\b|\blawsuits?\b",
     "LOW", None),
]
CATEGORIES = TIER1 + TIER2
SEC_ITEMS = [("1.03", "bankruptcy", "HIGH"), ("4.02", "restatement or auditor", "HIGH"), ("5.01", "merger or acquisition", "HIGH"),
             ("1.02", "material agreement terminated", "LOW"), ("2.04", "credit event", "MEDIUM"),
             ("2.05", "restructuring", "MEDIUM"), ("2.06", "restructuring", "MEDIUM"), ("3.01", "delisting notice", "MEDIUM"),
             ("2.02", "earnings", "MEDIUM"), ("2.01", "deal update", "LOW"), ("4.01", "restatement or auditor", "LOW"),
             ("1.01", "material agreement", "LOW"), ("2.03", "financing", "LOW"), ("3.02", "financing", "LOW"),
             ("5.02", "management change", "LOW"), ("5.07", "shareholder vote", "LOW"), ("7.01", "disclosure", "LOW"),
             ("8.01", "disclosure", "LOW")]
# Macro data that a forecast or preview can be about; such a headline is a preview, not the release.
MACRO_DATA = {"rate decision", "foreign rate decision", "inflation release", "employment release", "labour indicator", "growth release"}
PREVIEW = (r"\bpreview\b|\bwhat to (?:watch|expect|know)\b|\bahead of\b|\b(?:week|day) ahead\b|\b(?:expected|forecast|seen|poised|"
           r"likely|set|due|tipped|anticipated) to\b|\bexpectations?\b|\bcould\b|\bmight\b|(?<!in )(?<!for )(?<!of )\bmay\b(?!\s+"
           r"(?:\d|sales|data|figures|payrolls|CPI|jobs|inflation|retail|PPI))|\bodds\b|\bbets?\b|\bwill (?:the|it)\b|\bconsensus\b|"
           r"\bpoll\b|\bsurvey of\b|\bwatch(?:ing|es)? for\b")
# Explicit company actions that count even when named after another event ("Q3 beat; raises guidance").
STRONG = {"guidance change", "bankruptcy", "restatement or auditor", "deal break", "dividend cut"}
# Generic words ("launches", "regulatory", "settlement") name a type only when nothing more specific is in the headline.
WEAK = {"technology or product", "regulatory or legal update"}
# Commentary, notices and anything that cannot itself move a price: a price move on the same day is not credited to it.
NO_BUMP = {"law-firm solicitation", "analyst action", "third-party forecast", "macro preview", "earnings date", "guidance reaffirmed",
           "insider transaction", "holdings disclosure", "credit rating affirmation", "foreign macro data", "foreign central bank"}
PREFIX = r"^\s*(?:UPDATE\s*\d*|BREAKING|EXCLUSIVE|REPORT|WATCH|ALERT|CORRECTION|UPDATED|EXCLUSIVE-?\w*)\s*[:\-–—]\s*"

DIRECTION = [
    ("positive", r"\bbeats?\b|\btops\b|\bexceeds?\b|\b(?:raises?|lifts?|boosts?|hikes?|ups)\b.{0,40}\b(?:guidance|outlook|forecast|"
                 r"dividend)\b|\bupgrade[sd]?\b|\brecord (?:revenue|profit|sales|earnings)\b|\bapprov(?:al|ed|es)\b|\bmeets?\b.{0,20}"
                 r"\bprimary endpoint\b"),
    ("negative", r"\bmiss(?:es|ed)?\b|\bfalls? short\b|\b(?:cuts?|lowers?|slashes|reduces|trims|withdraws?|suspends?)\b.{0,40}"
                 r"\b(?:guidance|outlook|forecast|dividend)\b|\bdowngrade[sd]?\b|\bwarns?\b|\bprobe\b|\brecalls?\b|\bdelay|"
                 r"\bfail(?:s|ed)?\b|\brejects?\b|\bcomplete response letter\b"),
]
SOURCE_WEIGHT = {"fed": "official primary source", "sec": "official primary source (regulatory filing)",
                 "bls": "official primary source", "alpaca": "licensed news wire (Benzinga)"}
LEVELS = ["INSUFFICIENT EVIDENCE", "LOW", "MEDIUM", "HIGH"]
STOP = {"the", "a", "an", "of", "to", "in", "on", "for", "and", "or", "as", "at", "by", "with", "its", "is", "are", "from",
        "after", "says", "said", "report", "reports", "update", "shares", "stock", "inc", "corp", "co", "ltd"}
RESULTS_REPORTED = r"(?<!to )(?<!will )\b(?:reports|reported|posts|posted|beats|misses|tops|delivers|delivered)\b"
EARNINGS_WORDS = r"\b(?:earnings|results|financial results|EPS)\b"
MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")
DATE_RX = (r"\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|"
           r"Nov(?:ember)?|Dec(?:ember)?)\.?\s+(\d{1,2}),?\s+(20\d\d)\b")


def norm_words(text: str) -> set[str]:
    w = re.findall(r"[a-z0-9]+", (text or "").lower())
    return {x for x in w if x not in STOP and len(x) > 1}


def similar(a: str, b: str) -> float:
    A, B = norm_words(a), norm_words(b)
    return len(A & B) / len(A | B) if A and B else 0.0


def clean_headline(head: str) -> str:
    return re.sub(PREFIX, "", head or "", flags=re.I).strip()


def _tier1(head: str) -> tuple[str, str, str] | None:
    for name, rx, lvl, _ in TIER1:
        m = re.search(rx, head, re.I)
        if not m:
            continue
        if name == "earnings date" and (not re.search(EARNINGS_WORDS, head, re.I) or re.search(RESULTS_REPORTED, head, re.I)):
            continue                      # a date for results, unless the results themselves are in the headline
        return name, lvl, m.group(0)[:60]
    return None


def _tier2(head: str) -> list[tuple[str, str, str]]:
    hits = []
    for i, (name, rx, lvl, _) in enumerate(TIER2):
        m = re.search(rx, head, re.I)
        if m:
            hits.append((m.start(), i, (name, lvl, m.group(0)[:60])))
    out = [h[2] for h in sorted(hits, key=lambda h: (h[2][0] in WEAK, h[0], h[1]))]
    if out and out[0][0] in MACRO_DATA:
        if re.search(PREVIEW, head, re.I):
            out[0] = ("macro preview", "LOW", re.search(PREVIEW, head, re.I).group(0)[:40] + " (a forecast or preview, not the release)")
        elif out[0][0] not in ("rate decision", "foreign rate decision") and re.search(FOREIGN, head) and not re.search(US_MARK, head):
            out[0] = ("foreign macro data", "LOW", re.search(FOREIGN, head).group(0) + " (not US data)")
    return out


def categorize(item: dict) -> list[tuple[str, str, str]]:
    """[(category, base level, the words that matched)], primary first.

    SEC filings are classified by their 8-K item numbers only. News is classified from the HEADLINE (summaries often
    mention older or unrelated events, and the licensed wire text is not stored, so a stored event can be re-checked
    under the same rules). Tier 1 (commentary, notices, deal and date updates) is checked first; then the event named
    earliest in the headline is the primary type. Official Fed text falls back to its summary when the title is generic."""
    if item.get("source") == "sec":
        its = item.get("items") or []
        return [(c, lvl, f"Item {i}") for i, c, lvl in SEC_ITEMS if i in its][:3]
    head = clean_headline(item.get("headline", ""))
    t1 = _tier1(head)
    if t1:
        return [t1]
    out = _tier2(head)
    if not out and item.get("source") in ("fed", "bls"):
        out = _tier2(item.get("summary", "") or "")
    return out[:3]


def direction_hint(item: dict) -> tuple[str | None, list[str]]:
    """What the text claims (beat, cut, downgrade...), from the headline (official sources: also their summary): the
    direction words, plus the primary event type's own direction (a bankruptcy is negative). Context words of a
    secondary type ("...for its spin-off") do not set a direction."""
    hay = clean_headline(item.get("headline", ""))
    if item.get("source") in ("fed", "bls", "sec"):
        hay = f"{hay} {item.get('summary', '')}"
    found = {}
    for d, rx in DIRECTION:
        m = re.search(rx, hay, re.I)
        if m:
            found[d] = m.group(0)[:50]
    cats = categorize(item)
    if cats:
        d = next((x[3] for x in CATEGORIES if x[0] == cats[0][0]), None)
        if d and d not in found:
            found[d] = cats[0][0]
    if len(found) == 2:
        return "mixed", [f"{k}: {v}" for k, v in found.items()]
    if found:
        k = next(iter(found))
        return k, [f"{k}: {found[k]}"]
    return None, []


def announced_date(headline: str) -> str | None:
    """A calendar date written in the headline ('on January 6, 2027'), as YYYY-MM-DD, or None."""
    m = re.search(DATE_RX, headline or "", re.I)
    if not m:
        return None
    mon = next(i for i, x in enumerate(MONTHS, 1) if x.startswith(m.group(1).lower()[:3]))
    try:
        return datetime(int(m.group(3)), mon, int(m.group(2))).date().isoformat()
    except ValueError:
        return None


# ------------------------------------------------------------------------------------------------ identities
GENERIC = {"inc", "corp", "corporation", "co", "company", "companies", "ltd", "limited", "plc", "sa", "se", "ag", "nv", "the",
           "holdings", "holding", "group", "international", "global", "technologies", "technology", "systems", "industries",
           "enterprises", "partners", "trust", "fund", "bancorp", "financial", "services", "solutions", "of", "and", "de",
           "new", "american", "america", "national", "united", "first", "general", "capital", "energy", "resources", "bank"}
# Brand names that headlines use instead of the legal name in the SEC file (the bots' own symbols first).
ALIASES = {"GOOGL": ["google", "youtube", "waymo", "alphabet"], "GOOG": ["google", "youtube", "waymo", "alphabet"],
           "META": ["meta", "facebook", "instagram", "whatsapp"], "AAPL": ["apple", "iphone"], "MSFT": ["microsoft", "azure"],
           "AMZN": ["amazon", "aws"], "JPM": ["jpmorgan", "chase"], "BAC": ["bofa", "bank of america"], "XOM": ["exxon", "exxonmobil"],
           "WMT": ["walmart"], "COST": ["costco"], "LLY": ["lilly"], "UNH": ["unitedhealth", "optum"], "V": ["visa"],
           "MA": ["mastercard"], "DIS": ["disney"], "BA": ["boeing"], "CAT": ["caterpillar"], "GE": ["ge aerospace", "general electric"],
           "GM": ["general motors"], "F": ["ford"], "JNJ": ["johnson & johnson", "j&j"], "PG": ["procter", "p&g"], "KO": ["coca-cola", "coke"],
           "C": ["citi", "citigroup"], "WFC": ["wells fargo"], "GS": ["goldman"], "MS": ["morgan stanley"], "BRK.B": ["berkshire"],
           "BRK.A": ["berkshire"], "T": ["at&t"], "TMUS": ["t-mobile"], "CMCSA": ["comcast", "nbcuniversal"], "HD": ["home depot"]}


def name_tokens(name: str | None) -> set[str]:
    words = re.findall(r"[a-z0-9]+", re.sub(r"/[a-z]{2,3}/", " ", (name or "").lower()))
    return {w for w in words if w not in GENERIC and (len(w) >= 3 or (len(w) == 2 and any(ch.isdigit() for ch in w)))}


def name_phrase(name: str | None) -> str:
    """The legal name without its suffixes: 'FIRST BANCORP /NC/' -> 'first bancorp', 'S&P Global Inc.' -> 's&p global'."""
    n = re.sub(r"/[a-z]{2,3}/", " ", (name or "").lower())
    n = re.sub(r"[.,]", " ", n)
    n = re.sub(r"\b(?:inc|corp|corporation|co|company|ltd|limited|plc|sa|se|ag|nv|llc|lp|holdings?|group)\b", " ", n)
    return " ".join(n.split())


def _mentions(ent: dict, headline: str) -> int | None:
    """Word position (0 = first word) at which the headline names the entity: a distinctive word of its legal name (also
    as the start of a longer word: 'SiriusXM'), the whole name without suffixes ('TC Energy', 'S&P Global'), a brand
    alias, or the ticker itself. None when the headline does not name it."""
    low = clean_headline(headline).lower()
    words = re.findall(r"[a-z0-9]+", low)
    flat = " " + " ".join(re.findall(r"[a-z0-9&']+", low.replace("-", " "))) + " "
    toks = name_tokens(ent.get("name"))
    tick = (ent.get("ticker") or "").lower()
    best = None
    for i, w in enumerate(words):
        if w in toks or any(len(t) >= 5 and w.startswith(t) for t in toks) or (tick and len(tick) >= 2 and w == tick.replace(".", "")):
            best = i
            break
    for a in ALIASES.get(ent.get("ticker") or "", []) + ([name_phrase(ent.get("name"))] if name_phrase(ent.get("name")) else []):
        a = " ".join(re.findall(r"[a-z0-9&']+", a.replace("-", " ")))
        k = flat.find(" " + a + " ") if a else -1
        if k >= 0:
            pos = len(flat[:k].split())
            best = pos if best is None else min(best, pos)
    return best


def verify_symbols(item: dict, tickers: dict, etfs: set[str]) -> tuple[list[dict], list[str]]:
    """The provider's ticker tags, checked against the SEC's official ticker file (companies) or the list of
    ETFs the bots know. Free-text ticker guessing is never done (it is how 'A', 'ALL' or 'IT' become false matches).
    A tag can still name a different company with the same symbol (a French 'AVT' is not Avnet): each company records
    whether the headline names it (`in_headline`) and whether it is the headline's subject (`subject`, named in its first
    three words). Only a company named in the headline can be the primary one, and a direction in the text is applied
    to it only when it is the subject. A story tagged with more than 4 tickers is a round-up: no primary company."""
    ok, bad = [], []
    head = item.get("headline", "")
    syms = [s.upper() for s in item.get("symbols") or []]
    for s in syms:
        t = tickers.get(s)
        if t:
            e = {"ticker": s, "cik": t["cik"], "name": t["name"], "exchange": t.get("exchange"), "kind": "company"}
            pos = _mentions(e, head)
            e["in_headline"], e["subject"] = pos is not None, pos is not None and pos <= 2
            ok.append(e)
        elif s in etfs:
            ok.append({"ticker": s, "cik": None, "name": s, "exchange": None, "kind": "fund"})
        else:
            bad.append(s)
    if item.get("cik") and not ok:
        cik = item["cik"]
        hit = next(({"ticker": k, "cik": v["cik"], "name": v["name"], "exchange": v.get("exchange"), "kind": "company"}
                    for k, v in tickers.items() if v["cik"] == cik), None)
        if hit:
            ok.append({**hit, "in_headline": True, "subject": True})          # the filer itself
        else:
            ok.append({"ticker": None, "cik": cik, "name": item.get("company"), "exchange": None, "kind": "company (no listed ticker)",
                       "in_headline": True, "subject": True})
    return ok, bad


def refresh_entity_flags(entities: list[dict], headline: str, source: str) -> None:
    """Recompute `in_headline` and `subject` for stored entities (events made before these flags existed)."""
    for e in entities:
        if not e.get("kind", "").startswith("company"):
            continue
        if source == "sec":
            e["in_headline"] = e["subject"] = True
            continue
        pos = _mentions(e, headline)
        e["in_headline"], e["subject"] = pos is not None, pos is not None and pos <= 2


# SIC code -> (sector, sector ETF); approximate, documented as such
SIC_SECTORS = [
    ((1311, 1389), "Energy", "XLE"), ((2911, 2911), "Energy", "XLE"), ((1000, 1499), "Materials", "XLB"),
    ((2834, 2836), "Health Care", "XLV"), ((2800, 2899), "Materials", "XLB"), ((2000, 2199), "Consumer Staples", "XLP"),
    ((3570, 3579), "Information Technology", "XLK"), ((3660, 3679), "Information Technology", "XLK"),
    ((3711, 3716), "Consumer Discretionary", "XLY"), ((3720, 3729), "Industrials", "XLI"), ((3812, 3812), "Industrials", "XLI"),
    ((3841, 3851), "Health Care", "XLV"), ((4011, 4799), "Industrials", "XLI"), ((4800, 4899), "Communication Services", "XLC"),
    ((4900, 4999), "Utilities", "XLU"), ((5411, 5411), "Consumer Staples", "XLP"), ((5912, 5912), "Consumer Staples", "XLP"),
    ((5200, 5999), "Consumer Discretionary", "XLY"), ((6798, 6798), "Real Estate", "XLRE"), ((6000, 6799), "Financials", "XLF"),
    ((7370, 7379), "Information Technology", "XLK"), ((7810, 7819), "Communication Services", "XLC"),
    ((8000, 8099), "Health Care", "XLV"), ((3400, 3599), "Industrials", "XLI"), ((2200, 2799), "Consumer Discretionary", "XLY"),
]
INDUSTRY_ETF = {3674: "SMH"}                              # semiconductors


def sector_of(sic: int | None) -> tuple[str, str | None]:
    if not sic:
        return "unknown (no SIC code)", None
    for (lo, hi), name, etf in SIC_SECTORS:
        if lo <= sic <= hi:
            return name, etf
    return "unmapped (SIC %d)" % sic, None


# ------------------------------------------------------------------------------------------------ materiality
def materiality(cats: list, item: dict, entities: list[dict], reaction: dict | None, watch: set[str]) -> tuple[str, list[str]]:
    """Level and the reasons for it. Reaction = the observed abnormal move (z-score) when prices exist.
    The base is the most serious event type the item states (SEC: any of its 8-K items). A price move raises the level
    only for the company's own news: commentary and notices (NO_BUMP) are not credited with a move on the same day."""
    basis = []
    if not cats and not reaction:
        return "INSUFFICIENT EVIDENCE", ["no recognised event type and no price data"]
    src = item.get("source")
    if src == "sec" or not cats:          # every 8-K item is a disclosed event; a headline's extra words may only be context
        lvl = max((LEVELS.index(c[1]) for c in cats), default=LEVELS.index("LOW"))
    else:
        lvl = max([LEVELS.index(cats[0][1])] + [LEVELS.index(c[1]) for c in cats[1:] if c[0] in STRONG])
    if cats:
        basis.append("event type: " + "; ".join(f"{c[0]} ('{c[2]}', base {c[1]})" for c in cats[:3])
                     + ("" if src == "sec" or len(cats) < 2 else " (the first is the primary type; the others count only "
                                                                   "when they are explicit company actions)"))
    basis.append(f"source: {SOURCE_WEIGHT.get(src, src)}")
    if src in ("fed", "bls") and cats and cats[0][0] in ("rate decision", "inflation release", "employment release"):
        lvl = max(lvl, LEVELS.index("HIGH"))
    syms = [e["ticker"] for e in entities if e.get("ticker")]
    if len(syms) > 4:
        lvl = min(lvl, LEVELS.index("LOW"))
        basis.append(f"round-up tagged with {len(syms)} tickers: not specific to one company")
    passive = bool(cats) and cats[0][0] in NO_BUMP
    if reaction and reaction.get("z") is not None:
        z = abs(reaction["z"])
        basis.append(f"observed abnormal move {reaction['abnormal']:+.2%} ({reaction['z']:+.1f} standard deviations, "
                     f"{reaction['ticker']} vs SPY)")
        if passive:
            if z >= 2:
                basis.append(f"not credited to this item: a {cats[0][0]} does not move a price by itself; look for the "
                             "company's own news on the same day")
        elif z >= 3:
            lvl = max(lvl, LEVELS.index("HIGH"))
        elif z >= 2:
            lvl = max(lvl, LEVELS.index("MEDIUM"))
        elif z < 1 and lvl >= LEVELS.index("MEDIUM") and src in ("alpaca", "sec") and cats and cats[0][0] not in MACRO_DATA:
            was = LEVELS[lvl]
            lvl -= 1
            basis.append(f"downgraded from {was}: the price barely reacted (under 1 standard deviation over "
                         f"{reaction.get('sessions_since', '?')} session(s)), so the market did not treat it as material")
    if watch & set(syms):
        basis.append("concerns a symbol the bots trade or hold: " + ", ".join(sorted(watch & set(syms)))
                     + " (listed for the day trader and FB41 in catalysts.json whatever its materiality)")
    return LEVELS[lvl], basis


# ------------------------------------------------------------------------------------------------ event identity
MARKET_CATS = {"rate decision", "foreign rate decision", "inflation release", "employment release", "labour indicator",
               "growth release", "central bank", "foreign central bank", "foreign macro data", "macro preview",
               "geopolitics or trade", "commodity supply"}


COMMENTARY_TYPES = {"analyst action", "third-party forecast", "credit rating", "credit rating affirmation"}


AUTHORS = BANKS[:-1] + r"|Moody'?s|S&P Global(?: Ratings)?|Fitch(?: Ratings)?|DBRS(?: Morningstar)?|KBRA|AM Best|KBW|William Blair|Monness[^,]*?Hardt|New Street Research|Seaport|Bernstein|HC Wainwright|AllInvest Securities|AlphaValue/Baader Europe|Deutsche Bank Research)"


def primary_entity(entities: list[dict], category: str | None, headline: str | None = None) -> dict | None:
    """The company an event is about: one the headline names. For an analyst's or a rating agency's note it is the company
    covered, not the bank or agency that wrote it (found from the bank's name in the headline, or else from the headline's
    subject); for other events the subject when it is tagged, else the first company named."""
    named = [e for e in entities if e.get("kind", "").startswith("company") and e.get("in_headline", True)]
    if not named:
        return None
    if category in COMMENTARY_TYPES:
        low = clean_headline(headline or "").lower()
        m = re.search(AUTHORS, low, re.I) if headline else None
        if m:
            a0 = len(re.findall(r"[a-z0-9]+", low[:m.start()]))
            a1 = len(re.findall(r"[a-z0-9]+", low[:m.end()])) - 1
            return next((e for e in named if not (a0 <= (_mentions(e, headline) if _mentions(e, headline) is not None else -9) <= a1)), None)
        return next((e for e in named if not e.get("subject")), None)
    return next((e for e in named if e.get("subject")), named[0])


def event_key(item: dict, cat: str | None, entities: list[dict], when: datetime) -> str:
    """Stable event identity: category + primary entity + New York date. The same story from two publishers, or
    an update of it, maps to the same key; an SEC filing keeps its filer. The primary entity is a company the headline
    names (a tag for a company it does not name is not used). Without one, market-wide types share 'market'; any other
    story is identified by its own headline words, so unrelated stories about unlisted companies never merge."""
    pe = primary_entity(entities, cat, item.get("headline"))
    prim = (pe["ticker"] or str(pe["cik"])) if pe else None
    if item.get("source") == "sec":
        prim = prim or str(item.get("cik"))
    if not prim:
        prim = "market" if (cat or "") in MARKET_CATS else \
            "h" + hashlib.sha1(" ".join(sorted(norm_words(clean_headline(item.get("headline", ""))))).encode()).hexdigest()[:6]
    ny = when.astimezone(__import__("zoneinfo").ZoneInfo("America/New_York")).date().isoformat()
    return f"{(cat or 'other').replace(' ', '-')}|{prim}|{ny}"


def event_id(key: str, first_headline: str) -> str:
    cat, prim, day = key.split("|")
    h = hashlib.sha1(key.encode()).hexdigest()[:6]
    return f"EV-{day.replace('-', '')}-{prim}-{cat}-{h}".replace(" ", "")


def is_new_information(item: dict, existing: dict | None, published: datetime) -> tuple[bool, str]:
    """A newly published article about an old event is not new market information."""
    hay = f"{item.get('headline', '')} {item.get('summary', '')}"
    if existing:
        return False, f"follow-up of {existing['id']} (first reported {existing['first_published']})"
    if re.search(r"\b(?:last (?:week|month|year)|earlier this (?:week|month|year)|recap|week in review|look back)\b", hay, re.I):
        return False, "the text points to an earlier event (recap or look-back)"
    return True, "first report of this event in the agent's records"
