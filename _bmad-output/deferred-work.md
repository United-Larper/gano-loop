# Deferred work

- source_plan: `_bmad-output/plan-g-26-gis-export-geojson-route.md`
  summary: Spine owner should ratify whether the GeoJSON export belongs in `backend/contracts.py` (AD-3) instead of a hand-built dict.
  evidence: AD-3 binds all workstreams to "Pydantic models in contracts.py define every format", mirrored in types.ts; the geojson route returns a hand-built RFC 7946 FeatureCollection, documented in the plan as an external standard the frontend never consumes. The deviation is real but low harm; fixing it adds a public contract surface and a mirror nothing reads, so it needs the spine owner's call rather than a drive-by change.
