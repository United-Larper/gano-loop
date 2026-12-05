---
title: 'Competitive and domain research: Ask GanoLoop chatbot and the cost of a missed palm'
type: 'competitive+domain'
topic: 'What Ask GanoLoop should copy from existing products; sourced inputs for cost ratio r (G-27) and RM at risk (G-16); replanting economics'
decision: 'What Ask GanoLoop copies from existing products, and which sourced figures replace COST_RATIO = 10 and fill the RM-at-risk inputs'
source: 'native run (3 researchers + 1 follow-up round, lead synthesis)'
status: complete
claims: {verified: 5, unverified: 7, disputed: 1}
preset: 'standard'
validation: 'normal'
created: '2026-12-05'
updated: '2026-12-06'
---

# Competitive and domain research: Ask GanoLoop chatbot and the cost of a missed palm

**Decision this research serves:** what Ask GanoLoop copies from existing products, and which sourced figures replace `COST_RATIO = 10` (G-27, #39) and fill the RM-at-risk inputs (G-16, #17).

## Executive summary

**Build Ask GanoLoop on the evidence pattern the BI leaders share, and set `COST_RATIO` to about 80, not 10.**

1. **The chat isn't new; evidence and replanting are.** LintraMax Quarto and SAWITX already answer plantation questions in plain language [2][4]. None of the plantation tools checked shows its evidence, and none plans replanting or keeps a Ganoderma census history [17][20]. Power BI, ThoughtSpot and Hex all put the query behind each answer in front of the user [6][7][8][10]. Copy that, and pitch "answers from field-verified data, with the query shown".
2. **A missed infected palm costs about RM52 a year. A field check costs about RM0.65.**
   - Inputs: MPOB's Oct 2026 FFB price (RM930/t at 19.74% OER), 17.77 t/ha estate yield, 148 palms/ha, and a 26–68% yield loss for infected palms [22][25][26][28]. Labour is minimum wage, RM1,700/month [29].
   - So r ≈ 80, with a range of 16–230. G-27's threshold doesn't move for any r ≥ 5, so the model's decision isn't sensitive to the exact value. The RM story is.
3. **Replanting is expensive, which makes it worth deciding with evidence.** RM14,000–16,000/ha to replant [32], plus about RM41,000/ha of gross revenue forgone over roughly 30 immature months. The chatbot compares blocks at a threshold the manager sets. MPOB publishes no threshold.

**Biggest caveat:** two inputs are weak. The yield-loss % comes from summaries of papers on different bases, and the palms a gang checks per day is unsourced. Both move r but leave it above 10 at every corner of the range. One question to a mandor fixes the second.


## D1 — What to copy from conversational BI tools

**The leaders all show the query behind the answer, and none publishes an accuracy figure.**

- **Evidence next to every number.** ThoughtSpot Spotter shows a colour-coded query view on every answer and its own docs tell users to "always check the search data query"; their example is Spotter failing to treat "southwest" as part of "southern" [8]. Power BI's verified answers carry a "How Copilot arrived at this" panel with the data, logic and filters [7]. Hex Threads streams each tool call, including the SQL, and links answers back to the cell that made them [10].
- **Say what changed on a follow-up.** Spotter prints one line such as "filter changed from this year to last 3 months" [8]. It's cheap and it catches silent filter drift.
- **Read-only, allow-listed, with worked examples.** Microsoft's Fabric data agent writes its own SQL but "doesn't generate SQL, DAX, or KQL queries that create, update, or delete data", runs under the asking user's permissions, is limited to tables the builder picks, and takes up to 100 question-to-query example pairs per source [6].
- **A verified tier checked first.** Power BI matches a question against human-approved answers before generating anything, shows a checkmark and the matched phrase, and matches narrowly: synonyms and extra filters match, a different measure doesn't [7].
- **Keep the model out of the arithmetic.** Tableau says its Pulse agent is "not asked to do math or query data"; it only explains governed metrics and cites the metric behind each fact [11] (vendor blog, read in search summary only: medium). Trudax's equivalent promise is "If the answer isn't in your data, Trudax will never invent one" [1], though its page also claims "85% accuracy", and shows no citation mechanism.
- **Charts in the conversation.** Hex returns charts inline, lets the user change the fields or chart type, and saves a thread as a project [10]. No source read documents a "pin chart to dashboard" feature; that part of our idea is an inference, not a copied pattern.
- **Honest limits.** Fabric caps answers at 25 rows and 25 columns and warns that earlier turns can skew later answers [6].
- **Accuracy is unpublished.** Microsoft says only "tested across a range of public and private datasets" [6]. Julius's "31% better than GPT-4" is self-reported [12]. No independent accuracy study of any of these products was found.

Spotter's feedback and coaching controls [9] and Tableau's "why" breakdown into top drivers and detractors [11] come from search summaries only (medium).

## D2 — Plantation tools in Malaysia and Indonesia

**Chat over plantation data exists (Quarto, SAWITX). Replanting planning and Ganoderma census history don't, in anything we found.**

- **Plantation chat is taken.** LintraMax Quarto (Malaysia) added LLM questions over operational data that return "data-backed insights, complete with charts and reports" in Nov 2025 [4]. SAWITX has an AI assistant, "AI Variance Analysis — Explain the gaps", alerts and typed entry [2]. Neither describes citations or evidence. Raih AI builds an estate twin with "auditable recommendations" but no chat [3]; Permia sells tree-level early warning [5].
- **Big planters build in-house dashboards, not chat.** Astra Agro names its own systems: PIMS, AMANDA and DINDA for productivity analysis and early anomaly detection [15]. FGV's stated stack is traceability (FGVTOP), weighing and fruit grading, with a plan to integrate with MPOB's national traceability system [13]. SD Guthrie's public material read here covers machines and drones, not chat [14]. IOI, KLK, Genting, United Plantations and Sinar Mas weren't reached, so this absence is weak.
- **Drone vendors are data sources, not chat rivals.** Aonic's software is spray planning, flight paths and a farmer financing app [16]. Agridence looks like supply-chain compliance (low) [21].
- **Replanting planning: no commercial tool found.** Block-level replanting priority exists only as academic GIS work (2009) and a 2025 UKM proposal that notes existing decision tools are built for large estates [20] (low-medium). Astra Agro uses drones "for replanting" in the field, not for planning [15].
- **Ganoderma: MPOB has a paper form and an info app.** MPOB's census form grades palms 0–4 by severity [18] (search summary). Its SawitSecure 2.0 app gives "targeted information on Ganoderma disease" but no census or replanting function [17]. MPOB has mapped Ganoderma incidence from replanting-scheme census data in a 2022 study [19].
- **Policy hook.** On 19 Nov 2026 the Plantation and Commodities Minister said AI in plantations must benefit smallholders, with data protection and "transparent and user-friendly" systems [14].

## D3 — What a missed palm and a field visit cost

**One missed infected palm costs about RM52 a year in lost fruit. Checking one flagged palm costs about RM0.65. So r is about 80, with a defensible range of roughly 16 to 230. Every value in that range is above today's placeholder of 10.**

### The figures

| # | Input | Value used | Range | Source | Confidence |
|---|---|---|---|---|---|
| 1 | FFB price | **RM930/t** (Oct 2026: RM47.11 per 1% OER × 19.74) | RM842–1,120/t (2025–26 monthly low/high) | MPOB monthly price, published per 1% OER [22][23]; national OER 2025 = 19.74% [25]; CPO held above RM4,100/t into Dec 2026 [24], so no price collapse since Oct | medium-high: price read from MPOB's table; OER from a summary of MPOB's Overview |
| 2 | Estate FFB yield | **17.77 t/ha/yr** (2025) | 15.98 (Sarawak) – 19.49 (Peninsular) | MPOB Overview 2025 [25] | medium-high |
| 3 | Palms per hectare | **148** | 136–148 "conventional" | MPOB OPIEJ density study [26] (2003) | medium-high |
| 4 | Fruit per palm | **120 kg/yr** (17.77 t ÷ 148) | 108–132 kg | derived from 2 and 3 | medium |
| 5 | Yield lost by an infected palm | **47%** (midpoint) | 26–68% | review figures: 26–46% at 31–67% BSR incidence; up to 68% for infected palms [28] | low-medium: different bases, read in summary |
| 6 | Worker day cost | **RM65/day** (RM1,700 ÷ 26 days) | rises to ~RM77 if RM2,000 lands mid-2027 | minimum wage RM1,700 since 1 Feb 2025 [29]; RM2,000 proposed from 2H 2027 [30][31] | wage medium-high; ÷26 days is our assumption |
| 7 | Palms checked per worker-day | **100** | 37–200 | **unsourced.** Anchors: MPOB's injector bulletin costs injection at 100 palms/day [37]; a tractor injector manages ~37/day [35]. A walk-and-look check should be at least as fast as injection | low: the weakest input |

The Ganoderma loss curve itself is solid at block level: a Johor case study puts the loss at 0.04 t/ha at palm age 10, rising to 4.34 t/ha at age 22 [27]. No source we could read gives kg lost per infected palm directly, which is why row 5 is the weak link on the loss side.

### The computation

- **Value of one healthy palm:** 0.120 t × RM930 = **RM112 a year** (gross revenue, not profit).
- **c_FN, one missed infected palm:** 47% × RM112 = **RM52.5 a year**. The range is RM29–76, or RM112 if the palm dies outright.
  - This leaves out spread to neighbouring palms, which we couldn't quantify. So it understates the cost, which is the safe direction for this argument.
- **c_FP, one wasted field visit:** RM65 ÷ 100 palms = **RM0.65**. The range is RM0.33 (200 palms a day) to RM1.77 (37 palms a day).
- **r = c_FN / c_FP ≈ 80.**
  - Lowest corner: 26% loss at 37 palms a day gives about 16.
  - Highest corner: 68% loss at 200 palms a day gives about 230 (about 340 if the palm dies).

**The answer barely depends on the exact r.** G-27's sensitivity table on #39 shows the fitted threshold T is the same for every r from 5 to 20 (v0: 0.08 → 0.07; v1: 0.05). The sourced range starts at 16. Any defensible r therefore puts T at the bottom of the grid, so the exact value matters for the RM story on the slide, not for the model's decision. (#39 is our own measurement, used here as an input, not as research evidence.)

### Worked example: the G-27 eval tiles (51 infected palms)

On #39, v0 under argmax found 39 of the 51 infected palms with 2 false alarms. The cost rule found 47, with 5 false alarms.

- **8 more infected palms caught:** 8 × RM52.5 = **about RM420 a year of fruit protected.**
- **3 more wasted visits:** 3 × RM0.65 = **about RM2.**
- **Total at risk across all 51 infected palms:** about **RM2,700 a year**, rising to about RM5,700 if they all die.

### Replanting economics

| Input | Value | Source | Confidence |
|---|---|---|---|
| Replanting cost | **RM14,000–16,000/ha** | Deputy Minister, Dewan Rakyat, 29 Oct 2026 [32] | high |
| Government support (2027) | RM300m in total: RM100m hybrid financing for about 4,500 smallholders, and RM200m PTSS loans for holdings up to 40.46 ha with a 4-year deferment | [32][33] | medium. **Disputed:** one report gives 4% interest, another 2% [33] |
| Earlier grant scheme | TSPKS 2.0 (2024): RM14,000/ha Peninsular, RM18,000/ha Sabah and Sarawak, half grant and half loan | [34] | low-medium (search summary) |
| Immature period | about 30 months to first harvest | non-MPOB blog [38] | low |
| Hexaconazole injection | RM8–10 per palm (2021 money; unclear whether that's per application or per course). Regime: 4.5 g a.i. in 3 L, 3 times at 6-month intervals | MPOB TT 677 [36] (search summary) | low-medium |
| Injector running cost | RM1.43/palm excluding chemical [37]; tractor injector about RM3.15/palm [35] | MPOB | medium |
| Sanitation at replanting | **not found** | none | none |
| MPOB replanting threshold | **not found; never claim one** | none | none |

**Gross revenue forgone by replanting:** 17.77 t × RM930 ≈ **RM16,500 per hectare per year**. Over about 30 immature months that is about RM41,000/ha, plus RM14–16k to replant. The chatbot can set these against a block's yearly Ganoderma loss at a threshold **the manager chooses**.

This is gross revenue, not margin: we didn't source a production cost. **Caveat on the treatment regime:** the MPOB Palm News item that gives the 3-injection regime describes it for *upper* stem rot, not basal stem rot [39]. The earlier research verified hexaconazole for BSR from other MPOB sources. Re-check that before the chatbot recommends a dose.

## Cross-dimension insights

- **Our difference is the data behind the chat, not the chat.** Quarto and SAWITX already answer plantation questions in plain language [2][4]. None of the plantation tools shows its evidence. The BI leaders all show the query behind each answer [6][7][8][10]. Combined, no plantation chatbot we found answers from field-verified data and shows the query and rows behind every number.
- **RM is the bridge between the chatbot and the model.** The same five inputs (price, OER, yield, density, loss %) produce r for G-27, RM at risk for G-16, and the replanting comparison. Put them in one place in `config.py` and the chatbot, the action plan and the slide all quote the same number.
- **Replanting is the open lane, and the economics make it hard to judge by eye.** No commercial replanting planner turned up [20]. A hectare forgoes about RM41k of revenue while immature on top of RM14–16k to replant [32]. An evidence-backed "which block next, at your threshold" answer is useful, and nobody else offers one.

## Recommendations

1. **G-27 (#39): set `COST_RATIO = 80`, citing this doc and the range 16–230.**
   - Rerun `ml/rescore.py` for v0 and v1, then post the new T on #39.
   - Demo day stays on `"argmax"`, as #39 decided.
   - Basis: medium overall. The loss % and the palms-per-day inputs are both low confidence, but the conclusion that r is well above 10 holds at every corner of the range.
2. **G-16 (#17): the "RM-at-risk inputs sourced" box can be ticked** with rows 1–5 of the figures table. Put on the slide: "≈ RM52 a year per infected palm (MPOB price, yield and density; loss 26–68% from literature)". Basis: medium-high for price and yield, low-medium for the loss %.
3. **Values ready to paste into `config.py`** for Amelia, the same values the chatbot quotes:
   ```python
   # Cost model: research-ask-ganoloop-cost-and-chat (2026-12-06). Gross revenue, not margin.
   FFB_PRICE_RM_PER_T = 930        # MPOB Oct 2026: RM47.11 per 1% OER x 19.74% OER (2025); range 842-1,120
   FFB_KG_PER_PALM_YEAR = 120      # MPOB 2025 estate yield 17.77 t/ha / 148 palms/ha; range 108-132
   INFECTED_YIELD_LOSS = 0.47      # midpoint of 26-68% (literature, low-medium confidence)
   FIELD_VISIT_RM = 0.65           # RM1,700/26 days / 100 palms per day (palms/day unsourced)
   REPLANT_RM_PER_HA = (14_000, 16_000)  # Dewan Rakyat, 29 Oct 2026
   RM_AT_RISK_PER_PALM_YEAR = FFB_KG_PER_PALM_YEAR / 1000 * FFB_PRICE_RM_PER_T * INFECTED_YIELD_LOSS  # ~52.5
   COST_RATIO = round(RM_AT_RISK_PER_PALM_YEAR / FIELD_VISIT_RM)  # ~81; range 16-230
   ```
   Block RM at risk = (suspected + confirmed palms) × `RM_AT_RISK_PER_PALM_YEAR`. Label it "per year, gross" wherever it appears.
4. **Ask GanoLoop: copy these five patterns** (D1), each cheap on SQLite:
   - Show the query and a "show rows" link beside every number [8][10].
   - Read-only connection with allow-listed views [6].
   - 10–15 hand-checked "verified" questions matched first, with every other answer labelled "generated" [7].
   - Numbers come only from query results, never from the model [11].
   - A one-line "what changed" on follow-ups [8].
   Charts: fixed chart types the user can edit, as Hex does [10]. "Pin to dashboard" is our own addition. Basis: high (primary docs), except the Tableau claim (medium).
5. **Position against Quarto and SAWITX, don't avoid them.** In Q&A: "They answer from operational records. We answer from field-verified data, and show the query behind every number." Basis: medium. The Quarto claim is from press, not tested.
6. **Never claim a replanting threshold.** The chatbot compares blocks at the manager's own threshold. Basis: none found in this run or the previous one.

## Open questions

- **How many flagged palms can a gang check in a day?** This is the most sensitive input to r. Answer it by asking one mandor, or through G-16's estate contact.
- **Kg lost per infected palm, and years from first symptom to death.** The full OPIEJ 12(1) paper [27] has it, but its PDF couldn't be decoded. Answer by opening it locally.
- **Whether hexaconazole RM8–10 is per application or per course**, and whether that regime applies to basal stem rot [36][39]. Answer by reading the TT 677 PDF locally.
- **Sanitation cost per hectare at replanting.** Not found. Ask MPOB or an estate.
- **PTSS interest rate, 2% or 4%** [33]. Check the Budget 2027 speech text.
- **Plantation chat at IOI, KLK, Genting, United Plantations and Sinar Mas.** Not reached. A Deepen run on D2 would cover it.

## Source appendix

| # | Supports | Publisher | Pub date | Accessed | Confidence |
|---|---|---|---|---|---|
| [1] | Trudax: Power BI agent, "never invent", 85% accuracy claim | [Trudax](https://trudax.ai/) | undated | 2026-12-05 | medium |
| [2] | SAWITX AI assistant, variance analysis, alerts | [SAWITX](https://sawitx.com/sawitx/) | undated | 2026-12-05 | medium |
| [3] | Raih AI estate twin, no chat | [Raih AI](https://raih.ai/) | undated | 2026-12-05 | medium |
| [4] | LintraMax Quarto LLM Q&A with charts | [Tech Critter](https://www.tech-critter.com/lintramax-quarto-ai-upgrade-for-plantation-management/) | 2025-11 | 2026-12-05 | medium |
| [5] | Permia tree-level early warning | [Permia Sensing](https://permiasensing.com/) | undated | 2026-12-05 | medium |
| [6] | Fabric data agent: read-only, allow-list, examples, 25-row cap, no accuracy figure | [Microsoft Learn](https://learn.microsoft.com/en-us/fabric/data-science/concept-data-agent) | 2026-05 | 2026-12-05 | high |
| [7] | Power BI verified answers, narrow matching, "How Copilot arrived at this" | [Microsoft Learn](https://learn.microsoft.com/en-us/power-bi/create-reports/copilot-prepare-data-ai-verified-answers) | 2026-09 | 2026-12-05 | high |
| [8] | Spotter query view, "what changed" line | [ThoughtSpot docs](https://docs.thoughtspot.com/cloud/latest/spotter-validate) | undated | 2026-12-05 | high |
| [9] | Spotter feedback and coaching | [ThoughtSpot docs](https://docs.thoughtspot.com/cloud/latest/spotter-error) | undated | 2026-12-05 | medium |
| [10] | Hex Threads: tool calls, cell refs, editable charts, save as project, governed mode | [Hex docs](https://learn.hex.tech/docs/explore-data/threads) | undated | 2026-12-05 | high |
| [11] | Tableau Pulse agent: LLM doesn't do math, cites metric, drivers/detractors | [Tableau blog](https://www.tableau.com/blog/tableau-pulse-enhanced-qa) | 2026-06 | 2026-12-05 | medium |
| [12] | Julius: shows code; 31% claim self-reported | [techpoint.africa](https://techpoint.africa/guide/i-tested-julius-ai-honest-review/) | undated | 2026-12-05 | low-medium |
| [13] | FGV digital stack, MPOB SKN integration | [Malaysiakini (FGV announcement)](https://www.malaysiakini.com/announcement/765550) | 2026-01 | 2026-12-05 | medium |
| [14] | SD Guthrie machines; minister: AI must benefit smallholders | [The Star](https://www.thestar.com.my/news/nation/2026/11/20/ai-adoption-in-plantations-must-benefit-smallholders) | 2026-11 | 2026-12-05 | medium-high |
| [15] | Astra Agro PIMS, AMANDA, DINDA; drones for replanting | [Astra Agro Lestari](https://www.astra-agro.co.id/2025/11/07/astra-agro-shares-its-digitalization-journey-with-ipb-agribusiness-students/) | 2025-11 | 2026-12-05 | high |
| [16] | Aonic software: spray planning, flight, financing | [Aonic](https://aonic.com/my/agriculture/proprietary-software/) | 2026 | 2026-12-05 | medium-high |
| [17] | SawitSecure 2.0: Ganoderma info, no census | [MPOB](https://mpob.gov.my/secure-sawit/) | undated | 2026-12-05 | high |
| [18] | MPOB Ganoderma census form, 0–4 grading | [MPOB](https://cdn.mpob.gov.my/wp-content/uploads/2024/10/Ganoderma-DISEASE-CENSUS-FORM.pdf) | 2024-10 | 2026-12-05 | medium |
| [19] | MPOB Ganoderma incidence mapping from replanting census | [MPOB POEB](https://poeb.mpob.gov.my/application-of-geospatial-technology-in-mapping-ganoderma-disease-incidence-of-oil-palm-smallholders-in-johor-a-case-study/) | 2022 | 2026-12-05 | medium |
| [20] | Replanting DSS only academic | [UKM](https://www.ukm.my/kursimpobukm/?p=12665) | 2025 | 2026-12-05 | low-medium |
| [21] | Agridence is supply-chain compliance | [Net Zero Compare](https://netzerocompare.com/software/agridence) | undated | 2026-12-05 | low |
| [22] | FFB price per 1% OER, Jan–Oct 2026 | [MPOB BEPI](https://bepi.mpob.gov.my/stat/web_report1.php?val=202684) | 2026-12 | 2026-12-06 | medium-high |
| [23] | FFB price per 1% OER, 2025 | [MPOB BEPI](https://bepi.mpob.gov.my/stat/web_report1.php?val=202584) | 2025-12 | 2026-12-06 | medium-high |
| [24] | CPO above RM4,100/t Dec 2026 | [NST](https://www.nst.com.my/amp/business/corporate/2026/11/1585367/cpo-prices-stay-above-rm4100-tonne-december-mpoc) | 2026-11 | 2026-12-06 | medium |
| [25] | OER 2025 19.74%; estate yield 17.77 t/ha | [MPOB Overview 2025](https://bepi.mpob.gov.my/images/overview/Overview2025.pdf) | 2026 | 2026-12-06 | medium-high |
| [26] | 136–148 palms/ha | [MPOB OPIEJ 3(2)](https://opiej.mpob.gov.my/economics-of-higher-planting-density-in-oil-palm-plantations/) | 2003-09 | 2026-12-06 | medium-high |
| [27] | Ganoderma loss 0.04 → 4.34 t/ha by age | [MPOB OPIEJ 12(1)](https://opiej.mpob.gov.my/economic-impact-of-ganoderma-incidence-on-malaysian-oil-palm-plantation-a-case-study-in-johor/) | 2012-03 | 2026-12-06 | high |
| [28] | 26–46% / up to 68% yield loss | [AGRIS (FAO)](https://agris.fao.org/search/zh/records/6511acd1401e7bb65a2b5bae) | 2021 | 2026-12-06 | low-medium |
| [29] | Minimum wage RM1,700 from 1 Feb 2025 | [The Edge](https://theedgemalaysia.com/node/742927) | 2025-02 | 2026-12-06 | medium-high |
| [30] | RM2,000 assumed 2H 2027; planter costs +9% | [NST](https://www.nst.com.my/amp/business/corporate/2026/11/1573684/wage-hike-may-push-plantation-costs-9pct) | 2026-11 | 2026-12-06 | medium-high |
| [31] | Budget 2027 RM2,000 from June 2027 | [The Star](https://www.thestar.com.my/business/business-news/2026/10/13/minimum-wage-hike-damper-for-planters) | 2026-10 | 2026-12-06 | high |
| [32] | Replanting RM14,000–16,000/ha; RM300m support | [The Star](https://www.thestar.com.my/news/nation/2026/10/29/govt-opens-two-initiatives-to-help-oil-palm-smallholders-weather-replanting-costs) | 2026-10 | 2026-12-06 | high |
| [33] | PTSS RM200m, 4-year deferment, interest disputed | [The Star](https://www.thestar.com.my/business/business-news/2026/10/09/budget-2027-govt-introducing-rm200mil-in-easy-financing-for-oil-palm-replanting) | 2026-10 | 2026-12-06 | medium |
| [34] | TSPKS 2.0 RM14k / RM18k per ha | [NST](https://www.nst.com.my/amp/news/nation/2024/10/1120422/updated-govt-approved-rm529-million-smallholder-palm-oil-replanting) | 2024-10 | 2026-12-06 | low-medium |
| [35] | Tractor injector ~37 palms/day, ~RM3.15/palm | [MPOB JOPR 30(1)](https://jopr.mpob.gov.my/development-and-field-evaluation-of-a-tractor-mounted-oil-palm-trunk-injector/) | 2018-03 | 2026-12-06 | medium |
| [36] | Hexaconazole RM8–10/palm, regime | [MPOB TT 677](https://tot.mpob.gov.my/files/2021/06/B2-MIS-TT-No.-677.pdf) | 2021-07 | 2026-12-06 | low-medium |
| [37] | Injector RM1.43/palm at 100 palms/day | [MPOB TT 546](https://tot.mpob.gov.my/files/2020/02/TT546.pdf) | 2020-02 | 2026-12-06 | low-medium |
| [38] | ~30 months to first harvest | [EOS blog](https://eos.com/blog/oil-palm-plantation) | undated | 2026-12-06 | low |
| [39] | Injection regime is for upper stem rot; 221,000 ha, RM1.5bn | [MPOB Palm News](https://prestasisawit.mpob.gov.my/ms/palmnews/news/32566) | 2021-10 | 2026-12-06 | medium |

## Staleness map

The re-check dates come from `recon_kit.py staleness`, using these windows: price 3 months, wage and replanting 6, features 6, players 18, yield, loss and control 36.

| Claim | Published | Re-check by | Note |
|---|---|---|---|
| FFB price per 1% OER [22] | 2026-12 | **2027-03-01** | Refresh `FFB_PRICE_RM_PER_T` monthly from MPOB if the chatbot quotes RM live |
| OER 2025 [25] | 2026-01 | stale (2026-04) | The annual figure is the right one for a yearly loss. Swap in the 2026 OER when MPOB publishes it |
| Minimum wage [29] | 2025-02 | stale (2025-08) | Still current per NST Nov 2026 [30]. **Re-check June 2027** when RM2,000 is due |
| Replanting cost and PTSS [32][33] | 2026-10 | 2027-04-01 | |
| Power BI verified answers [7] | 2026-09 | 2027-03-01 | |
| Fabric data agent [6] | 2026-05 | stale (2026-11) | The page was updated 2026-11-30, so its content is current |
| Quarto LLM Q&A [4] | 2025-11 | stale (2026-05) | Re-check before using it in pitch Q&A |
| No replanting planner found [20] | 2025 | stale (2026-07) | Absence claim. Cheap to re-search |
| Palms/ha [26], yield loss [28], hexaconazole [36] | 2003–2021 | stale | Agronomy constants that change slowly. The real gap is how directly they were read, not their age |

Earliest live re-check: **the FFB price, by 2027-03-01**.
