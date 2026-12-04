---
title: 'G-14: upload → detect → import, and demo reset'
type: feature
ticket: ''
created: '2026-12-05'
status: built
baseline_revision: 1322bccda50429d3ac49a21441c6db33f6abadae
route: oneshot
route_source: pinned
risk: medium
review: ''
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - _bmad-output/arch-spine-ganoloop/arch-spine-ganoloop.md
  - _bmad-output/plan-g-13-detect-demo-block.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** AD-1, AD-2, Structural seed; INV-3

**Problem:** Brief steps 1 and 2 (upload, AI census) don't run for real: `POST /api/blocks` and `GET /api/blocks/{id}` don't exist, `backend/seed.py` doesn't exist, and the frontend has never been built or served — so there is no one-command demo start or reset.

**Approach:** Add `POST /api/blocks` (multipart upload → save to `data/blocks/` → `detect()` on the active model, falling back to the cache with the PR #36 guard → `import_survey()` recording survey 1) and `GET /api/blocks/{id}` to `backend/app.py`; add `backend/seed.py` (`python -m backend.seed`: delete the DB, verify v0 and the demo block, ready for a fresh live upload); guard the tile layout against a different image reusing a block id; build the frontend and verify FastAPI serves it.

</frozen-after-approval>

## Implementation Notes

Oneshot route: `import_survey()`, `detect()`, `get_block()`, the contracts and the static mount already exist and are tested; this ticket wires them together. Route order matters: new API routes go above the static mount in `app.py`.

### Decisions

- **Upload payload:** multipart form — `block_id` (validated `^[A-Za-z0-9_-]+$` because it becomes a filename; anything else is 400) + `image` file (suffix kept when `.jpg`/`.jpeg`/`.png`, else `.jpg`). `python-multipart` added to requirements for it.
- **Response:** a plain dict `{block, survey_no, source}` where `source` is `"live"` or `"cache"` — the demo can honestly show which path produced the census. A Pydantic response model would be a contracts.py change after the Friday freeze, so it follows G-26's AD-3 deviation, noted in deferred-work.md.
- **Cache fallback guard (the PR #36 deferral):** on any detect failure the route reads `data/cache/<sha>.json`; it serves it only when the JSON names this `block_id` and the active `model_version`. A mismatch or a missing/corrupt cache is a 503 with a detail that says exactly what failed — the demo never serves a stale survey.
- **Re-upload:** 409 *before* detection runs (a `get_block` pre-check, so a stray double-click doesn't burn 7 s of CPU), with the same "re-survey lands with G-17" wording `import_survey` raises.
- **Layout sha guard (the other PR #36 deferral):** `A01.tiles.json` is now `{"image_sha256": ..., "tiles": {...}}`; `detect._layout_for` applies the tiles only when the image's sha matches, so a different photo saved as `A01.jpg` gets grid tile naming instead of the demo tiles' ids. The old flat format still works (no sha recorded).
- **seed.py:** deletes the DB (the next upload re-imports survey 1 live — INV-3), verifies the active model's weights and the demo block + layout exist with actionable messages, and leaves `data/cache/` alone (it is the AD-2 fallback, not demo state). "Sets ACTIVE_MODEL=v0": today that's the config constant, verified; when G-20 adds a runtime swap, seed must reset it (noted in the module docstring and the PR).
- **`detect.sha256`** went public: app.py's cache reader and detect's cache writer share one hash function.

### Verification results (2026-12-05)

- `pytest -q` → **52 passed** (39 before this ticket + 13 new in `tests/test_blocks.py`, including a live v0 upload of the real demo block through the API and the frontend-served test now that `dist/` exists).
- `python -m backend.seed` → clean reset output, ready state verified.
- `npm run build` → clean build (19 modules); `frontend/dist` is gitignored, so each machine builds once.
- Live HTTP check (uvicorn, port 8123): `GET /` → 200 HTML (the built frontend, one process, AD-1); `POST /api/blocks` with the demo image → 201 `{survey_no: 1, source: "live"}`; `GET /api/blocks/A01/palms` → 52 palms (9 suspected, 14 at_risk, 29 healthy); re-upload → 409 "re-survey lands with G-17".

## Review Triage Log

Quick lens via subagent, 2026-12-05. Verdict: fix-first → all findings applied, suite re-run 55/55.

| Sev | Finding | Resolution |
|---|---|---|
| Medium | Concurrent uploads of the same block both pass the 409 pre-check; the loser dies as a raw 500 (`sqlite3.IntegrityError` isn't caught). | **Patched** — `sqlite3.IntegrityError` maps to 409 with the store's own message; the DB, not the pre-check, is the authority. |
| Medium | Serving the cache fallback swallowed the detection exception entirely — a demo could run on cache while the model is silently broken (INV-3). | **Patched** — `logger.exception` on every fallback path; test asserts the log record exists. |
| Low | Pre-check 409 text differed from the store's ("already has a survey" vs "already has palms"); G-17 matching either response would miss one. | **Patched** — one wording, `_already_imported()`, used by pre-check and race path. |
| Low | No upload size cap (whole file buffered in RAM) and no block_id length limit. | **Patched** — `MAX_UPLOAD_BYTES` (20 MB) read capped at cap+1 → 413; `BLOCK_ID_MAX_LEN` (32) → 400; both tunables in config.py. |
| Low | 503 detail embedded the raw exception (paths, library internals) to any client. | **Patched** — details logged server-side; client message says what failed without internals; test asserts the exception type never reaches the client. |
| Low | Any other image uploaded as `A01` before its first survey silently replaces the committed demo block; seed's existence-only check would pass while the layout sha guard silently discarded the tiles. | **Patched at reset time** — seed verifies the layout's `image_sha256` matches `A01.jpg` and tells you to re-stitch; the route still allows a first-upload overwrite by design (a new block's first upload must be able to write its image). |
| Low | Deleting the DB while uvicorn runs raises a bare `PermissionError` on Windows and leaves `-journal` siblings — a half reset. | **Patched** — seed removes `""`/`-journal`/`-wal`/`-shm` and exits with "stop the app first" on `PermissionError`. |

## Verification

**Commands:**
- `uv run --with-requirements requirements.txt pytest -q` -- expected: all green, including the new `tests/test_blocks.py` (upload records survey 1, 409 on re-upload with palms, cache fallback served on detect failure, cache rejected on block_id/model_version mismatch, seed resets the DB, frontend served when dist exists).
- `uv run --with-requirements requirements.txt python -m backend.seed` -- expected: deletes `data/ganoloop.db`, verifies `models/v0` and `data/blocks/A01.jpg`, prints the one-command start line.
- `cd frontend && npm run build` then `uv run --with-requirements requirements.txt uvicorn backend.app:app` (started and checked manually) -- expected: `/` serves the built frontend, `/api/blocks/A01/palms` serves the API from one process (AD-1).
- Upload the real demo block through the API (TestClient or curl with `data/blocks/A01.jpg`) -- expected: survey 1 with the real v0 detections (52 palms on the demo block, per G-13), within the 30 s budget.
