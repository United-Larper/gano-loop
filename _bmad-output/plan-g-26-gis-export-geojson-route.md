---
title: 'G-26: GIS export (GeoJSON) route'
type: feature
ticket: ''
created: '2026-12-04'
status: built
baseline_revision: 706b0eb18f5ec63f55b314c6d0d5d58e46545e82
route: oneshot
route_source: pinned
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/arch-spine-ganoloop/arch-spine-ganoloop.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** AD-13

**Problem:** A block's palms cannot leave GanoLoop as a standard GIS layer, so an estate cannot load verified palm statuses into its own GIS — the roadmap line "GanoLoop feeds your estate GIS" is not yet true.

**Approach:** Add `GET /api/blocks/{id}/palms.geojson` (RFC 7946, WGS84 lon/lat points) that converts each palm's pixel position through the block's `geotransform` with `pyproj` when the block's `crs` is not already WGS84. A block without a `geotransform` gets 409, so demo data (anonymised public dataset) never fakes coordinates.

</frozen-after-approval>

## Implementation Notes

Oneshot route: one read-only additive endpoint on a small, well-understood backend — plan and implementation in the same session.

Decisions and changes will be appended here as the work proceeds.

- `store.get_block()` added: the route needs the block's `geotransform`/`crs`, and the DB belongs to `store.py`.
- A null `crs` with a `geotransform` present is exported as-is (RFC 7946's default CRS is WGS84); any non-WGS84 `crs` converts through `pyproj`, imported only inside the route, so the app runs without pyproj until a real coordinate system is exported.
- GeoJSON returned as a plain dict, not a Pydantic model in `contracts.py`: it is an external standard (RFC 7946) consumed by estate GIS, not an app-internal format, so no `types.ts` mirror is needed.
- WGS84 check is a small case-insensitive string set (`epsg:4326`, `ogc:crs84`, `wgs84`, `wgs 84`); a made-up CRS string still goes through pyproj and fails loudly.
- `requirements.txt`: `pyproj==3.8.0` added; tests run with `uv run --with-requirements requirements.txt pytest`.
- Ticket item "Demo data has no geotransform: checked in `seed.py`": `seed.py` does not exist yet (it is G-14's deliverable). The demo data today is the fixture, and `test_demo_data_has_no_geotransform_409` guards it; G-14 must keep `geotransform` null when it builds `seed.py`.
- Files changed: `backend/store.py` (+`get_block`), `backend/app.py` (+route), `tests/test_geojson.py` (new), `requirements.txt` (+pyproj).

Review patches:

- `pyproj` re-pinned 3.8.0 → 3.7.2: 3.8.0 requires Python ≥3.12, but the spine's stack table still allows 3.11, and the whole requirements set must resolve there. Verified: `uv run --python 3.11 --with-requirements requirements.txt pytest -q` passes (31/31), as does the default interpreter.
- `test_utm_transform_converts_to_wgs84` now asserts hand-derivation precision: expected (99.90087, 3.61752) with `abs=1e-5`, and the test comment records the independent derivation (zone 47N, CM 99°E, false easting 500000, k₀ = 0.9996, meridian arc series) instead of pyproj's own output.

## Review Triage Log

- medium, patch — pyproj 3.8.0 requires Python ≥3.12; the spine allows 3.11, so resolution failed on 3.11. Reproduced with `uv run --python 3.11 --with pyproj==3.8.0` (unsatisfiable) and fixed by pinning 3.7.2; full suite re-run green on both interpreters.
- low, defer — GeoJSON response not defined as Pydantic models in `contracts.py` (AD-3 binds "every format"). Documented intentional deviation in Implementation Notes; the fix adds public contract surface and a `types.ts` mirror nothing consumes, so it is recorded in `deferred-work.md` for spine-owner ratification instead of patched.
- low, patch — the test's "hand-calculated" constants were pyproj-derived (15 significant digits), so the CRS step verified pyproj against itself. The reviewer's independent hand derivation agrees to ~1e-5°; constants rounded to (99.90087, 3.61752) with `abs=1e-5` and the derivation recorded in the test comment.

## Verification

**Commands:**
- `uv run --with-requirements requirements.txt pytest -q` -- expected: all tests pass, including the new `tests/test_geojson.py` (409 on the fixture block, 404 on an unknown block, one made-up UTM transform checked against hand-calculated lon/lat, and a WGS84 block that skips conversion).

**Manual checks (if no CLI):**
- Start the app (`uv run --with-requirements requirements.txt uvicorn backend.app:app`) and confirm `GET /api/blocks/A01/palms.geojson` after importing the fixture returns 409 with the exact detail message from the ticket.
