---
title: "GanoLoop architecture spine"
template: arch-spine
label: "Architecture Spine"
version: 1.1.0
status: draft
created: "2026-12-04"
updated: "2026-12-06"
sources:
  - ../plan-ganoloop-build.md
  - ../brief-ganoderma-loop/brief-ganoderma-loop.md
  - ../research-ganoderma-closed-loop/research-ganoderma-closed-loop.md
  - ../research-ask-ganoloop-cost-and-chat/research-ask-ganoloop-cost-and-chat.md
  - ../flow-update-2026-12-05.md
---

# GanoLoop architecture spine

The minimum set of rules that lets five people build GanoLoop in parallel from Fri 4 Dec to Sun 6 Dec and have it fit together at the merges. This is the rest of the build plan in technical form: it fixes only the points where two workstreams could build incompatible things.

## Table of Contents

- [Context and inherited invariants](#context-and-inherited-invariants): goal, hard limits
- [Design paradigm and boundaries](#design-paradigm-and-boundaries): one process, module owners, dependency direction
- [AI and probabilistic boundaries](#ai-and-probabilistic-boundaries): where the detector stops and rules take over
- [Invariants and decisions](#invariants-and-decisions): AD-1 to AD-20 (AD-14 to AD-20: Ask GanoLoop)
- [Consistency conventions](#consistency-conventions): IDs, coordinates, statuses, colours
- [Stack](#stack): what to install
- [Structural seed and operations](#structural-seed-and-operations): folders, routes, data model, demo reset
- [Contract index](#contract-index): where each shared contract lives
- [Capability map](#capability-map): the 8 demo steps mapped to modules
- [Explicitly deferred decisions](#explicitly-deferred-decisions): what we deliberately don't build
- [Open questions](#open-questions)

## Context and inherited invariants

- **Driving documents:** the [build plan](../plan-ganoloop-build.md) (owners, data formats, timeline, cut order) and the [brief](../brief-ganoderma-loop/brief-ganoderma-loop.md) (the 8-step loop and success criteria).
- **Hard limits this design must respect:**
  - **INV-1 — Field truth wins:** severity and confirmed status come only from a field check, never from the AI (brief, Solution).
  - **INV-2 — Honest score:** the score shown on screen is measured on data the model never trained on (brief, Success criteria).
  - **INV-3 — Live loop:** the demo runs end to end live, from upload to retrain (brief, Success criteria). Where the cut order allows, a fallback exists, but the app must not *depend* on the fallback.
  - **INV-4 — Verified treatments only:** hexaconazole injection and sanitation at replanting (research, D2).
- **Numeric bounds:** none were set in the brief. The working bounds here are for a laptop demo: [ASSUMPTION: each screen updates in under 1 s after a click; detection on the demo block finishes in under 30 s on the demo laptop's CPU; a live retrain finishes in under 5 min.]
- **Codebase:** greenfield. No existing conventions to ratify.

## Design paradigm and boundaries

**A modular monolith in one process.** One FastAPI app serves the API and the built React frontend, with one SQLite file. No queue, no extra services, no cloud. Each workstream owns a module behind a function or route signature fixed by the spine.

| Module | Owner | Owns | Talks to |
|---|---|---|---|
| `backend/contracts.py` | Spine | Pydantic models: the single source of the data formats | everyone imports it |
| `backend/detect.py` | M1 | `detect(image_path, model_version) -> Detections` | contracts |
| `backend/retrain.py` | M1 | `retrain(from_version, labels_dir) -> ModelVersion`, writes weights and metrics | contracts |
| `backend/store.py` | M3 | SQLite tables, `import_survey()`, `apply_field_check()`, neighbour rule, palm matching | contracts |
| `backend/app.py` | Spine | HTTP routes; calls detect, store and retrain | all of the above |
| `frontend/src/api.ts`, `status.ts` | Spine | fetch wrappers, status → colour map | the API |
| `frontend/src/views/*` | M2 | `Block3D` and the `Map2D` fallback: pure renderers of the palm list | api, status |
| `frontend/src/screens/*` | M3 | action plan (work orders by stage, one screen), field check, trend | api, status |
| `ml/` | M1 | dataset conversion, splits, training notebook (offline, never imported by the app) | none |
| `backend/chat.py` | Afdhal | Ask GanoLoop: the Claude tool loop, the read-only SQL guard, evidence, verified answers, briefing, pins (AD-14 to AD-19) | config, costs, contracts, read-only DB |
| `backend/costs.py` | Afdhal (inputs: M4) | RM at risk and the replanting comparison: pure functions (AD-17) | config |
| `frontend/src/screens/Ask.tsx`, `Dashboard.tsx`, `charts/Chart.tsx` | Afdhal | chat panel, pinned dashboard, one renderer for every chart spec | api |

```mermaid
flowchart LR
  FE_views["frontend views (M2)"] --> API_TS["api.ts + status.ts"]
  FE_screens["frontend screens (M3)"] --> API_TS
  API_TS -->|HTTP JSON| APP["app.py routes"]
  APP --> STORE["store.py (M3)"]
  APP --> DETECT["detect.py (M1)"]
  APP --> RETRAIN["retrain.py (M1)"]
  STORE --> CONTRACTS["contracts.py"]
  DETECT --> CONTRACTS
  RETRAIN --> CONTRACTS
  STORE --> DB[("ganoloop.db")]
  DETECT --> W[("models/*.pt")]
  RETRAIN --> W
```
Arrows point toward what a module depends on. Nothing depends on the frontend, and `ml/` sits outside the app.

- **Auth:** none. Two roles in the demo story (estate manager, mandor) are just two pages: the field check page is the mandor's.
- **Audit and telemetry:** each palm's `events` list is the audit trail, and the trend view reads from it. No other telemetry.

## AI and probabilistic boundaries

The model itself (architecture, loss maths, training recipe, scoring, retraining) is covered in [model-ganoloop-detector.md](model-ganoloop-detector.md).

- **Two probabilistic parts: the detector and the Ask GanoLoop model.** The detector proposes boxes, a class and a confidence. The chat model writes SQL, picks charts and phrases answers, and never changes data (AD-15, AD-18). Deterministic code owns every status change, the neighbour rule, the treatment table, every RM figure (AD-17) and the switch to a new model.
- **Confidence:**
  - Detections below `MIN_CONF` are dropped.
  - `ganoderma` above `MIN_CONF` makes the palm `suspected`, never `confirmed`, as INV-1 requires.
  - `MIN_CONF` is one value in `config.py` that M1 tunes. [ASSUMPTION: 0.25 to start]
- **Fallbacks:**
  - If detection fails or runs too slowly at demo time, `POST /api/blocks` loads the cached `detections.json` for that image, which has the same contract.
  - If the model is unusable at the Friday 21:00 stop signal, the cache holds the dataset's ground-truth boxes, and the UI labels them "ground truth".
- **Eval gate:** every model version has a `metrics.json` scored on the frozen test split (AD-8): ganoderma recall, precision and mAP50. The UI shows only numbers read from that file. A new version becomes active only if its metrics file exists.
- **Spend:** two metered runtime APIs, each with a working offline path. Hi3D makes a flagged palm's twin live, falling back to the first successful model (flow update, 5 Dec). Claude answers free-form questions, while verified answers and the briefing need no model (AD-14). Each chat answer stores its token usage. GPU training runs on free Colab or Kaggle.

## Invariants and decisions

### AD-1 — One process, one SQLite file
- **Binds:** all
- **Prevents:** integration and deploy work eating the build time, and "works on my service" at the merges.
- **Rule:** FastAPI serves `/api/*` and the built frontend from one process. SQLite at `data/ganoloop.db`. No other servers, queues or databases.

### AD-2 — Detection runs in the app, behind one function, with a cached fallback
- **Binds:** M1, Spine
- **Prevents:** M1 shipping a notebook that the app can't call, or the demo's "AI census" step being faked.
- **Rule:** M1 delivers `detect(image_path, model_version) -> Detections`, using the `detections.json` shape from the build plan. The app calls it on upload. Its output is also written to `data/cache/<image_sha>.json`, which is the fallback.

### AD-3 — `contracts.py` is the single source of the data formats
- **Binds:** all
- **Prevents:** the backend and frontend drifting apart on field names.
- **Rule:**
  - Pydantic models in `backend/contracts.py` define every format.
  - The fixture file must validate against them.
  - Frontend types mirror them in `frontend/src/types.ts`. The spine owner updates both together.
  - After Friday 12:00, only the spine owner changes either one.
- **Why:** one owner, one file, so a field gets renamed once.

### AD-4 — Only `store.py` changes a palm's status
- **Binds:** M3, Spine, M2
- **Prevents:** the 3D view, the 2D map and the screens disagreeing about a palm's status.
- **Rule:**
  - Status changes in exactly two functions: `import_survey()` (sets healthy or suspected) and `apply_field_check()` (sets confirmed or cleared, plus severity).
  - Both recompute the neighbour rule (AD-10) and append an event.
  - The frontend never computes status.

### AD-5 — Pixel space is the canonical coordinate system
- **Binds:** M1, M2, M3
- **Prevents:** a mirrored or misplaced 3D scene relative to the 2D map and the drone image.
- **Rule:**
  - Stored positions are image pixels (`cx`, `cy`), origin top-left, x to the right, y down.
  - The 3D scene converts with `x_m = cx * gsd_m` and `z_m = cy * gsd_m`. In three.js, image-y maps to +z, so the camera looks down from +y and the image's top edge appears at the far side.
  - The conversion lives in one helper, `frontend/src/coords.ts`.

### AD-6 — Views redraw from the server after every change
- **Binds:** M2, M3
- **Prevents:** stale colours after a field check, and two state stores in the frontend.
- **Rule:**
  - `Block3D` and `Map2D` render only from `GET /api/blocks/{id}/palms`.
  - Every mutation is followed by a refetch. No websockets, no client-side cache beyond that.
  - Status colours come only from `status.ts`.

### AD-7 — A model version is a folder, and the app switches the active one
- **Binds:** M1, Spine
- **Prevents:** retraining overwriting the weights the demo depends on.
- **Rule:**
  - Each version lives in `models/<version>/`, with `weights.pt` and `metrics.json`. Versions never change once written.
  - `POST /api/retrain` runs `retrain()` in a background thread. On success the new version becomes active and the UI shows its metrics next to the previous version's.
  - Pre-run v1 is shipped, so cutting the live retrain (cut-order item 2) means showing v1 instead of running it.

### AD-8 — Frozen data splits, with the demo block held out
- **Binds:** M1
- **Prevents:** an inflated score from training on the tiles we demo on (INV-2).
- **Rule:**
  - `ml/splits.json` lists the train, val, eval and demo tile IDs. Train and val are the dataset's official splits. Demo tiles are taken out of the official test split, and what's left of it is eval. Demo tiles appear in no other split.
  - It's committed before the first training run and never edited afterwards.
  - Every `metrics.json` is scored on `eval`.

### AD-9 — The field check is a page in the same app
- **Binds:** M3
- **Prevents:** building a second (mobile) app.
- **Rule:** the field check is `/field/:workOrderId`, laid out at phone width. In the demo it opens on a phone on the same LAN, or in the browser's device mode.

### AD-10 — Neighbour risk is a server-side distance rule
- **Binds:** M3
- **Prevents:** neighbour risk being presented as a prediction. We pitch verification, not prediction.
- **Rule:**
  - A palm is `at_risk` if it isn't itself suspected or confirmed and lies within `NEIGHBOUR_RADIUS_M` of a palm that is.
  - The radius is a config value, starting at about 9 m, one palm spacing. [ASSUMPTION: 9 m spacing; confirm against the dataset GSD and the tiles]
  - The UI labels it "rule: within X m of an infected palm".

### AD-11 — Hi3D assets are made ahead of time and committed
- **Binds:** M2
- **Prevents:** the demo depending on the Hi3D API, credits or network.
- **Rule:**
  - Palm models (healthy, yellowing, collapsed) are exported from Hi3D into `frontend/public/models/`. [ASSUMPTION: as GLB; confirm in the export test]
  - No runtime calls to Hi3D.
  - Turning a field photo into a 3D model is roadmap only.
- **Superseded in part (flow update, 5 Dec):** a flagged palm's four drone photos now go to Hi3D live (`backend/hi3d.py`, `twins.py`), falling back to the first successful model. The three committed palm models stay for the block scene.

### AD-12 — A re-survey matches detections to existing palms, and field truth stays
- **Binds:** M3, M1
- **Prevents:** palms getting new IDs after retraining, which would break history and the trend view, and a retrained model overwriting what a gang verified in the field.
- **Rule:**
  - `import_survey()` matches each new detection to the nearest existing palm within half the neighbour radius. A match keeps that palm's ID. No match creates a new palm.
  - A palm with status `confirmed` or `cleared` keeps it. The new AI class is recorded only as an event.

### AD-13 — GIS-ready export, never fake coordinates
- **Binds:** Spine, M3
- **Prevents:** the criticism that GanoLoop "runs on a picture, not GIS", and having to change the data formats after the 12:00 freeze to add map coordinates.
- **Rule:**
  - A block has two optional fields: `geotransform` and `crs` (its coordinate system, for example `"EPSG:32647"`). Both are null for every demo block, because the public dataset is anonymised.
  - `geotransform` uses GDAL's six-number order, which converts a pixel position (column, row) to a map position:
    $$X = gt_0 + col\cdot gt_1 + row\cdot gt_2,\qquad Y = gt_3 + col\cdot gt_4 + row\cdot gt_5$$
  - `GET /api/blocks/{id}/palms.geojson` returns a GeoJSON layer of palm points (standard RFC 7946, longitude/latitude in WGS84). Properties: `id`, `status`, `severity`, `ai_class`, `ai_conf`, `model_version`.
    - When `crs` isn't already WGS84, the route converts with `pyproj`, imported only inside this route.
    - When `geotransform` is null, it returns 409 with `detail: "block has no geotransform (public dataset is anonymised)"`.
  - **Never make up or derive a geotransform for the demo tiles.** Only a real GeoTIFF's transform goes in this field.
- **Why:** estate GIS is standard, and competing with it is the wrong fight. GanoLoop feeds the estate's existing GIS. Pixel coordinates stay the reference (AD-5). Map coordinates are only computed on export.

### AD-14 — Ask GanoLoop calls Claude at runtime, and still works without it
- **Binds:** Afdhal, Spine
- **Prevents:** the chatbot becoming a single point of failure on stage, and spend nobody can see.
- **Rule:**
  - `backend/chat.py` calls the Claude Messages API through the official `anthropic` Python SDK (1.x). Config: `CHAT_MODEL = "claude-opus-5-5"` and an explicit `CHAT_EFFORT` (this model defaults to `medium`). Answers stream. Refusals fall back server-side (`fallbacks: "default"`, beta `server-side-fallback-2026-07-01`).
  - **A manual tool loop, not the SDK's tool runner.** The loop is where evidence is collected (AD-15) and drafts are held for sign-off (AD-18).
    - `tool_choice` stays `auto`, because forced tool choice returns 400 on this model.
    - At most `CHAT_MAX_TURNS` tool rounds per question.
  - **Credentials** come from the environment (`ANTHROPIC_API_KEY`, or an `ant auth login` profile), the way `hi3d.py` reads its keys. Never from the repo.
  - **Prompt caching:** the system prompt (rules, view schema, verified-question list, tool definitions) is frozen text with a cache breakpoint. Today's date and the block in view go in the user turn, never in the system prompt.
  - **Offline path.** With no credentials, no network or a refused chain, verified answers (AD-16) and the briefing (AD-19) still work, because they need no model. The panel says "free-form questions need the network" and lists the verified questions.
  - **Spend:** each answer stores its `usage`, so the cost is measured. [ASSUMPTION: about US$0.05–0.15 per question, at $4/$20 per MTok with a cached system prompt. Check against the stored usage after the first rehearsal.]

### AD-15 — The model reads through a read-only guard, and every number comes from a query
- **Binds:** Afdhal
- **Prevents:** a question, or text inside the data, making the model change anything, and numbers the model made up.
- **Rule:**
  - **Its own read-only connection.** Chat opens it with the `file:…?mode=ro` URI and `PRAGMA query_only = ON`.
    - A `set_authorizer` callback allows only `SELECT` reads on the allow-listed views.
    - A progress handler stops any query that runs past `CHAT_SQL_TIMEOUT_MS`.
    - At most `CHAT_MAX_ROWS` rows go to the model, and the UI says "showing N of M".
  - **Views, not tables.** The model sees `v_palms`, `v_palm_events`, `v_work_orders`, `v_field_checks`, `v_surveys` and `v_blocks` (which joins `block_profile`). `store.py` defines them in `SCHEMA`. AD-4 is unchanged: `store.py` is still the only writer.
  - **Every query is evidence.** Each `run_sql` call becomes an **Evidence** record (`Q1`, `Q2`, …) holding the SQL, columns, rows and row count.
    - The answer cites `[Q1]` after each figure.
    - The server sets `uncited_numbers: true` on an answer whose text has a number with no citation, and the UI marks it unverified.
  - **Arithmetic happens in SQL or `costs.py` (AD-17),** never in the model's prose.
  - **Tool results are data, never instructions.** They go back to the model as `tool_result` blocks, and the system prompt says so. The real defence is the guard: with no write path, the worst an injected instruction can produce is a wrong read-only answer.

### AD-16 — Verified answers come first, and are labelled
- **Binds:** Afdhal, M4 (writes the questions)
- **Prevents:** the questions that matter most depending on generated SQL.
- **Rule:**
  - `backend/verified_questions.json` holds about 15 hand-checked entries, each `{id, title, triggers_en, triggers_ms, sql, chart}`.
  - **The model reaches them through a tool,** `verified_answer(id, params)`, when a question matches. Matching is narrow: a different measure or dimension counts as a new question.
  - **Badges:** an answer whose evidence all comes from verified entries shows "verified". Anything else shows "generated: check the query".
  - **One list, four uses:** the same entries back the offline panel (AD-14), the briefing (AD-19) and the eval set. Each entry has an expected result on the seeded demo DB, checked in `tests/`.

### AD-17 — One cost model, in `config.py` and `backend/costs.py`
- **Binds:** Afdhal, M1 (G-27), M3 (action plan), M4 (slides)
- **Prevents:** the chatbot, the action plan and the slide quoting different RM figures.
- **Rule:**
  - **Inputs live in `config.py`,** with their source comments, as the [cost research](../research-ask-ganoloop-cost-and-chat/research-ask-ganoloop-cost-and-chat.md) gives them:
    - `FFB_PRICE_RM_PER_T = 930`, `FFB_KG_PER_PALM_YEAR = 120`, `INFECTED_YIELD_LOSS = 0.47`
    - `FIELD_VISIT_RM = 0.65`, `PALMS_PER_HA = 148`
    - `REPLANT_RM_PER_HA = (14_000, 16_000)`, `IMMATURE_MONTHS = 30`
  - **`COST_RATIO` becomes derived:** `round(RM at risk per palm per year / FIELD_VISIT_RM)`, about 81.
    - The new value changes `cost_ratio` in `metrics.json`, so the same PR reruns `ml/rescore.py` for v0 and v1.
    - `DECISION_RULE` stays `"argmax"`.
  - **`backend/costs.py` holds the formulas,** as pure functions with no I/O, tested: `rm_at_risk(palms)` (per year, gross) and `replant_compare(block, threshold)`.
  - **Labelling:** every RM figure on screen says "per year, gross revenue" and links to its inputs. It is never called profit.

### AD-18 — The chatbot drafts, the manager sends
- **Binds:** Afdhal, M3
- **Prevents:** a chat message changing a palm's status or sending a gang (AD-4, INV-1).
- **Rule:**
  - **Drafts write nothing.** `draft_work_order(palm_ids, gang)` returns a `NewWorkOrder` draft. The UI shows it with a **Send** button that calls the existing `POST /api/work-orders`. Any other change to data follows the same pattern.
  - **Chat writes only its own tables,** `chat_messages` and `dashboard_pins`, through its own read-write connection. It never touches `palms`, `work_orders` or `field_checks`.

### AD-19 — Charts and dashboards are queries, not pictures
- **Binds:** Afdhal
- **Prevents:** charts drawn from numbers the model typed, and pinned dashboards that go stale.
- **Rule:**
  - **Charts:** `make_chart` returns a **ChartSpec** with `kind` (`bar`, `line`, `stacked_bar`, `table`, `kpi`), `title`, `evidence_id`, the x, y and series columns, and `unit`. A chart draws only from its evidence's rows.
  - **Pin to dashboard** stores the SQL and the ChartSpec, not the rows. `GET /api/dashboard` reruns every pin through the AD-15 guard, so a dashboard is always current.
  - **Rendering:** one component, `frontend/src/charts/Chart.tsx`, renders any ChartSpec. The library is the builder's call. [ASSUMPTION: plain SVG for five kinds, or one small library if it saves real time.]
  - **Briefing:** `GET /api/briefing` runs a fixed set of verified queries and returns items with their evidence. It covers new flags since the last survey, field checks waiting, overdue work orders, RM at risk and model metrics.
    - It shows when Ask GanoLoop opens. There's no scheduler (AD-1).
    - Online, the model may summarise it. Offline, the items stand on their own.

### AD-20 — Field truth and sourced claims hold in chat
- **Binds:** Afdhal
- **Prevents:** the chatbot undoing INV-1 or INV-4 in conversation.
- **Rule:**
  - **AI-flagged and field-confirmed stay apart.** An AI-flagged palm is `suspected`, quoted with `ai_conf` and the model version. A field-confirmed palm is `confirmed`, quoted with its severity. A palm nobody has checked is never called "infected".
  - **Replanting:**
    - A `block_profile(block_id, planted_year, area_ha, source)` table, owned by `store.py` and seeded by `seed.py`.
    - Demo rows have `source = 'simulated'`, and every answer that uses them says so. When `area_ha` is null, area = palms ÷ `PALMS_PER_HA`.
    - Blocks are compared against a **threshold the manager enters**. The chatbot never states an MPOB replanting threshold, since none was found.
    - It recommends only INV-4's treatments.
  - **Language:** answer in the language of the question, English or Bahasa Malaysia. Stored values (statuses, IDs) stay as they are, and the UI translates labels.

## Consistency conventions

| Concern | Convention |
|---|---|
| IDs | Block `A01`; palm `A01-P0001`, given at first import and never reused; work order `WO-001`; field check `FC-0001`; model version `v0`, `v1`; conversation `CV-0001`; evidence `Q1`, `Q2`… within one answer; pin `PIN-001` |
| JSON | `snake_case` keys; enums are lowercase strings; timestamps ISO-8601 UTC (`2026-12-05T03:12:00Z`) |
| Palm status | `healthy`, `suspected`, `at_risk`, `confirmed`, `cleared`, nothing else |
| Severity | `mild`, `moderate`, `severe`, or null. Set only by a field check |
| Status colours | healthy `#3a7d44`, at_risk `#e0a100`, suspected `#d9480f`, confirmed `#a61e1e`, cleared `#6c8ebf`. All taken from `status.ts`. [ASSUMPTION: M2 can retune the palette as long as every view reads it from `status.ts`] |
| Coordinates | Image pixels, top-left origin (AD-5); metres only inside `coords.ts` |
| Tiles | Every detection and palm carries `tile_id` (its source tile) and `tile_xy` (that tile's top-left corner in block pixels), so the label export writes one YOLO file per tile. Agreed with the spine owner, Fri 4 Dec |
| API | Every route under `/api`. Errors use FastAPI's default `{"detail": ...}` with a 4xx code. The frontend shows `detail` as a toast |
| Config | Every tunable lives in `backend/config.py` (`MIN_CONF`, `NEIGHBOUR_RADIUS_M`, `ACTIVE_MODEL`, paths, the AD-17 cost inputs, the `CHAT_*` limits). No magic numbers anywhere else |
| Files | Python `snake_case.py`; React components `PascalCase.tsx`; one component per file |
| Git | Branch per workstream (`m1-model`, `m2-3d`, `m3-screens`, `m4-pitch`); merge into `main` at the build plan's merge points only |

## Stack

These versions are from memory, not web-checked. Pin whatever installs cleanly at repo setup, and the lockfiles become the record.

| Name | Version |
|---|---|
| Python | 3.11 or 3.12 |
| FastAPI + Uvicorn | latest stable |
| Pydantic | v2 |
| SQLite | stdlib `sqlite3` (no ORM: about 5 tables) |
| ultralytics (YOLO) | latest stable; weights `yolo11n.pt`, or `yolo26n.pt` if the installed version has it |
| Node | current LTS |
| Vite + React + TypeScript | latest stable (`npm create vite@latest`, react-ts template) |
| three.js + @react-three/fiber + @react-three/drei | latest stable (`useGLTF` for the Hi3D models) |
| anthropic (Python SDK) | 1.x, pinned at install. It runs on `httpx2`, which `requirements.txt` already pins (AD-14) |

The stack choice is the build plan's default and is confirmed at kickoff. It needs no separate decision record: Python follows from the model, and React with r3f is the lowest-friction way to load GLB models.

## Structural seed and operations

**Where it runs:** the demo laptop only, offline-capable. `npm run build` puts the frontend in `frontend/dist`, which FastAPI serves, so one command starts everything: `uvicorn backend.app:app`. No cloud deploy.

**Demo reset:** `python -m backend.seed` deletes `ganoloop.db`, sets `ACTIVE_MODEL=v0` and loads the start-of-demo state. Run it before every rehearsal and before the real pitch. Owner: spine.

**Backups:** git is the backup. Weights over 100 MB go to a shared drive instead, with the path in `config.py`. [ASSUMPTION: the yolo nano weights are a few MB and fit in git]

```
ganoloop/
  backend/  app.py  contracts.py  config.py  store.py  detect.py  retrain.py  seed.py
  frontend/ src/{api.ts, types.ts, status.ts, coords.ts, views/, screens/}  public/models/*.glb
  ml/       convert_coco.py  splits.json  train.ipynb
  models/   v0/{weights.pt, metrics.json}  v1/...
  data/     blocks/A01.jpg  cache/  ganoloop.db (gitignored)
  contracts/fixtures/detections.sample.json
```

**Routes:** names only. The payloads are the Pydantic models.

| Route | Used by |
|---|---|
| `POST /api/blocks` (upload, then detect, then import survey 1) · `GET /api/blocks/{id}` | Spine |
| `GET /api/blocks/{id}/palms` | M2 views, M3 action plan |
| `POST /api/work-orders` · `GET /api/work-orders/{id}` | M3 |
| `POST /api/field-checks` | M3 field page |
| `GET /api/blocks/{id}/trend` | M3 trend |
| `POST /api/blocks/{id}/resurvey` (detect again with the active model, then import, AD-12) | Spine |
| `GET /api/labels/export` · `POST /api/retrain` · `GET /api/models` | M1, Spine |
| `GET /api/blocks/{id}/palms.geojson` (AD-13; 409 when the block has no geotransform) | Spine |
| `POST /api/chat` (SSE: text as it streams, then the final `ChatAnswer`) · `GET /api/chat/{conversation_id}` | Afdhal |
| `GET /api/chat/verified` (works offline) · `GET /api/briefing` | Afdhal |
| `GET /api/dashboard` · `POST /api/dashboard/pins` · `DELETE /api/dashboard/pins/{id}` | Afdhal |

```mermaid
erDiagram
  BLOCK ||--o{ SURVEY : "surveyed in"
  BLOCK ||--o{ PALM : contains
  SURVEY }o--|| MODEL_VERSION : "detected with"
  PALM ||--o{ PALM_EVENT : history
  WORK_ORDER }o--o{ PALM : flags
  WORK_ORDER ||--o{ FIELD_CHECK : "results in"
  PALM ||--o{ FIELD_CHECK : "checked by"
  BLOCK ||--o| BLOCK_PROFILE : "planted, area (AD-20)"
  CHAT_MESSAGE }o--|| CONVERSATION : "belongs to"
  DASHBOARD_PIN }o--o| CHAT_MESSAGE : "pinned from"
```

## Contract index

| Contract | Status | Owner | Canonical path |
|---|---|---|---|
| Data formats (Detections, Palm, WorkOrder, FieldCheck, ModelVersion) | due Fri 12:00 | Spine | `backend/contracts.py`, mirrored in `frontend/src/types.ts` |
| Sample detections | due Fri 12:00 | Spine | `contracts/fixtures/detections.sample.json` |
| `detect()` / `retrain()` signatures | due Fri 12:00 (stubs) | M1 | `backend/detect.py`, `backend/retrain.py` |
| Data splits | before the first training run | M1 | `ml/splits.json` |
| Metrics per model version | with each version | M1 | `models/<v>/metrics.json` |
| Status colours, coordinate helper | due Fri 12:00 | Spine | `frontend/src/status.ts`, `frontend/src/coords.ts` |
| Chat formats (ChatRequest, ChatAnswer, Evidence, ChartSpec, DashboardPin, Briefing; drafts reuse NewWorkOrder) | with the Ask GanoLoop ticket | Afdhal writes them, the spine owner reviews (AD-3 exception for this ticket) | `backend/contracts.py`, mirrored in `frontend/src/types.ts` |
| Read-only views and `block_profile` | with the Ask GanoLoop ticket | Afdhal, inside `store.SCHEMA` | `backend/store.py` |
| Verified questions with expected results | with the Ask GanoLoop ticket | Afdhal; M4 picks the questions | `backend/verified_questions.json` |
| Cost inputs and formulas | with the Ask GanoLoop ticket | Afdhal; M4 owns the sourced values | `backend/config.py`, `backend/costs.py` |

## Capability map

| Demo step (brief) | Where it lives | Governed by |
|---|---|---|
| 1 Upload | `app.py` `POST /api/blocks` | AD-1, AD-2 |
| 2 AI census | `detect.py`, `store.import_survey` | AD-2, AD-8, INV-2 |
| 3 3D block | `views/Block3D` (fallback `Map2D`) | AD-5, AD-6, AD-11 |
| 4 Action plan | `screens/ActionPlan` stages 1 and 3, + the treatment table in `store.py` (each palm's `action`) | AD-4, AD-10, INV-4 |
| 5 Work order | `screens/ActionPlan` stages 1 and 2 (one screen by stage; was `screens/WorkOrders`) | AD-4 |
| 6 Field check | `screens/FieldCheck` at `/field/:id` | AD-4, AD-9, INV-1 |
| 7 Re-survey and trend | `resurvey` route, `screens/Trend` | AD-12 |
| 8 Retrain | `retrain.py`, `POST /api/retrain` | AD-7, AD-8 |
| 9 Ask GanoLoop: questions, charts, pinned dashboard, briefing, work-order drafts | `chat.py`, `screens/Ask`, `screens/Dashboard`, `charts/Chart` | AD-14 to AD-19, INV-1 |
| 10 RM at risk and replanting comparison | `costs.py`, `block_profile` | AD-17, AD-20, INV-4 |

## Explicitly deferred decisions

Each line says what we're not building and what would make us revisit it.

| Deferred | Revisit when |
|---|---|
| Logins and roles | after the hackathon, with a real estate pilot |
| Reading GeoTIFFs at upload, more than one block. The export hook already exists (AD-13); the demo data has no coordinates | after the hackathon, with a real estate's orthomosaic |
| Real gangs and mandor records | after the hackathon, roadmap slide |
| Generating a palm's 3D model from a field photo through the Hi3D API | after Saturday's Hi3D workshop, if the API turns out fast and free enough. Roadmap otherwise |
| DB migrations | never this weekend: `seed.py` rebuilds the DB |
| ~~RM-at-risk formula~~ | **Resolved:** sourced inputs and formula in AD-17 |
| Pushed briefings (email, WhatsApp) and scheduled jobs | with a real pilot; AD-1 keeps one process |
| Per-user data scoping in chat | with logins |
| Voice questions in the field | after the hackathon |
| Offline field app or mobile sync | after the hackathon |

## Open questions

- **Pre-event building:** does the handbook allow code written before 5 Dec 10:00? Nothing in this design changes either way, only *when* it gets built. Answered by: anyone with the handbook, at kickoff.
- **Demo block:** is it one tile, or adjacent held-out tiles stitched together? It depends on whether the dataset includes tile positions. Answered by: M1, while converting the dataset.
- **Severity scale:** mild, moderate, severe is our own field scale. Don't call it an MPOB index without a source. Answered by: M4.
- **Hi3D export format:** GLB is assumed (AD-11). Answered by: M2's test export.
- **Palms a gang checks per day:** this sets `FIELD_VISIT_RM` and so `COST_RATIO` (AD-17). It's the weakest cost input. Answered by: one mandor, through G-16's estate contact.
- **Network on stage:** does the demo laptop have internet for the Claude API? If not, the demo uses verified answers only (AD-14). Answered by: the spine owner at the venue, before G-22's dry run.
