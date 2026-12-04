---
title: "GanoLoop build tickets (DRAFT, for review)"
status: draft
created: "2026-12-04"
sources:
  - plan-ganoloop-build.md
  - arch-spine-ganoloop/arch-spine-ganoloop.md
  - arch-spine-ganoloop/model-ganoloop-detector.md
target_store: GitHub Issues (once approved)
---

# GanoLoop build tickets (draft)

> **Published 2026-12-04 to [GitHub Issues](https://github.com/United-Larper/gano-loop/issues). GitHub is now the source of truth, so edit tickets there, not here.** Ticket G-nn is issue #(nn+1), and the claim rules are pinned as issue #1.

26 tickets, listed in build order. **None is assigned.** Each one has the status `ready` and gets claimed by whoever picks it up. The workstream label shows where a ticket belongs, not who must do it.

## How claiming works

1. **Only claim a ticket whose "blocked by" tickets are all closed.**
2. **To claim:** assign yourself on GitHub (`gh issue edit <n> --add-assignee @me`) and swap the label `ready` for `in-progress`.
3. **One in-progress ticket per person.** Close it, then claim the next.
4. **If you're stuck for more than 30 minutes:** comment what's blocking you, unassign yourself, and set the label back to `ready`.
5. **Close a ticket only when every "done when" box is ticked.** Closing means it's done, not that it was attempted.
6. **Due times are merge points.** A ticket that will miss its due time gets a comment before then, not after.

**Proposed exception:** **G-02 Repo skeleton + data formats** blocks almost every other ticket. The lead dev claims it at kickoff instead of leaving it open.

## Board at a glance

| ID | Ticket | Label | Due | Blocked by |
|---|---|---|---|---|
| G-01 | Kickoff decisions recorded | m4-pitch | Fri 10:45 | none |
| G-02 | Repo skeleton + data formats + fixture **(lead claims)** | spine | Fri 12:00 | G-01 |
| G-03 | Dataset converted, splits frozen | m1-model | Fri 13:00 | none |
| G-04 | Hi3D palm models exported | m2-3d | Fri 14:00 | none |
| G-05 | Slides skeleton | m4-pitch | Fri 13:00 | none |
| G-06 | Palm store, import, neighbour rule | m3-screens | Fri 14:00 | G-02 |
| G-07 | 2D map view (fallback) | m2-3d | Fri 14:00 | G-02 |
| G-08 | Work orders | m3-screens | Fri 14:00 | G-06 |
| G-09 | Train v0 and score it | m1-model | Fri 15:00 | G-03 |
| G-10 | 90-second demo script | m4-pitch | Fri 18:00 | G-05 |
| G-11 | Field check page | m3-screens | Fri 18:00 | G-08 |
| G-12 | Action plan screen | m3-screens | Fri 18:00 | G-06 |
| G-13 | `detect()` + demo block detections | m1-model | Fri 18:00 | G-02, G-09 |
| G-14 | Upload → detect → import, and demo reset | spine | Fri 18:00 | G-06, G-13 |
| G-15 | 3D block scene | m2-3d | Fri 18:00 | G-04, G-07 |
| G-16 | Evidence pack and estate contact | m4-pitch | Fri 18:00 | G-05 |
| G-17 | Re-survey matching + trend | m3-screens | Fri 21:00 | G-11, G-14 |
| G-18 | Label export | m3-screens | Fri 21:00 | G-11 |
| G-19 | `retrain()` + pre-run v1 | m1-model | Fri 21:00 | G-09 |
| G-20 | Retrain button + model swap | spine | Fri 21:00 | G-18, G-19 |
| G-21 | Merge 3: full loop on the demo laptop | spine | Fri 21:00 | G-12, G-15, G-17, G-20 |
| G-22 | Saturday dry run passes | spine | Sat 12:00 | G-21 |
| G-23 | Hi3D workshop submission | m2-3d | Sat 15:00 | G-15 |
| G-24 | Backup demo video | m4-pitch | Sat 16:00 | G-10, G-22 |
| G-25 | Submission sent | spine | Sun 11:30 | G-22, G-24 |
| G-26 | GIS export (GeoJSON) route | spine | Sat 12:00 | G-06 |
| G-27 | Cost-aware ganoderma decision per crown | m1-model | Sat, before G-22 | G-19 |

Tickets per workstream: spine 7, m1 5, m2 4, m3 6, m4 5. These are only the label counts. Anyone can claim any ticket.

## Tickets

### G-01 · Kickoff decisions recorded
- **Label:** m4-pitch · **Due:** Fri 10:45 · **Blocked by:** none · **Needs a person:** yes
- **Outcome:** the team agrees the open calls, and they're written down where everyone can see them.
- **Done when:**
  - [ ] Handbook checked: is code written before 5 Dec 10:00 allowed? The answer is quoted in this ticket.
  - [ ] Stack confirmed, or the spine's default changed.
  - [ ] Severity scale agreed (default: mild, moderate, severe, our own field scale).
  - [ ] The answers are posted as a comment on this ticket.
- **If building before the event isn't allowed:** every Friday app ticket moves to Saturday. Re-plan before anyone writes app code.
- **Source:** plan §6; spine, Open questions

### G-02 · Repo skeleton + data formats + fixture **(proposed: lead claims at kickoff)**
- **Label:** spine · **Due:** Fri 12:00 · **Blocked by:** G-01
- **Outcome:** everyone can build against the same data formats and the same sample data from 12:00.
- **Done when:**
  - [ ] The repo has the spine's directory layout. `uvicorn backend.app:app` starts and serves a placeholder page.
  - [ ] `backend/contracts.py` defines Detections, Palm, WorkOrder, FieldCheck and ModelVersion (AD-3), with the status and severity values exactly as in the spine's conventions table.
  - [ ] Block has optional `geotransform` (GDAL six-number order) and `crs`, both null in the fixture (AD-13).
  - [ ] `frontend/src/types.ts` mirrors them.
  - [ ] `contracts/fixtures/detections.sample.json` has about 30 palms, a few of them ganoderma, and validates against `contracts.py`.
  - [ ] `frontend/src/status.ts` holds the status colours and `coords.ts` the pixel-to-metre helper (AD-5).
  - [ ] `backend/config.py` holds `MIN_CONF`, `NEIGHBOUR_RADIUS_M`, `ACTIVE_MODEL` and paths.
  - [ ] Stubs for `detect()` and `retrain()` with their final signatures.
  - [ ] Workstream branches created.
- **Assumption:** Detections and Palm carry the source **tile ID and tile offset**, because G-18's label export writes one file per tile. The spine doesn't say this yet. Confirm with the spine owner before freezing.
- **Source:** spine AD-3, AD-5, Consistency conventions, Structural seed, Contract index

### G-03 · Dataset converted, splits frozen
- **Label:** m1-model · **Due:** Fri 13:00 · **Blocked by:** none
- **Outcome:** training data ready, with the demo tiles kept out of everything we train or score on.
- **Done when:**
  - [ ] Mendeley v2 (DOI 10.17632/s23jvbpnr3.2) downloaded and converted from COCO to YOLO format, with 2 classes.
  - [ ] `ml/splits.json` committed: official train and val; about 9–12 **demo** tiles taken from the official test split, all containing ganoderma; **eval** is the rest of test.
  - [ ] The data card was checked for tile positions, and this ticket says whether the demo block can be stitched.
  - [ ] Crown size in pixels and crown spacing measured on 5 tiles and posted here. They set `NEIGHBOUR_RADIUS_M`.
- **Source:** model doc §2, §5.1, §9; spine AD-8

### G-04 · Hi3D palm models exported
- **Label:** m2-3d · **Due:** Fri 14:00 · **Blocked by:** none · **Needs a person:** yes (Hi3D account)
- **Outcome:** three palm models from Hi3D, committed to the repo, and the demo never calls Hi3D.
- **Done when:**
  - [ ] Hi3D account registered (credits come per account).
  - [ ] Healthy, yellowing and collapsed palm models generated from reference photos.
  - [ ] Exported into `frontend/public/models/`. The export format is confirmed in this ticket (GLB is assumed).
- **Source:** plan §3 M2; spine AD-11

### G-05 · Slides skeleton
- **Label:** m4-pitch · **Due:** Fri 13:00 · **Blocked by:** none
- **Outcome:** the story comes first, so the build serves it.
- **Done when:**
  - [ ] Shared deck with 6 slides in order: incidence (13.7% of 1.46m ha, MPOB 2025); loss (about RM1.5bn a year, as context only); demo; measured score; one loop cycle; roadmap (gangs, harvest, lorries, weighbridge).
  - [ ] Pitch line in place: "verification over prediction". No slide claims early detection.
- **Source:** plan §3 M4; research, Recommendations 2

### G-06 · Palm store, import, neighbour rule
- **Label:** m3-screens · **Due:** Fri 14:00 · **Blocked by:** G-02
- **Outcome:** importing detections creates palms with lasting IDs and the correct starting status.
- **Done when:**
  - [ ] SQLite tables follow `contracts.py`. `import_survey()` loads the fixture and gives IDs `A01-P0001`… that are never reused.
  - [ ] Starting status: `ganoderma` above `MIN_CONF` becomes `suspected`, everything else `healthy`.
  - [ ] `at_risk` is set by the distance rule (`NEIGHBOUR_RADIUS_M`) and recomputed on every status change.
  - [ ] Every change appends to the palm's event list.
  - [ ] `GET /api/blocks/{id}/palms` returns the list.
  - [ ] Status changes happen only in `store.py`.
- **Source:** spine AD-1, AD-4, AD-10; model doc §8

### G-07 · 2D map view (fallback)
- **Label:** m2-3d · **Due:** Fri 14:00 · **Blocked by:** G-02
- **Outcome:** a working block view that protects the demo if 3D gets cut.
- **Done when:**
  - [ ] Coloured dots drawn on the drone image at the palms' pixel positions. Colours come only from `status.ts`.
  - [ ] Clicking a dot selects the palm and shows its ID, status and AI confidence.
  - [ ] The view reloads from the API after any change, with no stored state of its own (AD-6).
- **Source:** plan §3 M2; spine AD-5, AD-6

### G-08 · Work orders
- **Label:** m3-screens · **Due:** Fri 14:00 · **Blocked by:** G-06
- **Outcome:** the manager can send flagged palms to a gang.
- **Done when:**
  - [ ] `POST /api/work-orders` and `GET /api/work-orders/{id}` work. IDs follow `WO-001`.
  - [ ] The screen lists suspected and at-risk palms. The manager picks some and assigns a mock gang ("Gang A (Mandor Ali)", "Gang B").
  - [ ] Each palm on the order gets a `work_order` event.
- **Source:** brief step 5; plan §2; spine routes

### G-09 · Train v0 and score it
- **Label:** m1-model · **Due:** Fri 15:00 · **Blocked by:** G-03
- **Outcome:** a fine-tuned detector with an honest score.
- **Done when:**
  - [ ] `yolo26n.pt` fine-tuned with the recipe in model doc §5.2. Uses `yolo11n.pt` if YOLO26 doesn't load, and says so here.
  - [ ] `models/v0/weights.pt` and `metrics.json` exist. Metrics are on **eval** only: ganoderma recall, precision, AP50, and mAP50.
  - [ ] `MIN_CONF` chosen on val for ganoderma recall of at least 0.80, and written to `config.py`.
  - [ ] The numbers are posted here for M4.
  - [ ] If ganoderma recall on val is below about 0.6: oversample the tiles with ganoderma and retrain once.
- **Source:** model doc §5.2, §6; spine AD-7, AD-8

### G-10 · 90-second demo script
- **Label:** m4-pitch · **Due:** Fri 18:00 · **Blocked by:** G-05
- **Outcome:** a click-by-click path that every screen has to serve.
- **Done when:**
  - [ ] The script runs upload → census → 3D block → action plan → work order → field check on a phone → map updates → re-survey and trend → retrain, with v0 and v1 side by side.
  - [ ] Each step names what's on screen and the line said over it.
  - [ ] States out loud that the field checks are simulated from the dataset's labels.
  - [ ] Shared with every workstream.
- **Source:** plan §3 M4; brief, Solution table

### G-11 · Field check page
- **Label:** m3-screens · **Due:** Fri 18:00 · **Blocked by:** G-08
- **Outcome:** a gang's answer in the field changes the palm's status, and the map shows it.
- **Done when:**
  - [ ] `/field/:workOrderId` is usable at phone width. Each palm takes `infected` or `not_infected`, and infected takes a severity.
  - [ ] `POST /api/field-checks` calls `apply_field_check()`: infected becomes `confirmed` with its severity, not infected becomes `cleared`. The neighbour rule is recomputed and an event added.
  - [ ] Severity can be set only here, never from the AI (INV-1).
- **Source:** brief step 6; spine AD-4, AD-9, INV-1

### G-12 · Action plan screen
- **Label:** m3-screens · **Due:** Fri 18:00 · **Blocked by:** G-06
- **Outcome:** each flagged palm shows what to do about it, using verified treatments only.
- **Done when:**
  - [ ] Treatment table: infected mild or moderate → hexaconazole trunk injection; infected severe → mark for sanitation at replanting; not infected → clear, keep in the next survey.
  - [ ] No other treatment appears anywhere (INV-4).
  - [ ] RM at risk is shown **only** if G-16 supplies sourced inputs. Otherwise it's left out (cut-order item 4).
- **Source:** plan §2; spine INV-4; research D2

### G-13 · `detect()` + demo block detections
- **Label:** m1-model · **Due:** Fri 18:00 · **Blocked by:** G-02, G-09
- **Outcome:** the app can run the real model on the demo block.
- **Done when:**
  - [ ] `detect(image_path, model_version)` returns data that validates against `contracts.py`.
  - [ ] Class names mapped to the app's: `ganoderma_affected_palm` → `ganoderma`, `survey_negative_normal_palm` → `healthy`.
  - [ ] Every result is also written to `data/cache/<image_sha>.json` as a fallback.
  - [ ] The demo block runs in under 30 s on the demo laptop's CPU. The measured time is posted here.
  - [ ] Same head and NMS settings everywhere (model doc §5.3).
- **Source:** spine AD-2; model doc §5.3

### G-14 · Upload → detect → import, and demo reset
- **Label:** spine · **Due:** Fri 18:00 · **Blocked by:** G-06, G-13
- **Outcome:** brief steps 1 and 2 run for real, and the demo can be reset in one command.
- **Done when:**
  - [ ] `POST /api/blocks` saves the image, calls `detect()` (falling back to the cache), then `import_survey()`, which records survey 1.
  - [ ] `python -m backend.seed` deletes the DB, sets `ACTIVE_MODEL=v0` and loads the start-of-demo state.
  - [ ] The frontend build is served by FastAPI, so one command starts everything.
- **Source:** spine AD-1, AD-2, Structural seed

### G-15 · 3D block scene
- **Label:** m2-3d · **Due:** Fri 18:00 · **Blocked by:** G-04, G-07
- **Outcome:** each detected crown is a Hi3D palm in 3D, coloured by status.
- **Done when:**
  - [ ] One model per palm, placed with `coords.ts` (pixels × gsd_m, image-y to +z). The scene isn't mirrored against the 2D map.
  - [ ] Model variant or tint follows status, using colours from `status.ts`.
  - [ ] Clicking selects a palm, the same way as in the 2D map.
  - [ ] The scene updates after a field check with no page reload.
- **Source:** brief step 3; spine AD-5, AD-6, AD-11

### G-16 · Evidence pack and estate contact
- **Label:** m4-pitch · **Due:** Fri 18:00 (contact attempt: by Sat 10:00) · **Blocked by:** G-05
- **Outcome:** every number on a slide has a source, and we try to get a real estate voice.
- **Done when:**
  - [ ] Citations on the slides: MPOB incidence, the loss figure (marked as old), and the Mendeley dataset (CC BY 4.0 attribution).
  - [ ] Data provenance line: "trained on a public Indonesian UAV dataset; the loop is how it adapts to a Malaysian estate".
  - [ ] The literature's 69–74% shown as *accuracy*, next to our recall and precision, not compared with them.
  - [ ] RM-at-risk inputs (yield per palm, FFB price) sourced and posted, or this ticket says "drop it".
  - [ ] At least one attempt to reach an estate manager or krani, and the result noted.
  - [ ] Novelty line, worded exactly: "Of the systems we checked, including HSS GDT and Dr. Ganoderma, none states that it retrains from field-verified results or issues work orders from detections." Never "no product exists" (research addendum, 2026-12-04).
  - [ ] Competitor Q&A answer written and rehearsed, without attacking anyone: "They focus on earlier detection from richer sensors. We focus on what happens after detection: work orders, field verification, and a model that learns from it."
  - [ ] GIS line on the roadmap slide: "GanoLoop feeds your estate GIS: every palm's verified status exports as a standard layer". The two-sentence Q&A answer is written ("public data is anonymised, so no coordinates; a real GeoTIFF gives every palm GPS through its transform"). If G-26 is cut, change "exports" to "is designed to export".
- **Source:** plan §3 M4; research D2, Recommendations 5; model doc §6

### G-17 · Re-survey matching + trend
- **Label:** m3-screens · **Due:** Fri 21:00 · **Blocked by:** G-11, G-14
- **Outcome:** surveying again keeps palm IDs and field truth, and the trend shows the change.
- **Done when:**
  - [ ] `POST /api/blocks/{id}/resurvey` detects with the active model. Each new detection matches the nearest existing palm within half the neighbour radius, greedily. Unmatched detections become new palms.
  - [ ] Confirmed and cleared palms keep their status. The new AI class is only logged as an event.
  - [ ] `GET /api/blocks/{id}/trend` and the trend screen show status counts for each survey.
- **Source:** brief step 7; spine AD-12; model doc §8

### G-18 · Label export
- **Label:** m3-screens · **Due:** Fri 21:00 · **Blocked by:** G-11
- **Outcome:** field checks become training labels.
- **Done when:**
  - [ ] `GET /api/labels/export` writes one YOLO label file per demo tile that has at least one field check.
  - [ ] Every crown in such a tile has a line: the field result decides its class; an unchecked palm keeps its AI class if at or above `MIN_CONF`.
  - [ ] Boxes are normalised to the tile (÷640).
- **Source:** model doc §7.1

### G-19 · `retrain()` + pre-run v1
- **Label:** m1-model · **Due:** Fri 21:00 · **Blocked by:** G-09
- **Outcome:** one retraining cycle exists and can be repeated.
- **Done when:**
  - [ ] `retrain(from_version, labels_dir)` fine-tunes from v0 on the original train set plus the exported tiles (listed 3×), 10–15 epochs, lr0 0.001.
  - [ ] It writes `models/v1/` with `weights.pt` and `metrics.json`, scored on the **same eval tiles**. Version folders are never changed once written.
  - [ ] v1 is pre-run using simulated field labels. Its run time is posted here.
  - [ ] v0 and v1 metrics posted, whatever they are.
- **Source:** spine AD-7; model doc §7

### G-20 · Retrain button + model swap
- **Label:** spine · **Due:** Fri 21:00 · **Blocked by:** G-18, G-19
- **Outcome:** brief step 8 runs from the app.
- **Done when:**
  - [ ] `POST /api/retrain` exports the labels, runs `retrain()` in a background thread, and makes the new version active only if its `metrics.json` exists.
  - [ ] `GET /api/models` lists the versions and their metrics. The UI shows v0 and v1 side by side.
  - [ ] Showing the pre-run v1 is a one-switch fallback (cut-order item 2).
- **Source:** spine AD-7; plan §5

### G-21 · Merge 3: full loop on the demo laptop
- **Label:** spine · **Due:** Fri 21:00 · **Blocked by:** G-12, G-15, G-17, G-20 · **Needs a person:** yes
- **Outcome:** the whole loop runs once, live, from a fresh reset.
- **Done when:**
  - [ ] After `seed`, G-10's script runs from start to finish on the demo laptop, with the field check on a phone.
  - [ ] Every break is filed as a new ticket, or cut following plan §5.
  - [ ] Model stop signal applied: if v0's boxes are unusable, the loop runs on ground-truth boxes, labelled as ground truth, with the honest score on the slide.
- **Source:** plan §4 (21:00 merge and stop signal), §5

### G-22 · Saturday dry run passes
- **Label:** spine · **Due:** Sat 12:00 · **Blocked by:** G-21 · **Needs a person:** yes
- **Outcome:** a timed full run on site, ready for mentors.
- **Done when:**
  - [ ] The full script runs within the pitch slot, at the venue, on venue Wi-Fi or offline.
  - [ ] At 14:30, anything not working end to end gets cut following plan §5, and the cuts are listed here.
- **Source:** plan §4 Saturday

### G-23 · Hi3D workshop submission
- **Label:** m2-3d · **Due:** Sat 15:00 · **Blocked by:** G-15 · **Needs a person:** yes
- **Outcome:** a second shot at the Hi3D award.
- **Done when:**
  - [ ] Attended the Hi3D Creator Workshop (13:00–15:00).
  - [ ] Demo submitted at portfolio.attrax.ai/hi3d, with confirmation posted here.
- **Source:** plan §4 Saturday; earlier Hi3D strategy

### G-24 · Backup demo video
- **Label:** m4-pitch · **Due:** Sat 16:00 · **Blocked by:** G-10, G-22
- **Outcome:** the pitch survives a live failure.
- **Done when:**
  - [ ] A screen recording of the full script, after a fresh `seed`, stored offline on the pitch laptop and in the shared drive.
- **Source:** plan §3 M4, §4

### G-25 · Submission sent
- **Label:** spine · **Due:** Sun 11:30 (deadline 12:00) · **Blocked by:** G-22, G-24 · **Needs a person:** yes
- **Outcome:** demo and slides submitted before the deadline.
- **Done when:**
  - [ ] Code frozen at Sun 10:00. After that, only fixes for bugs that block the demo.
  - [ ] Demo and PPT submitted, with confirmation posted here.
- **Source:** plan §4 Sunday

### G-26 · GIS export (GeoJSON) route
- **Label:** spine · **Due:** Sat 12:00 · **Blocked by:** G-06
- **Outcome:** a palm layer any estate GIS can load, as soon as a block has real coordinates.
- **Done when:**
  - [ ] `GET /api/blocks/{id}/palms.geojson` returns a standard GeoJSON layer of palm points, longitude/latitude in WGS84. Properties: `id`, `status`, `severity`, `ai_class`, `ai_conf`, `model_version`.
  - [ ] Converts with `pyproj` when the block's `crs` isn't already WGS84. `pyproj` is imported only inside this route.
  - [ ] A block with no `geotransform` gets 409 with `detail: "block has no geotransform (public dataset is anonymised)"`.
  - [ ] One test uses a **made-up** transform (in the test only, never in seed or demo data) and checks one palm against hand-calculated longitude/latitude.
  - [ ] Demo data has no geotransform: checked in `seed.py`.
- **Cut order:** goes before the 3D view (plan §5). If cut, G-16's slide line changes to "designed to export".
- **Source:** spine AD-13

### G-27 · Cost-aware ganoderma decision per crown
- **Label:** m1-model · **Due:** Sat, before the G-22 dry run · **Blocked by:** G-19 · **Issue:** #39 (PRs used issue numbers #28–#38, so this isn't #28)
- **Outcome:** each crown's class comes from its own ganoderma score against a threshold chosen on val from the cost of a missed palm versus a wasted visit, behind `config.DECISION_RULE` with today's rule (`"argmax"`) as the fallback.
- **Done when:** see #39. In short: confirm the two class boxes per crown first; one decision path shared by `detect()` and the scorer; the store no longer re-checks `MIN_CONF`; T fitted per version into `metrics.json`; sensitivity for r = 2, 5, 10 and 20 posted; `"argmax"` reproduces PR #38 exactly; `"cost"` goes live only after one demo-loop run.
- **Source:** model doc §9

## Notes

- **Decision (2026-12-04, Sofia's pick, needs your OK):** tickets are cut **per workstream**, but each one ends in an outcome someone can check, not a layer like "the endpoint" or "the screen". The usual method would be 1–3 large end-to-end stories, but five people claiming work in parallel against fixed merge points need smaller tickets with one owner each.
- **Open question (spine owner):** palms need a tile ID and offset for G-18 (see the G-02 assumption). Settle it before 12:00.
- **Open question (G-01):** if building before the event isn't allowed, every Friday due time is wrong, and the board gets re-planned at kickoff.
- **Decision (2026-12-04, user):** GIS-ready export added before the 12:00 data-format freeze (spine AD-13, ticket G-26). The optional proof on a real geo-referenced drone image stays off the board.
- **Decision (2026-12-05, user):** G-27 added after the app-level check in G-19. The cost-aware rule replaces "the higher score wins" only once it has run through the demo loop; until then the demo stays on argmax. Open questions on #39: the cost ratio r (M4) and the fully-checked-tile export rule (G-18's owner).
- **Left off the board:** pitch rehearsals (Saturday evening, everyone) are a calendar slot, not a ticket.
