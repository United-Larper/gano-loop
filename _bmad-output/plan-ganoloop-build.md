---
title: "GanoLoop build plan: Fri 4 Dec to Sun 6 Dec"
status: draft, to be confirmed at the Friday kickoff
created: "2026-12-04"
sources:
  - brief-ganoderma-loop/brief-ganoderma-loop.md
  - research-ganoderma-closed-loop/research-ganoderma-closed-loop.md
---

# GanoLoop build plan

**Read with:** the [architecture spine](arch-spine-ganoloop/arch-spine-ganoloop.md), which sets the module owners, the rules that keep the workstreams compatible (AD-1 to AD-12) and the routes, and the [detector design](arch-spine-ganoloop/model-ganoloop-detector.md), which covers the model, its maths, training and retraining. If this plan and either document disagree on a technical point, the spine wins.

**Goal for Sunday noon:** one block, one drone image, the full loop running live. That means detect, then 3D block, then work order, then field check, then the label changes and the map updates, then retrain. Plus slides that lead with Malaysian incidence and our measured model score.

**Rules for the whole build**
- Build against the shared data formats (section 2), not against each other's code. Nobody waits for another workstream: use the fixture file until the real data lands.
- The core loop beats everything else. When time runs short, cut in the order in section 5.
- Make no claim we can't show. We pitch *verification over prediction*: the AI maps visibly infected palms, the field check confirms them, and the model learns from that. We never claim early detection.

## 1. Owners

| Stream | Owns | Owner |
|---|---|---|
| **Spine** (lead dev) | Repo, the data formats, the app's main flow, integration, demo machine | _you_ |
| **M1 Model** | Detector training, score, detections for the demo block, retrain script | ___ |
| **M2 3D** | Hi3D palm models, 3D block scene built from detections | ___ |
| **M3 Screens + store** | Palm data store, action plan, work orders, field check, trend | ___ |
| **M4 Pitch + evidence** | Slides, sources, 90-second demo script, backup video | ___ |

**Who owns the data formats:** the spine owns them and M3 implements the store. One owner means one place to change a field. Any change after Friday 12:00 goes through the spine owner.

## 2. Data formats (frozen Friday 12:00)

The spine owner commits these to `contracts/` with one fixture file (`contracts/fixtures/detections.sample.json`, about 30 fake palms, a few infected). M2 and M3 build against the fixture from 12:00.

**`detections.json`**: M1 writes it, the spine imports it.
```json
{
  "block_id": "A01",
  "image": "blocks/A01.jpg",
  "image_size": [1920, 1920],
  "gsd_m": 0.0408,
  "model_version": "v0",
  "geotransform": null,
  "crs": null,
  "detections": [
    { "det_id": "d0001", "bbox": [x1, y1, x2, y2], "cx": 512.0, "cy": 300.5,
      "class": "ganoderma", "conf": 0.81,
      "tile_id": "A01_r0c0", "tile_xy": [0, 0] }
  ]
}
```
`class` is `healthy` or `ganoderma`. Coordinates are image pixels. `tile_id` is the source tile and `tile_xy` its top-left corner in block pixels, so the label export can write one file per tile. `geotransform` and `crs` are null unless the image is a real GeoTIFF (spine AD-13).

**Palm**: one per detected crown, kept across cycles.
```
palm: id, block_id, cx, cy, bbox, tile_id, tile_xy,
      ai_class, ai_conf, model_version,
      status: healthy | suspected | at_risk | confirmed | cleared,
      severity: null | mild | moderate | severe,      (from the field check only, never the AI)
      events: [ {at, type: detected|flagged|work_order|field_check|retrained, detail} ]
```
- `suspected` means the AI said ganoderma.
- `at_risk` means a neighbour within the radius is suspected or confirmed. It's a **rule, not a prediction**. The radius is a setting: one palm spacing, about 9 m, which is about 220 px at 0.0408 m/px.
- `confirmed` and `cleared` come only from a field check.

**Work order**: `id, block_id, palm_ids[], gang, status: open | done, created_at`. Gangs are mock: "Gang A (Mandor Ali)", "Gang B".

**Field check**: `id, palm_id, work_order_id, result: infected | not_infected, severity, checked_by, checked_at`.

**Action plan rule table.** Use only the treatments we can verify:
| Field result | Action |
|---|---|
| infected, mild or moderate | Hexaconazole trunk injection |
| infected, severe | Mark for sanitation at replanting |
| not infected | Clear and keep in the next survey |
| none yet: `suspected` (AI) or `at_risk` (neighbour rule) | Send for a field check (add to a work order). No treatment until the field result is in |

**Label export for retraining:** every field-checked palm becomes one YOLO label (its bbox, with the class taken from the field result). M3 exports and M1 consumes.

## 3. Workstreams: what "done" means

**M1 Model**
- Download the Mendeley dataset (DOI 10.17632/s23jvbpnr3.2) and convert COCO to YOLO format.
- **Hold out the demo block's tiles first.** They must never appear in training or validation.
- Fine-tune a pretrained **`yolo26n`** (fall back to `yolo11n` if the installed ultralytics lacks it) with 2 classes on a Colab or Kaggle GPU. Don't train from scratch. The recipe is in the detector design, section 5.
- Report on the test split: **ganoderma-class recall and precision**, plus mAP50. Positives are about 8% of crowns, so overall mAP flatters the model. The 69–74% in the literature is *accuracy*, a different metric. Present our number next to it, don't claim they're equal.
- Run on the demo block and write `detections.json` (model v0).
- **Retrain script:** takes v0 weights and the exported field-check labels, runs a short fine-tune, saves v1, and re-scores the same held-out set. Pre-run it once so a v0→v1 result already exists.
- **Done:** a score table, `detections.json` for the demo block, v0 and v1 weights, and a retrain command that runs in a few minutes.

**M2 3D**
- Hi3D account registered (credits are allocated per account). Generate 3 palm models from reference photos: healthy, yellowing, collapsed. Export to GLB, or whatever format the test export allows.
- The scene places one model per palm at (cx, cy) scaled by gsd_m and colours it by status. Clicking a palm selects it. The view re-renders when status changes.
- **Fallback, built first:** a 2D view with dots on the drone image, using the same colours and the same click. It costs an hour and protects the demo.
- **Done:** the 3D block loads from `detections.json` and updates after a field check.

**M3 Screens + store**
- Store: SQLite, following the section 2 formats. Import `detections.json` into palms, then apply the neighbour rule.
- Screens:
  - **Action plan:** flagged palms, rule-table action and RM at risk.
  - **Work order:** pick palms, assign a gang.
  - **Field check:** phone-width layout with infected or not infected and a severity.
  - **Trend:** block health across cycles.
- Label export endpoint for M1's retrain script.
- **Done:** a field check on one palm changes its status, the map colour and the trend.

**M4 Pitch + evidence**
- **Slides skeleton by Friday 13:00**, so the build serves the story:
  1. Incidence (13.7% of 1.46m ha, MPOB 2025)
  2. Loss (about RM1.5bn a year, an old headline, used as context)
  3. Demo
  4. Measured score
  5. One loop cycle
  6. Roadmap (gangs, harvest, lorries, weighbridge)
- Data provenance line: *trained on a public Indonesian UAV dataset (Mendeley, cited); the loop is how it adapts to a Malaysian estate*.
- Source the RM-at-risk inputs (yield per palm, FFB price) or drop that number.
- Try for one estate manager or krani contact before Saturday.
- 90-second demo script. Record a backup video Saturday 16:00 at the latest.
- **Done:** a deck where every figure has a source, plus the script and the video.

**Spine (you)**
- Repo, formats and fixture by 12:00.
- The app's main flow: upload or select the block, import detections, the store, the 3D or 2D view, the screens, and a retrain button that calls M1's script and swaps in v1.
- Run each merge point. Own the demo laptop setup.

## 4. Timeline

**Friday 4 Dec (remote, today)**
| Time | What | Who |
|---|---|---|
| 10:00–10:45 | Kickoff: confirm owners, stack, formats; confirm pre-event building is allowed (see section 6) | All |
| by 11:00 | Hi3D accounts registered; dataset downloading | M2, M1 |
| by 12:00 | Data formats and fixture committed; repo skeleton runs | Spine |
| by 13:00 | Slides skeleton shared | M4 |
| **14:00 merge 1** | Fixture flows end to end: store, 2D view, work-order screen | Spine, M2, M3 |
| by 15:00 | v0 trained, first score | M1 |
| **18:00 merge 2** | Real `detections.json` in; Hi3D palms in the 3D scene | All |
| **21:00 merge 3** | Full loop once, including retrain (pre-run v1 is fine) | All |
| 21:00 | **Model stop signal:** if v0 boxes are unusable, keep the honest score on the slide and run the loop demo on the dataset's ground-truth boxes, saying so | Spine, M1 |

**Saturday 5 Dec (on site 10:00, no overnight)**
| Time | What | Who |
|---|---|---|
| 10:00–12:00 | Fix only what merge 3 broke. First full dry run by 12:00 | All |
| 13:00–15:00 | Hi3D Creator Workshop; submit to portfolio.attrax.ai/hi3d | M2 (+1) |
| **14:30 stop signal** | Anything not working end to end gets cut, following section 5 | Spine |
| by 16:00 | Backup demo video recorded | M4 |
| evening | Three timed pitch rehearsals. No new features | All |

**Sunday 6 Dec**
| Time | What |
|---|---|
| **10:00** | **Hard freeze.** Bug fixes only if they block the demo |
| 10:00–11:30 | Final rehearsal; package the demo and slides |
| by 11:30 | Submit (deadline 12:00 noon) |

## 5. Cut order (first to go → last)

0. **GIS export route** (spine AD-13): the slide line becomes "designed to export".
1. **3D view**: fall back to the 2D map, which has the same click and the same colours. This also loses the Hi3D award case.
2. **Live retrain**: show the pre-run v0→v1 result instead.
3. **Trend view.**
4. **RM at risk.**
5. **Never cut:** detect → work order → field check → status change on the map. That *is* the product.

## 6. Open decisions for the kickoff

- **Owners** for M1–M4.
- **Stack.** The default if no one objects: Python FastAPI, SQLite and ultralytics on the backend (the model is Python already), and React (Vite) with three.js via react-three-fiber on the frontend.
- **Pre-event building.** Does the handbook allow code written before 5 Dec 10:00? If not, today becomes spikes and assets only (dataset, trained weights, Hi3D models, formats, slides) and the app build moves to Saturday. Check before anyone writes app code.
- **Severity scale.** The working default is mild, moderate, severe, our own field scale. Don't call it an MPOB index unless we find a source.
- **Demo block.** Use adjacent held-out tiles stitched together if the dataset gives tile positions, otherwise one tile.
- **Simulated field checks.** In the demo, the field-check answers come from the dataset's own labels, standing in for a mandor's visit. Say so in the pitch.
