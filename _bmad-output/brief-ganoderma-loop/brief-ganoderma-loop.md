---
title: "GanoLoop: closing the Ganoderma loop on a 3D estate twin"
template: brief
version: 1.3.0
status: final
created: "2026-12-01"
updated: "2026-12-01"
sources:
  - ../forge-estate-digital-twin/forge-estate-digital-twin.md
  - ../research-ganoderma-closed-loop/research-ganoderma-closed-loop.md
  - https://docs.google.com/document/d/1iKdtKvoFrPp-v3g_BHJo2OUX6JHjNYobfdNjrZmxyeA/edit?tab=t.0
---

# GanoLoop: closing the Ganoderma loop on a 3D estate twin

## Executive summary

Ganoderma basal stem rot is the most destructive disease in Malaysian oil palm. MPOB data puts it on 13.7% of the 1.46 million hectares it surveyed, and the industry has quoted losses of about RM1.5 billion a year for over a decade. There is no cure: estates survive by finding infected palms, isolating or treating them, and replanting cleanly. Today that census is still largely paper and logbooks, and the drone detection that exists lives in research papers, not in estate workflows.

GanoLoop turns a drone image of an estate block into a 3D twin of that block, with every palm placed and coloured by health. It then drives the response: the estate manager issues work orders, a mandor's gang checks each flagged palm in the field, and every field check becomes a verified label that retrains the model. Detection alone is crowded academic ground. **The loop is what's new**: we found no product or paper that closes it.

For the ATOX × TAMAPUSC hackathon (5–6 Dec 2026), this is a go/no-go call for the team. The idea is strongest on Local Need (30% of the score) and has a real, measurable AI core. Its two open risks are building it in about 1.5 days and tying the 3D scene to the detections tightly enough to compete for the Hi3D award.

## Problem

**Who feels it:** the estate manager, who answers for yield per hectare, and the mandors whose gangs do the census and treatment work.

**What it costs:**
- About 13.7% of 1.46m ha surveyed is infected (199,644 ha), per MPOB data reported by Reuters and in an MPOB presentation from September 2025.
- An industry estimate says roughly 14% infection can cut fresh fruit bunch yield by 20–60% per hectare.
- MPOB calls Ganoderma a national economic concern and reports more than 20% infection in some mature plantings (Oct 2025).
- Losses of about RM1.5bn a year are widely quoted, but that figure dates from around 2012. Use it as context, not as a current measurement.

**How estates cope today:** manual censuses recorded on paper or in logbooks. Infected palms are sanitised at replanting or injected with hexaconazole. Controls are "only partly effective" (MPOB), so finding infected palms early enough to act matters.

**Evidence gap:** all of this is desk research. Nobody on the team has yet spoken to an estate manager or krani (estate clerk). [ASSUMPTION: estate managers would trust a drone-based census enough to issue work orders from it.]

## Solution

A web tool that runs one closed loop per survey cycle:

| # | Step | What the manager sees | Built as |
|---|---|---|---|
| 1 | Upload a drone image of a block | Image accepted | Real |
| 2 | AI census | Every crown detected, healthy or infected, with confidence | Real: detector trained on the public Mendeley UAV dataset, measured score reported |
| 3 | 3D block | Each crown becomes a palm modelled in Hi3D, infected in red, neighbours flagged at risk | Real |
| 4 | Action plan | Treatment per palm from a rule table, plus RM at risk for the block | Simple |
| 5 | Work order | Flagged palms assigned to a mandor's gang | Simple (mock gangs) |
| 6 | Field check | Gang records severity, or "not infected", on a phone | Simple |
| 7 | Re-survey | Block health trend over time | One view |
| 8 | Retrain | Field checks become verified labels and the model improves | Real: one demonstrated cycle |

Severity comes from the field check, not the AI: the public dataset only labels infected or not. The only treatments the rule table recommends are the ones with verified sources: sanitation at replanting and hexaconazole trunk injection.

## What makes it different

- **Versus doing nothing (paper census):** a whole block surveyed from one image, with every palm located, instead of walking rows.
- **Versus research detectors:** published drone models stop at a prediction. The closest system, the University of Tokyo's "Gano Stage" phone app, sends results to a map dashboard but issues no work orders, and lists retraining from corrected labels only as future work.
- **The advantage that survives "we already have something":** every field check becomes a verified label, so the model gets better on *this* estate each cycle. That directly fixes the public dataset's weakness, whose "healthy" labels were never lab-confirmed.

Confidence that no one already does this is **medium**: we searched papers and news but did not check vendor websites directly.

## Who it serves

- **Primary: the estate manager.** They decide which blocks to treat or replant, and they need to see where the disease is and whether last cycle's work held.
- **Secondary: the mandor and field gang.** They get a clear list of palms to check and treat, instead of walking every row.
- [ASSUMPTION: the first real user would be a mid-size private estate in Johor or Perak, both high-incidence states.]

## Success criteria

**For the hackathon (checkable on 6 Dec):**
- A detector trained on the public dataset, with its test score shown on screen. Literature with normal colour drone cameras reports about 69–74%, so that is the bar to meet or explain.
- An end-to-end demo from upload to retrain that runs live without a fallback.
- One loop cycle shown with real data: a palm's label changes after a field check and the block map updates.

**Stop signal:** if by Saturday 14:30 the detector isn't producing usable boxes on the test set, drop to the pre-computed detections and protect the loop demo. [ASSUMPTION: the cutoff time is a proposal for the team to agree.]

## Scope

**In the demo:** one estate block, one drone image, the 8 steps above, Malaysian figures with sources on the slides.

**Out of the demo, on the roadmap slide:** gang allocation for harvesting, lorry dispatch, weighbridge reconciliation, multi-block estates, hyperspectral cameras, and early-warning claims.

**Never claimed:** early detection, a replanting threshold, soil mounding or isolation trenches (none could be verified).

## The ask

**From each teammate:** a yes or no to commit 5–6 Dec to this idea, and one owner for each workstream:
- **Model:** train the detector on the dataset and report its score.
- **3D scene and Hi3D assets:** palm models, and building the scene from detections.
- **Workflow screens:** action plan, work orders, field check, trend.
- **Pitch and evidence:** slides, figures, and ideally one estate contact before 5 Dec.

**Still unknown:** whether it can be built in 1.5 days, the exact way the 3D scene is built from detections, and what a real estate manager thinks of it.

**Before committing:** register by 3 Dec, 12:00 noon. [ASSUMPTION: the team has registered or will.]

## Vision

If it works, GanoLoop becomes the system estates use to run their Ganoderma census: every survey makes the model better, and every block has a disease history. The same 3D twin then grows into the original idea: gangs, harvesting, lorries and the weighbridge on one estate map.
