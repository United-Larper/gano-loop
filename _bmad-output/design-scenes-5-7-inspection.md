---
title: "Scenes 5-7: drone inspection and Hi3D digital twin"
owner: Afdhal
status: approved for build (5 Dec, "just do it")
created: "2026-12-05"
sources:
  - flow-update-2026-12-05.md
  - arch-spine-ganoloop/arch-spine-ganoloop.md
  - https://docs.hi3d.ai/en/api/getting-started/quickstart
---

# Scenes 5-7: drone inspection and Hi3D digital twin

## Intent

The demo is an interactive walkthrough (team split: Aqil scenes 1-2 engine and drone flight, Adam 3-4
satellite scan and risk assessment, Afdhal 5-7). Scenes 5-7 start when the user clicks a flagged palm and
end with a 3D twin of that palm, built live by Hi3D from four drone photos. In a real deployment a physical
drone flies the same route; in the demo the drone is simulated in the web app.

```
5  click a flagged palm  -> drone (drone.glb) flies a curved path to it, camera follows (~4 s)
6  drone circles the palm, stops front/right/back/left -> shutter flash, photo drops into a 4-slot strip,
   symptom labels appear on each photo ("visual sign, confirm in field check")
7  photos go to Hi3D via the backend -> progress -> the twin GLB replaces the generic palm at that spot
   -> zoom tour (crown, fronds, trunk base) -> "Create work order" opens the existing action plan
```

## Goals, non-goals, anti-goals

- **Goal:** scenes 5-7 work end to end in the browser, with a live Hi3D call and a fallback that never
  leaves the stage empty.
- **Hard rule (user):** everything that works today keeps working. Estate viewer (orbit, settings, regenerate),
  action plan, work orders, field check page, detect, retrain. Backend `pytest` and frontend `npm run build`
  pass before and after.
- **Missing pieces get built (user):** where Aqil's or Adam's part doesn't exist yet, build the thinnest
  version behind the interface below, so theirs can replace it.
- **Non-goals:** satellite view, plantation picker, scanner animation (scenes 1-4). Real drone control.
  Changing palm status from the drone check.
- **Anti-goals:** symptom labels must never set severity or confirm infection (INV-1: field truth wins).
  The Hi3D key never reaches the browser. A failed Hi3D call never shows an error screen in the demo.

## Constraints

- Hi3D API (docs.hi3d.ai): base `https://api.hitem3d.ai`.
  - Token: `POST /open-api/v1/auth/token`, HTTP Basic (access key : secret key) -> `data.accessToken`.
  - Submit: `POST /open-api/v1/submit-task`, multipart, `Authorization: Bearer <token>`. Fields:
    `request_type=3`, `model=hi3dv3.0`, `resolution=2048quality`, `format=2` (GLB), `multi_images` repeated
    once per file in front, back, left, right order, `multi_images_bit=1111`. Optional `face` (100000-5000000).
  - Poll: `GET /open-api/v1/query-task?task_id=...`; `data.state` is created | queueing | processing |
    success | failed. On success `data.url` is the GLB, valid for one hour: download it, never hand it to the browser.
  - Always check the body's `code == 200`, not just HTTP status. Never resubmit on a client timeout; re-query the task.
  - Cost about 45 credits (~$0.90) per model. Generation time is not documented.
- Keys come from env `HI3D_ACCESS_KEY` and `HI3D_SECRET_KEY`. Not set on this machine yet: the app must
  fall back cleanly without them.
- The team will supply the real four photos per palm later. Until then the frontend uses snapshots of the 3D
  scene for the photo strip, and the backend has no photos, so it falls back.
- `EstateScene` renders with `frameloop="demand"`: anything animated must call `invalidate()` each frame.

## Approaches

1. **Chosen: backend proxies Hi3D, frontend runs a scene state machine inside the existing `EstateScene`.**
   Keeps the key server-side, reuses the estate, palms and drone already on main, and keeps the existing
   screens untouched.
2. Frontend calls Hi3D directly: rejected, it exposes the secret key and the one-hour URLs.
3. Pre-render the whole sequence as a video: rejected, the user wants the Hi3D call live.

## Interfaces (the contract the three builders share)

### Backend (owner: Codex, branch `afdhal/twin-api`)

- `backend/hi3d.py`: a small client. `get_token()`, `submit(views: dict[str, Path]) -> task_id`,
  `query(task_id) -> dict`, `download(url, dest: Path)`. Raises `Hi3DError` with a readable message. Uses
  whatever HTTP client is already installed (check `requirements.txt`; don't add a new one if one fits).
  Never logs keys or tokens. `python -m backend.hi3d <photo_dir>` runs one live generation for a manual test.
- `backend/config.py`: `HI3D_BASE_URL`, `HI3D_MODEL = "hi3dv3.0"`, `HI3D_RESOLUTION = "2048quality"`,
  `HI3D_FACE = 300000` (browser-friendly), `HI3D_POLL_S = 5`, `HI3D_TIMEOUT_S = 600`,
  `INSPECTION_DIR = DATA_DIR / "inspection"`, `TWINS_DIR = DATA_DIR / "twins"`. Keys read from env, never stored.
- Photos: `data/inspection/<palm_id>/{front,back,left,right}.{jpg,jpeg,png,webp}`, else `data/inspection/default/`.
- `backend/contracts.py` + mirror in `frontend/src/types.ts` (append, don't reorder):
  ```
  TwinState = "generating" | "ready" | "fallback"
  TwinSource = "live" | "cached" | "bundled"
  NewTwinJob { palm_id: str }
  TwinJob { id: str ("TW-0001"), palm_id: str, state: TwinState, source: TwinSource | None,
            model_url: str | None, detail: str | None, started_at: AwareDatetime }
  ```
- Routes (above the static mount in `app.py`):
  - `POST /api/twins` body `NewTwinJob` -> 202 `TwinJob`. Starts generation in a background thread and
    returns at once with `state="generating"`. No keys or no photos -> returns `state="fallback"` immediately.
  - `GET /api/twins/{id}` -> `TwinJob` (404 unknown id).
  - `GET /api/twins/{id}/model.glb` -> the downloaded GLB for a `live` job.
  - `GET /api/twins/fallback.glb` -> the cached first success.
- Fallback order when live fails or times out: (1) cached first success `data/twins/first-success.glb`
  (written once, by the first live job that succeeds) with `source="cached"`, `model_url="/api/twins/fallback.glb"`;
  (2) bundled `source="bundled"`, `model_url="/models/wilted.glb"`. `detail` says why in one plain sentence.
- Jobs live in memory (a dict guarded by a lock); losing them on restart is fine for the demo.
- `frontend/src/api.ts` (append): `createTwin(palmId)` and `getTwin(id)`.
- Tests in `tests/test_twins.py` mock the Hi3D client: no live calls. Cover submit form fields and order, the
  `code != 200` path, the fallback order, first-success caching, missing keys, missing photos.

### Overlay UI (owner: OpenCode, branch `afdhal/inspection-ui`)

New files only, in `frontend/src/inspection/`. Pure React DOM components, driven entirely by props, no fetches
except the manifest, no three.js.

- `symptoms.ts`:
  ```ts
  export type View = 'front' | 'right' | 'back' | 'left'
  export const VIEWS: View[] = ['front', 'right', 'back', 'left']   // capture order around the palm
  export type SymptomLabel = { text: string; x: number; y: number }   // x, y in 0..1 on the photo
  export type Shot = { view: View; imageUrl: string | null; labels: SymptomLabel[] }
  export const DEFAULT_LABELS: Record<View, SymptomLabel[]>  // Ganoderma visual signs: yellowing fronds,
       // skirt of collapsed fronds, several unopened spear leaves, bracket fungus at the trunk base
  export async function loadManifest(palmId: string): Promise<Record<View, { imageUrl: string | null; labels: SymptomLabel[] }>>
       // reads /inspection/manifest.json ({ default: {...}, "<palmId>": {...} }); missing file or entry -> DEFAULT_LABELS, imageUrl null
  ```
  Also add `frontend/public/inspection/manifest.json` with a `default` entry (labels only, `imageUrl: null`).
- `CaptureStrip.tsx`: props `{ shots: Shot[]; active: View | null; flash: boolean }`. Bottom-of-screen strip with
  four slots in `VIEWS` order; empty slot shows the view name; filled slot shows the image with its labels as
  small pins plus text; the active slot is highlighted. `flash` shows a brief full-screen white shutter flash.
  Each label carries a small "Visual sign · confirm in field check" line once per strip (INV-1).
- `TwinPanel.tsx`: props `{ job: { state: 'generating' | 'ready' | 'fallback'; source: 'live' | 'cached' | 'bundled' | null; detail: string | null } | null;
  elapsedS: number; onWorkOrder(): void; onClose(): void }`. Shows "Building 3D twin with Hi3D… 0:42" while
  generating, "3D twin ready (Hi3D, live)" when ready, and for fallback a calm line like "Showing the last
  model that worked" with `detail` in small text. Buttons: "Create work order", "Back to estate".
- `inspection.css`: styles for both, imported by the components. Match the look of `src/index.css`.
  Respect `prefers-reduced-motion` (no flash animation, just a quick fade).
- Must pass `npm run build` and `npm run lint` in `frontend/`.

### 3D scenes and integration (owner: Claude, branch `afdhal/inspection-scenes`)

- `inspection/flagged.ts`: until Adam's scene 4 exists, picks a few deterministic palms near the estate centre
  as flagged: `FlaggedPalm { id: string; index: number; risk: number }`. Adam's output replaces it.
- `inspection/InspectionLayer.tsx` inside the `Canvas`: red markers on flagged palms, click handling, the
  state machine idle -> flying -> capturing(4 views) -> building -> touring, the drone flight, canvas
  snapshots as photos, the twin GLB at the palm, the zoom tour. Pauses `EstateOrbit`'s auto-orbit and user
  orbit while a sequence runs, restores both after.
- `EstateScene.tsx`: minimal change: render the layer inside the Canvas and the overlay outside it. Nothing
  else in the estate changes.
- "Create work order" leads to the existing action plan panel.

## Left to the builders

Animation timing, easing, exact camera paths, label wording beyond the four signs, copy and styling details.

## As built (5 Dec)

Built by three agents: Codex (backend), OpenCode (overlay UI), Claude (3D scenes, integration, review).
Verified: backend `pytest` 85 passed, 1 skipped (main: 80 passed; the 4 new twin tests plus a skip that
needs a frontend build); `npm run build` and `npm run lint` clean; a headless Chromium run clicked a flagged
palm and went through flight, four photos, build (fallback), tour, and "Create work order" with no page errors.

**To run the live Hi3D call:**
1. Put the keys in the backend's environment: `HI3D_ACCESS_KEY` and `HI3D_SECRET_KEY` (platform.hi3d.ai console).
2. Put four photos at `data/inspection/<palm_id>/front.jpg`, `back.jpg`, `left.jpg`, `right.jpg`
   (or `data/inspection/default/`, used for every palm without its own folder: the simplest for the demo).
   Palm ids are `A01-Pnnnn` from the palm's index in the estate. Formats: jpg, jpeg, png, webp, 20 MB each.
3. One manual check outside the app: `python -m backend.hi3d data/inspection/default` saves `twin.glb`.
4. The first live success is copied to `data/twins/first-success.glb`; every later failure shows it.

**To show the team's photos in the strip** instead of scene snapshots, set `imageUrl` per view in
`frontend/public/inspection/manifest.json` (files under `frontend/public/inspection/`). Labels per view live
there too.

**Where the build differs from the plan above:**
- Labels in the scene (flag tags, tour hotspots) are plain DOM placed each frame, not drei `<Html>`: each
  `<Html>` mounts its own React root, and React 19 threw `removeChild` errors when they unmounted.
- Each photo is taken from its own stop's pose, and the capture waits for all four, so a slow frame can't
  skip a view (seen in the headless run: one photo of four before the fix).
- Flagged palms are a stand-in (`inspection/flagged.ts`, three palms near the centre) until Adam's scene 4.
- `EstateScene.tsx` changes: render the layer and overlay, hide the palm the twin replaces, `makeDefault` on
  the orbit controls, pause the idle orbit during a sequence, and render every frame only while one runs.

**Open:** Hi3D's generation time is unknown until the first live call; the scan animation loops for as long
as it takes, with a timer in the panel. The Hi3D model's scale and pivot are normalised to the palm height,
so a model that includes ground or a base will look shorter.
