---
categories:
  - "[[Research]]"
type: investigation
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "INV71-0038"
kind: "causal"
confidence: "MODERATE"
tags:
  - type/research
  - domain/methods
---

# INV71-0038 Causal chain C1 Interest rates - financing costs - corporate

> [!info] Chosen by the loop, from its own approved queue (highest tier, then score) (agenda item Q71-0047), 2026-12-07T23:22:42+00:00 to 2026-12-07T23:22:43+00:00 UTC. Stop: question answered within budget.

**Question.** Causal chain C1: Interest rates -> financing costs -> corporate investment -> supplier revenue -> employment -> consumer spending: which links can be measured, and do they hold?

**Conclusion.** Interest rates -> financing costs -> corporate investment -> supplier revenue -> employment -> consumer spending: measured links supported C1-L1, C1-L3, C1-L4; weakest link C1-L2. A chain is no stronger than its weakest link: the measured links are associations with the stated confounder controlled, the rest are documented mechanisms or unmeasurable here. C1-L1 interest rates -> financing costs: SUPPORTED (MEASURED RELATIONSHIP; P(supported) stated beforehand 0.90); change_2021_2024_pp 0.7469 | C1-L2 financing costs -> corporate investment: WEAK (MEASURED RELATIONSHIP; P(supported) stated beforehand 0.35); spearman -0.0655, partial_given_revenue_growth -0.0396 | C1-L3 corporate investment -> supplier revenue: SUPPORTED (MEASURED RELATIONSHIP; P(supported) stated beforehand 0.60); same_year_corr 0.6398, partial_given_other_revenue_growth 0.2717, A_leads_B_corr -0.0306, B_leads_A_corr 0.1318, reverse_causality_flag False | C1-L4 supplier revenue -> employment: SUPPORTED (MEASURED RELATIONSHIP; P(supported) stated beforehand 0.40); corr -0.5096, corr_without_2020 -0.5645, partial_given_other_revenue_growth -0.2407, A_leads_B_corr -0.0743, B_leads_A_corr 0.3782, reverse_causality_flag True | C1-L5 employment -> consumer spending: WEAK (MEASURED RELATIONSHIP; P(supported) stated beforehand 0.45); corr -0.4109, corr_without_2020 -0.8168, partial_given_other_revenue_growth -0.0409, A_leads_B_corr 0.5301, B_leads_A_corr -0.0738, reverse_causality_flag False

## Reasoning chain (14 steps)

| Step | Note |
|---|---|
| observe | Causal chain C1: Interest rates -> financing costs -> corporate investment -> supplier revenue -> employment -> consumer spending: which links can be measured, and do they hold? |
| why it matters | tier 1 score 21: {"analytical_value": 2, "evidence_quality": 2, "missing_evidence_importance": 1, "falsifiability": 2, "novelty": 2, "economic_plausibility": 2, "data_accessibility": 3, "financial_significance": 3, "research_cost": 2, "misleading_risk": 2} |
| retrieve existing knowledge | FB68 retrieval: ['Interest-rate changes reach every sector through a different channel', '00 - Financial Brain 70.0 Market Discovery Command Center', 'Cross-domain reasoning graph', 'How interest rates reach a utility', "[[H71-0003 The big cloud companies' capital spending is the chip makers' revenue in the same year]] The big cloud companies' capital spending is the chip makers' revenue in the same year"]; memory: 0 prior hypotheses, 0 prior investigations, 0 recorded failures; lessons consulted: none matched |
| identify missing evidence | none beyond the stated biases |
| generate explanations | Interest rates -> financing costs -> corporate investment -> supplier revenue -> employment -> consumer spending |
| investigate the strongest | C1-L1 interest rates -> financing costs: SUPPORTED (MEASURED RELATIONSHIP; P(supported) stated beforehand 0.90); change_2021_2024_pp 0.7469 / C1-L2 financing costs -> corporate investment: WEAK (MEASURED RELATIONSHIP; P(supported) stated beforehand 0.35); spearman -0.0655, partial_given_revenue_growth -0.0396 / C1-L3 corporate investment -> supplier revenue: SUPPORTED (MEASURED RELATIONSHIP; P(supported) stated beforehand 0.60); same_year_corr 0.6398, partial_given_other_revenue_growth 0.2717, A_leads_B_corr -0.0306, B_leads_A_corr 0.1318, reverse_causality_flag False / C1-L4 supplier revenue -> employment: SUPPORTED (MEASURED RELATIONSHIP; P(supported) stated beforehand 0.40); corr -0.5096, corr_without_2020 -0.5645, partial_given_other_revenue_growth -0.2407, A_leads_B_corr -0.0743, B_leads_A_corr 0.3782, reverse_causality_flag True |
| search for contradictory evidence | C1-L4 counterexamples: 2015: -6.5% vs -9.8%; 2016: -7.2% vs -5.7%; 2023: +9.7% vs +4.2% / C1-L5 counterexamples: 2023: +4.2% vs +7.3% |
| investment implications | none: research only |
| confidence and uncertainty | MODERATE |
| testable hypotheses | none |
| next research task | none |
| record | registry + state/fb71/investigations/[[INV71-0038 Causal chain C1 Interest rates - financing costs - corporate]].json |
| update memory | recall index updated |
| stop | question answered within budget |

## Verified facts

No filing-level figures in this record (its evidence is a registered test result, a market-data series or a source named above).

## Counterarguments

- C1-L4 counterexamples: 2015: -6.5% vs -9.8%; 2016: -7.2% vs -5.7%; 2023: +9.7% vs +4.2%
- C1-L5 counterexamples: 2023: +4.2% vs +7.3%

## Sources

- tools/fb71/causal.py

FB68 notes retrieved: [[Interest-rate changes reach every sector through a different channel]], [[00 - Financial Brain 70.0 Market Discovery Command Center]], [[Cross-domain reasoning graph]], [[How interest rates reach a utility]], [[H71-0003 The big cloud companies' capital spending is the chip makers' revenue in the same year]]

## Connections

- **interest rates → financing costs** (MEASURED): C1-L1: the 2022-2023 tightening cycle raised market rates; companies pay the new rate only as debt matures or floats (see [[Interest-rate changes reach every sector through a different channel]]). registered chain C1, link C1-L1: SUPPORTED (change_2021_2024_pp 0.7469); P(supported) stated beforehand 0.9
- **financing costs → corporate investment** (MEASURED): C1-L2: a higher cost of capital lowers the value of new projects (corporate finance). registered chain C1, link C1-L2: WEAK (spearman -0.0655; partial_given_revenue_growth -0.0396); P(supported) stated beforehand 0.35
- **corporate investment → supplier revenue** (MEASURED): C1-L3: one company's capex is a capital-goods maker's revenue (T4 for cloud spenders and chip makers). registered chain C1, link C1-L3: SUPPORTED (same_year_corr 0.6398; partial_given_other_revenue_growth 0.2717; B_leads_A_corr 0.1318; reverse_causality_flag False); P(supported) stated beforehand 0.6
- **supplier revenue → employment** (MEASURED): C1-L4: lower orders lead to lower hiring and layoffs. registered chain C1, link C1-L4: SUPPORTED (corr -0.5096; corr_without_2020 -0.5645; partial_given_other_revenue_growth -0.2407; B_leads_A_corr 0.3782; reverse_causality_flag True); P(supported) stated beforehand 0.4
- **employment → consumer spending** (MEASURED): C1-L5: household income from work funds most consumer spending. registered chain C1, link C1-L5: WEAK (corr -0.4109; corr_without_2020 -0.8168; partial_given_other_revenue_growth -0.0409; B_leads_A_corr -0.0738; reverse_causality_flag False); P(supported) stated beforehand 0.45

Graph: [[Cross-domain reasoning graph]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]
