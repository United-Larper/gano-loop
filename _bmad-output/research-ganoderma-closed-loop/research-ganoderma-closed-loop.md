---
title: 'Competitive research: Ganoderma closed-loop flow for an oil palm estate digital twin'
type: 'competitive'
topic: 'Ganoderma detect -> work order -> field check -> verified labels -> retrain, shown on a 3D estate twin'
decision: 'Is the flow novel and competitive enough for the hackathon team to pursue?'
source: 'native run (2 Haiku researchers + Opus lead spot-checks)'
status: complete
preset: 'standard'
validation: 'normal'
created: '2026-12-01'
updated: '2026-12-01'
---

# Competitive research: Ganoderma closed-loop flow

**Decision this research serves:** Is the flow novel and competitive enough for the hackathon team to pursue?

## Executive summary

**Pursue it, with a narrowed claim.** No commercial product or published work was found that runs the full loop (detect, dispatch to field crew, field verification, retrain). Detection itself is crowded academic ground, so the pitch must lead with the loop, not the detector.

1. **The gap looks open (medium confidence).** Ganoderma detection exists only as academic or research-prototype work [2][3][4][5][20]. The closest system, the "Gano Stage" phone app, pushes predictions to a GIS dashboard but has no task dispatch and lists retraining from corrected labels only as future work [1]. Estate census is still largely paper or logbook based [6]. Vendor websites were not crawled, so "not found" is not proof of absence.
2. **Local need is strong and citable.** About RM1.5bn a year in losses is MPOB's long-running headline figure [9][10]. About 13.7% of 1.46m ha surveyed was infected, per MPOB data reported in 2025 [11][12]. MPOB calls it a national economic concern and reports >20% infection in some mature plantings [14].
3. **The AI is real but must be pitched honestly.** RGB/near-RGB UAV methods report roughly 69-74% test accuracy [2][5]. The higher accuracies (92%) need hyperspectral or multispectral cameras [3][4], and lightly infected palms are hard to separate [4]. Report your measured score, and pitch "map visibly infected palms at scale", not early warning.

**Biggest caveat:** treatment advice beyond sanitation and hexaconazole injection is unverified. No MPOB replant threshold was found. Do not put soil mounding, isolation trenches or a replant % on a slide without a source.

## D1 — Is the gap open?

**Detection is academic, not commercial.** Malaysian groups report UAV Ganoderma detection with an ANN at 72.73% test accuracy [2]. MPOB reports drone hyperspectral OBIA at 92.5% [3] and multispectral OBIA at 91.8%, noting that lightly infected palms are very hard to separate from healthy ones [4]. A UAV-vs-satellite comparison reached 68.28% [5]. A 2026 Indonesian paper trains YOLO26 on the public 1,133-image UAV dataset [20][18]. Commercial diagnostics are lab or field kits (PCR, ELISA, GanoSken tomography), not AI survey services [8] (low-medium confidence, from snippets). No drone analytics firm checked (Aerodyne, Poladrone/Aonic, Agridence, plantation groups) was found offering Ganoderma detection. Poladrone's AI drone targets rhinoceros beetle [D1 digest].

**Closest analogue: Gano Stage [1].** A smartphone app (MobileNetV2, 313 photos) classifies BSR stage and pushes results to a Web GIS dashboard. It has no work-order step, and retraining from user-corrected images is listed only as future work.

**Operations side.** Pest and disease census remains paper or logbook based; a smallholder handbook says an effective simple census tool is not yet available [6] (medium confidence; 2016 source). Plantation "digital twin" claims exist only as vendor marketing [7] (low confidence).

**Verdict:** no full loop found. Two independent passes (researcher + lead spot-check) agree. Confidence is medium.

## D2 — Is the evidence right?

| Claim | Best figure | Status | Ref |
|---|---|---|---|
| Annual loss, Malaysia | ~RM1.5bn/yr (range RM225m-RM1.5bn in academic work) | verified as a headline figure; methodology not seen, figure dates from ~2012 and is reused | [9][10] |
| National incidence | 199,644 ha of 1.46m ha surveyed = 13.7% | verified (Reuters citing MPOB; MPOB Sept 2025 deck gives 199,633 ha) | [11][12] |
| Smallholder incidence | 9.2% of 37,360 ha surveyed; lateritic soils 27.7% | verified (fetched) | [13] |
| Hotspots | >20% in some mature plantings; MPOB SOP exists | medium (press via MPOB) | [14] |
| Yield impact | ~14% infection -> 20-60% FFB loss/ha (industry estimate); 0.04-4.34 t/ha by stand age | medium / high | [11][17] |
| Sanitation at replanting | excavate stumps and roots, plough, rotavate: reduces BSR | verified | [15][16] |
| Hexaconazole trunk injection | limits spread, prolongs infected standing palms; MPOB now pushes nano-hexaconazole | verified | [15][16] |
| Biocontrol | sanitation, fungicide, biocontrol all "only partly effective"; tolerant lines targeted 2026 | medium | [16] |
| Soil mounding, isolation trenches | — | **not found**: do not claim | — |
| Replant trigger | — | **not found**; only a secondary "~50% palm loss forces early replanting" | — |

The earlier "USD500m" and "7.4% incidence" figures from the forge are superseded by the rows above.

## D3 — Rubric fit (lead's assessment, not research findings)

Scored against the ATOX handbook's proposed rubric [19]. These are judgement estimates, not measured results.

| Criterion (weight) | Estimate | Why | Main risk |
|---|---|---|---|
| Local Need & Impact (30) | 24-27 | RM1.5bn/yr, 13.7% infected, MPOB "national concern" [9][11][14] | No first-hand estate voice; figures are reused headlines |
| AI Integration (20) | 14-17 | Trained detector + human-in-the-loop label loop | Modest RGB accuracy; "retraining" must be shown, not claimed |
| Innovation & Creativity (20) | 13-16 | Loop not found commercially [1][6] | Judges may see "another detector" if the loop is buried |
| Prototype Execution (20) | 12-16 | Dataset ready [18]; YOLO fine-tune is routine | 1.5 days for model + 3D scene + workflow screens |
| Presentation & Pitch (10) | 7-9 | Clear problem, measurable result, honest limits | 3-minute slot for a 7-8 step flow |
| **Total** | **~70-85** | | |

**Hi3D special award: medium.** 3D is earned only if the scene is generated from detections and the palm models (healthy, yellowing, collapsed) are made in Hi3D. Pure creative entries (games, characters, art) are likely stronger on that award's own terms.

## Cross-dimension insights

- **The loop answers the data weakness.** The dataset's "healthy" labels are not lab-confirmed [18], and accuracy on lightly infected palms is the field's known bottleneck [4]. Field-verified labels from mandors target exactly that, which makes the loop technically motivated, not just a pitch device.
- **The loss figure needs care.** The strongest local-need number (RM1.5bn) is an old, reused headline [9][10], while the incidence figure is recent [11][12]. Lead the pitch with incidence and use the loss figure as context.

## Recommendations

1. **Pursue the Ganoderma closed loop** as the demo core. Basis: D1 (medium) and D2 (high on incidence). Feeds: forge Locked section, PRD problem statement.
2. **Pitch order:** incidence [11][12], then loss [9], then demo, then measured model score, then a one-cycle loop demo, then the operations roadmap. Basis: high/medium.
3. **Show one real retrain or relabel cycle in the demo**, even on a small set. A slide that only says "continuous learning" will not score. Basis: assessment.
4. **Only claim verified treatments** (sanitation at replanting, hexaconazole injection). Severity comes from the field check, and the rule table maps severity to action. Basis: verified [15][16]; mounding and trenches are unverified.
5. **Before 5 Dec, try for one estate voice** (a call with a manager or krani) to lift Local Need above desk research. Basis: rubric asks for evidence.

## Open questions

- Do vendors (Aerodyne, Aonic, SD Guthrie digital teams) sell Ganoderma survey services not visible in search? Answer by checking product pages or asking at the event's mentor session.
- MPOB's replant threshold and SOP text: request from MPOB or find the 2025 SOP.
- Achievable mAP on the Mendeley dataset with YOLO in an hour: answer with a quick spike before the event.

## Addendum (2026-12-04): two vendors checked

An AI-search summary claimed that HSS GDT and Dr. Ganoderma are "closed-loop systems" that retrain from ground truth. We checked their own public pages on 4 Dec 2026, and **that claim isn't supported**.

| | HSS GDT [21] | Dr. Ganoderma [22] |
|---|---|---|
| Company | PT Safiullin Digital Indonesia (Jakarta) | Librae AI Labs Sdn Bhd (Malaysia; also an India entity) |
| Status | Describes itself as an "R&D/MVP project"; pilots agreed per estate in Indonesia and Malaysia | Claims "Production Platform Live", but its portal (drganoderma.librae.work) failed DNS lookup on 4 Dec, so this is unverified |
| Sensing | Satellite, then fixed-wing LiDAR and thermal, then rotary-wing hyperspectral; palm-level "risk signals" | Sentinel-2 and multispectral drone, red-edge 705/740 nm; claims detection "up to 12 months before visual symptoms" |
| Field verification | Partly: field and lab checks "recorded separately" in an inspection report, "where performed" | Not stated |
| Retraining from verified results | Not stated | Not stated |
| Work orders to crews | Not stated | Not stated ("exact coordinates" for managers) |
| GIS export | Not stated | Shapefile export for field crews |
| Named Malaysian deployments | Not stated | Not stated (claims "alignment with MPOB pathology priorities") |

**Verdict:** the loop gap still stands (medium confidence). Neither vendor says it issues work orders from detections or retrains from field-verified labels. Two caveats: we read only public pages, and Librae's portal and technical paper and GDT's technical PDF weren't read.

**What changes:**
- **Novelty claim, stated precisely:** "Of the systems we checked, including HSS GDT and Dr. Ganoderma, none states that it retrains from field-verified results or issues work orders from detections." Never say "no product exists".
- **Competitors exist,** including one Malaysian. Both lead with pre-symptomatic prediction from richer sensors, which makes "verification over prediction" a clean contrast with them.
- **GIS export is expected, not a differentiator** (Librae exports shapefiles). That backs spine AD-13.
- **Correction to the same AI-search summary:** Peninsular Malaysia spans UTM 47N and 48N (the boundary is 102°E), Sarawak is mostly 49N–50N, and Sabah is 50N. It isn't "48N for Sabah and Sarawak".

## Source appendix

| # | Supports | Publisher | Pub date | Accessed | Confidence |
|---|---|---|---|---|---|
| [1] | Gano Stage: app + GIS, retraining future work | [Frontiers in Remote Sensing / Univ. Tokyo](https://www.frontiersin.org/journals/remote-sensing/articles/10.3389/frsen.2025.1553844/full) | 2025-02 | 2026-12-01 | high |
| [2] | UAV ANN 72.73% test accuracy | [Remote Sensing / Universiti Malaya](https://knova.um.edu.my/research_publications_2021_2025/9567) | 2022-03 | 2026-12-01 | high |
| [3] | Hyperspectral OBIA 92.5% | [JOPR / MPOB](https://jopr.mpob.gov.my/?p=13375) | 2024 | 2026-12-01 | medium |
| [4] | Multispectral OBIA 91.8%; light infection hard | [JOPR 32(3) / MPOB](https://jopr.mpob.gov.my/analysis-of-multispectral-imagery-from-unmanned-aerial-vehicle-uav-using-object-based-image-analysis-for-detection-of-ganoderma-disease-in-oil-palm/) | 2020-09 | 2026-12-01 | high |
| [5] | UAV vs satellite 68.28% | [ISPRS Annals](https://isprs-annals.copernicus.org/articles/X-4-W1-2022/25/2023/) | 2023 | 2026-12-01 | medium |
| [6] | Census paper-based; no simple tool | [WUR Smallholder Handbook Module 5](https://perennialcrops.wur.nl/system/files/Module%205%20-%203rd%20edition%20-%202016-08.pdf) | 2016-08 | 2026-12-01 | medium |
| [7] | Plantation digital twin claims are vendor marketing | [InfoSAWIT](https://www.en.infosawit.com/news/16893/welcoming-the-era-of-smart-plantations-through-digital-transformation) | undated | 2026-12-01 | low |
| [8] | Diagnostics are lab/field kits (GanoSken) | [MPOB TOT TT 442](https://tot.mpob.gov.my/2020/02/18/tt-no-442-ganosken-for-early-detection-of-ganoderma-infection-in-oil-palm/) | 2020-02 | 2026-12-01 | low |
| [9] | ~RM1.5bn/yr loss; 221,000 ha affected | [New Straits Times](https://www.nst.com.my/amp/business/home/2021/10/732768/mpob-develops-solution-control-oil-palm-top-stem-rot) | 2021-10 | 2026-12-01 | medium |
| [10] | RM225m-RM1.5bn (up to USD500m) range | [SpringerPlus](https://springerplus.springeropen.com/track/pdf/10.1186/2193-1801-2-555) | 2013 | 2026-12-01 | medium |
| [11] | 199,644 ha / 1.46m ha = 13.7%; 14% -> 20-60% FFB loss | [UkrAgroConsult citing Reuters/MPOB](https://ukragroconsult.com/en/news/palm-tree-yields-threatened-by-fungal-infestation) | 2025 | 2026-12-01 | medium |
| [12] | MPOB deck: 199,633 ha affected | [MPOB presentation, Fedepalma conference](https://fedepalma.org/conferenciainternacional/wp-content/uploads/2025/09/6.-Hefni-Rusli_21st-Plantilla-Conferencia-Internacional-24092025-1_compressed.pdf) | 2025-09 | 2026-12-01 | medium |
| [13] | Smallholder survey 9.2%; lateritic 27.7% | [JOPR 32(2) / MPOB](https://jopr.mpob.gov.my/surveillance-of-ganoderma-disease-in-oil-palm-planted-by-participants-of-the-smallholders-replanting-incentive-scheme-in-malaysia/) | 2020-06 | 2026-12-01 | high |
| [14] | >20% in some mature plantings; SOP exists; national concern | [MPOB Palm News (Borneo Post)](https://prestasisawit.mpob.gov.my/en/palmnews/news/38511) | 2025-10 | 2026-12-01 | medium |
| [15] | Sanitation at replanting; hexaconazole injection | [FAO AGRIS (MPOB, Idris)](https://agris.fao.org/search/es/records/6473570853aa8c8963069063) | undated | 2026-12-01 | medium |
| [16] | IGMS; partly effective controls; nano-hexaconazole | [FAO AGRIS (MPOB presentation)](https://agris.fao.org/search/en/records/647480e22d3f560f80b18cae) | ~2025 | 2026-12-01 | medium |
| [17] | Yield drop 0.04-4.34 t/ha by stand age | [MPOB OPIEJ 12(1)](https://opiej.mpob.gov.my/economic-impact-of-ganoderma-incidence-on-malaysian-oil-palm-plantation-a-case-study-in-johor/) | 2012-03 | 2026-12-01 | high |
| [18] | Public UAV dataset; negatives not lab-confirmed | [Mendeley Data](https://data.mendeley.com/datasets/s23jvbpnr3) | 2026 | 2026-12-01 | high |
| [19] | Judging rubric (proposed) | [ATOX x TAMAPUSC handbook](https://docs.google.com/document/d/1iKdtKvoFrPp-v3g_BHJo2OUX6JHjNYobfdNjrZmxyeA/edit?tab=t.0) | 2026-11 | 2026-12-01 | high |
| [20] | YOLO26 on 1,133-image dataset | [JESSI (Univ. Negeri Makassar)](https://journal.unm.ac.id/index.php/JESSI/article/download/11502/8650/52108) | 2026 | 2026-12-01 | medium |
| [21] | HSS GDT: R&D/MVP, field checks in inspection report, no retraining stated | [ganodermadetection.com](https://www.ganodermadetection.com/projects/gdt) | 2026 | 2026-12-04 | medium |
| [22] | Dr. Ganoderma: Malaysian, shapefile export, no verification or retraining stated | [librae.work](https://librae.work/ganoderma) | undated | 2026-12-04 | medium |

## Staleness map

| Claim class | Re-check by | Why |
|---|---|---|
| Competitive gap (D1) | before 5 Dec 2026 | Fastest-moving; vendors not crawled |
| Incidence figure [11][12] | 2027-09 | Next MPOB survey cycle |
| Loss figure [9][10] | now | Already a decade-old estimate |
| Rubric [19] | 4 Dec 2026 briefing | Marked "pending final approval" |

Earliest re-check: the competitive gap and rubric, both before the event.
