# Deferred work

- source_plan: `_bmad-output/plan-g-26-gis-export-geojson-route.md`
  summary: Spine owner should ratify whether the GeoJSON export belongs in `backend/contracts.py` (AD-3) instead of a hand-built dict.
  evidence: AD-3 binds all workstreams to "Pydantic models in contracts.py define every format", mirrored in types.ts; the geojson route returns a hand-built RFC 7946 FeatureCollection, documented in the plan as an external standard the frontend never consumes. The deviation is real but low harm; fixing it adds a public contract surface and a mirror nothing reads, so it needs the spine owner's call rather than a drive-by change.
- source_plan: `_bmad-output/plan-g-14-upload-detect-import-demo-reset.md`
  summary: Spine owner should ratify whether `POST /api/blocks`'s response `{block, survey_no, source}` belongs in `backend/contracts.py` (AD-3) as a Pydantic model mirrored in types.ts.
  evidence: Same AD-3 rule as the G-26 entry; the upload response is app-internal today (no screen consumes it yet), so a dict avoids touching contracts.py after the Friday freeze. When an upload screen lands (M2/M3), the shape should be promoted into contracts.py and types.ts together by the spine owner.
- source_plan: `_bmad-output/plan-gh-12-g11-field-check.md`
  issue: https://github.com/United-Larper/gano-loop/issues/42
  summary: A work order never moves from `open` to `done`, even when every palm on it has a field check; nothing in the code sets `"done"`.
  evidence: `WorkOrderStatus` is `open | done` in contracts.py and types.ts, but no ticket asks for the transition. Add it (in `apply_field_check`, once every palm on the order has a check) when a screen reads the status.
- source_plan: `_bmad-output/plan-gh-12-g11-field-check.md`
  issue: https://github.com/United-Larper/gano-loop/issues/43
  summary: `create_work_order` counts work orders before taking the write lock, so two orders sent at the same moment can both compute the same `WO-nnn` and the second fails with a 500.
  evidence: The same race G-11's review found in `apply_field_check`, which now runs `BEGIN IMMEDIATE`. It's older than G-11 (G-08). One manager screen sends the orders, so it's rare.
- source_plan: `_bmad-output/plan-gh-19-g18-label-export.md`
  summary: The label export deletes and rewrites `data/labels/` without waiting for a running retrain, so an export during `retrain.stage()` can delete a file mid-copy or mix old and new labels.
  evidence: `retrain()` globs `labels_dir` and then copies each file; `export_labels()` ignores `retrain._running`. Reachable only once G-20 adds the retrain button. Fix in G-20: export inside the retrain lock, or export into a per-version folder.
