---
idea: "Ganoderma closed loop on a 3D oil palm estate twin (ATOX x TAMAPUSC Malaysia AI Hackathon 2026, Hi3D track)"
goal: "Test whether it holds up so teammates can decide go/no-go"
status: hardened
---

## Locked

- User: estate manager (mandor and field gang act on the output).
- Core pain: Ganoderma basal stem rot. 13.7% of 1.46m ha surveyed infected (MPOB data, 2025); ~RM1.5bn/yr loss (old, reused headline; use as context).
- Demo is end to end, not detection alone. Flow: (1) upload drone image -> (2) AI census of every crown, healthy/infected -> (3) 3D block, infected palms red, neighbours at risk -> (4) action plan + RM at risk -> (5) work order to a mandor's gang -> (6) field check on phone records severity / not infected -> (7) re-survey trend -> (8) field checks become verified labels that retrain the model.
- The innovation is the loop (step 8), not the detector. No commercial or published full loop found; closest is Gano Stage (GIS dashboard, retraining only future work).
- Severity comes from the mandor's field check, not the AI; a rule table maps severity to action. Only verified treatments: sanitation at replanting, hexaconazole trunk injection.
- Build depth: steps 1-3 real (model on public Mendeley UAV dataset, report measured score); steps 4-6 working but simple (rule table, mock gangs); step 7 one summary view; step 8 shown as one real relabel/retrain cycle, not a slide.
- Gangs, harvesting, lorry dispatch and weighbridge are the roadmap slide, not the demo.

## Rejected

- Labour shortage / gang allocation as the core: biggest number, but the AI would be a heuristic on synthetic data.
- FFB theft/leakage reconciliation as the core: weakest, oldest, regional evidence; FGV Prodata and Quarto already do weighbridge traceability.
- Pitching "early warning": RGB drones only see visible canopy symptoms; a pathologist on the panel would take it apart.

## Weak points

- Evidence is desk research only; no estate manager or krani has been spoken to.
- RGB UAV detection in literature ~69-74% test accuracy; light infections hard to separate; dataset "healthy" labels not lab-confirmed.
- "No full loop exists" is medium confidence: vendor sites were not crawled.
- Soil mounding, isolation trenches and a replant threshold are unverified: keep them off slides.
- How the 3D scene is tied to detections is not decided; proposed: every detected crown becomes a Hi3D palm at its pixel position. Without that link the Hi3D award case is weak.
- Buildability in ~1.5 days (5 Dec 10:00 to 6 Dec 12:00, no overnight) is untested: model training, 3D scene and workflow screens all compete for the same hours.
