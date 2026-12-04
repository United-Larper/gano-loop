# Deferred work

- source_plan: `_bmad-output/plan-g-26-gis-export-geojson-route.md`
  summary: Spine owner should ratify whether the GeoJSON export belongs in `backend/contracts.py` (AD-3) instead of a hand-built dict.
  evidence: AD-3 binds all workstreams to "Pydantic models in contracts.py define every format", mirrored in types.ts; the geojson route returns a hand-built RFC 7946 FeatureCollection, documented in the plan as an external standard the frontend never consumes. The deviation is real but low harm; fixing it adds a public contract surface and a mirror nothing reads, so it needs the spine owner's call rather than a drive-by change.
- source_plan: `_bmad-output/plan-g-14-upload-detect-import-demo-reset.md`
  summary: Spine owner should ratify whether `POST /api/blocks`'s response `{block, survey_no, source}` belongs in `backend/contracts.py` (AD-3) as a Pydantic model mirrored in types.ts.
  evidence: Same AD-3 rule as the G-26 entry; the upload response is app-internal today (no screen consumes it yet), so a dict avoids touching contracts.py after the Friday freeze. When an upload screen lands (M2/M3), the shape should be promoted into contracts.py and types.ts together by the spine owner.
