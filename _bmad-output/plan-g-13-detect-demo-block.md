---
title: 'G-13: detect() + demo block detections'
type: feature
ticket: ''
created: '2026-12-04'
status: built
baseline_revision: d98964857ee4559d2508e18a164cb5d8366fb63d
route: oneshot
route_source: pinned
risk: medium
review: ''
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - _bmad-output/arch-spine-ganoloop/arch-spine-ganoloop.md
  - _bmad-output/arch-spine-ganoloop/model-ganoloop-detector.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** AD-2

**Problem:** The app cannot run the real model on the demo block: `detect()` in `backend/detect.py` is a stub, and the demo block image (the 9 frozen demo tiles stitched 3×3) does not exist anywhere.

**Approach:** Implement `detect(image_path, model_version) -> Detections` with ultralytics exactly per model doc §5.3 (predict at the image's own size, never downscaled to 640; default one-to-many head with NMS `iou=0.5`; the same settings everywhere), drop boxes below `MIN_CONF`, name each detection's source tile, and write the AD-2 cache fallback to `data/cache/<image_sha>.json`. A small offline script stitches the 9 frozen demo tiles from `ml/splits.json` into `data/blocks/A01.jpg` (1920×1920) plus a tiles layout file, both committed.

</frozen-after-approval>

## Implementation Notes

Oneshot route: the function signature, the `Detections` contract, the detection recipe, the demo-tile choice and the 3×3 layout are all frozen (G-02, model doc §5.3, G-03's finding on issue #4); what remains is one implementation session.

Decisions and changes will be appended here as the work proceeds.

### Decisions

- **Tile naming** (the one open design question): when `<stem>.tiles.json` sits next to the block image, `tile_id` is the **dataset tile's own name** (e.g. `P6G_T000062`), `tile_xy` its corner — so G-18's label export traces back to the frozen demo tiles. Without a layout, `tile_id` falls back to the fixture's `<block>_r<row>c<col>` 640-px grid naming. `ml/stitch_demo.py` writes the layout; `detect._tile()` reads it.
- **Inference size**: the image's own size rounded up to a multiple of the network stride (32) — 1920 is already a multiple, so the demo block predicts at 1920 exactly, per model doc §5.3 (never downscaled to 640).
- **Class names**: the converter (G-03) already named the classes `ganoderma`/`healthy`, so no mapping happens beyond a defensive `CLASS_NAMES` dict that rejects unknown names rather than guessing.
- **Model load**: cached per version in a module dict (loading takes ~6 s on CPU; the second call on the same version runs in under a second). Ultralytics is imported inside `_load()`, so the app still starts without torch loaded.
- **`gsd_m`**: added `GSD_M = 0.0408` to `backend/config.py` — G-03's measured crown size / spacing pins every block this weekend to the demo block's GSD.
- **Data**: `data/blocks/A01.jpg` (1920×1920, committed, ~0.5 MB JPEG q92) + `data/blocks/A01.tiles.json`. `data/cache/` stays ignored; the AD-2 cache is a local fallback, not an artifact.

### Verification results (2026-12-04)

- `uv run --with-requirements requirements.txt pytest -q` → **39 passed, 0 skipped** (the real-demo-block test runs now that `A01.jpg` exists).
- `python ml/stitch_demo.py` → block + layout written; 9 tiles at 3×3, row-major, sorted order.
- Real v0 run on the demo block (this laptop, CPU, torch 2.15.0+cpu): **6.8 s including model load, 52 palms (43 healthy, 9 ganoderma)**; second call 0.8 s with the model cached. Well inside the 30 s budget — posted on issue #14.

## Review Triage Log

Quick lens via subagent, 2026-12-04. Verdict: fix-first → all patches applied, suite re-run 39/39.

| Sev | Finding | Resolution |
|---|---|---|
| Medium | Cache write not atomic / not failure-isolated: a read-only dir or mid-write crash kills a successful detect, a partial write leaves corrupt fallback JSON. | **Patched** — write to `.json.tmp` then `os.replace`, wrapped in `try/except OSError`. |
| Medium | Cache keyed by image sha only: same bytes re-detected under another model version (post-retrain swap) or another block id overwrite it; a fallback reader could serve a stale `model_version`/wrong `block_id`. | **Deferred to G-14** — the spine (AD-2) pins the filename to `<image_sha>.json`, so the fix belongs to the reader: G-14 must validate `block_id` and `model_version` inside the cached JSON before trusting it (noted in `detect()`'s docstring and the PR body). |
| Low | `_sha` defined twice in the test file. | **Patched** — duplicate removed. |
| Low | `image == "A01.jpg"` only tested the outside-`data/` fallback branch. | **Patched** — the real-block test now asserts `image == "blocks/A01.jpg"`. |
| Low | Tile-grid test recomputed the implementation's own `// 640` formula (self-referential). | **Patched** — now asserts containment in a 640-multiple cell independently. |
| Low | `stitch_demo.py` used list order, not sorted; a regenerated unsorted splits.json would silently change the layout. | **Patched** — `enumerate(sorted(demo))`; verified byte-identical re-stitch. |
| Low | `_models` could serve stale weights if a retrain overwrote a version dir in place. | **Documented** — retrains write a new version dir (G-19), never overwrite; comment in `detect.py`. |
| Low | `Image.open().size` ignores EXIF orientation while ultralytics applies it; an EXIF-rotated upload (G-14) would report transposed `image_size`. | **Patched** — size read via `ImageOps.exif_transpose`. |

### Round 2 — teammate review on PR #36 (sshananth07, 2026-12-04)

Must-fix accepted and applied; optionals applied too. Verdict pending re-check.

| Finding | Resolution |
|---|---|
| **Must fix:** "same NMS settings everywhere" unmet — `score()` ran `model.val()` at ultralytics' default `iou=0.7` while `detect()` uses 0.5, so `models/v0/metrics.json` was measured under different NMS than the app. | **Patched** — `NMS_IOU = 0.5` moved to `backend/config.py`; `detect()` and every `model.val()` in `score()` read `config.NMS_IOU`; `nms_iou` recorded in metrics.json. v0 re-scored on the existing weights (no retrain): recall 1.0 and precision 0.8947 **unchanged**, AP50 0.9885 **unchanged**, mAP50 0.9541 → **0.9581**, mAP50-95 0.5598 → 0.5545, val ganoderma recall at MIN_CONF 0.952 (target 0.80). Re-score ran on CPU (training fields preserved from the original CUDA run; `rescore_note` in metrics.json says so). |
| Optional: cache `mkdir` outside the `try`; failed write leaves a partial `.tmp`; bare `pass` hides a missing fallback. | **Patched** — mkdir moved into the try, `.tmp` unlinked on failure, `logger.warning` on failure. |
| Optional: `test_conf_floor_and_tile_grid` passed trivially if v0 found nothing. | **Confirmed and patched** — v0 finds zero detections on the synthetic circles; the test now detects the real demo block (copied to tmp, no layout file) and asserts `len > 0`. |
| Optional: `TILE = 640` in `stitch_demo.py` restates `config.TILE_PX`. | **Patched** — imports `TILE_PX` from config. |
| Note for G-14: `_layout_for` matches `A01.tiles.json` by filename — a different image saved as `A01.jpg` would inherit the demo tiles' ids. | **Carried to G-14** — the upload must never reuse a block id for a different image, or the layout must record the image sha and be ignored on mismatch. |
| Housekeeping: #14 unassigned, still `ready`. | **Done** — assigned to ADAMAMZAR, switched to `in-progress`. |

## Verification

**Commands:**
- `uv run --with-requirements requirements.txt pytest -q` -- expected: all tests pass, including the new `tests/test_detect.py` (contract-valid output, cache written, conf floor, tile naming with and without a layout, unknown model version refused).
- `uv run --with-requirements requirements.txt python ml/stitch_demo.py` -- expected: writes `data/blocks/A01.jpg` (1920×1920) and `data/blocks/A01.tiles.json`; needs `data/yolo/` from `convert_coco.py` (downloading in the background).
- `uv run --with-requirements requirements.txt python -c "from pathlib import Path; from backend import detect; import time; t=time.perf_counter(); d=detect.detect(Path('data/blocks/A01.jpg'),'v0'); print(round(time.perf_counter()-t,1),'s', len(d.detections),'palms')"` -- expected: real v0 detections on the demo block within 30 s on CPU; timing posted on issue #14.
