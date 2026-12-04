"""One process serves /api and the built frontend (spine AD-1)."""
import re
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend import config, detect, store
from backend.contracts import Block, Detections, NewWorkOrder, Palm, WorkOrder

app = FastAPI(title="GanoLoop")

_WGS84 = {"epsg:4326", "ogc:crs84", "wgs84", "wgs 84"}
_BLOCK_ID = re.compile(r"^[A-Za-z0-9_-]+$")  # block_id becomes a filename: no path parts
_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}


def _cached_detections(path: Path) -> Detections | None:
    """The AD-2 fallback: this image's cached detections, or None when unusable."""
    cache_file = config.CACHE_DIR / f"{detect.sha256(path)}.json"
    if not cache_file.exists():
        return None
    try:
        return Detections.model_validate_json(cache_file.read_text())
    except ValueError:
        return None  # a corrupt cache is no fallback at all


@app.post("/api/blocks", status_code=201)
def post_block(block_id: str = Form(...), image: UploadFile = File(...)) -> dict:
    """Upload a block image, run the AI census, import survey 1 (brief steps 1-2, AD-2).

    Detection runs live with the active model. When it fails, the route falls
    back to the cached detections for these exact bytes -- and only if the
    cache names this block and the active model (the PR #36 guard). Anything
    else is an honest 503: the demo never serves a stale survey.
    """
    if not _BLOCK_ID.fullmatch(block_id):
        raise HTTPException(400, f"invalid block_id {block_id!r}: letters, digits, - and _ only")
    if store.get_block(block_id) is not None:
        raise HTTPException(409, f"block {block_id} already has a survey; re-survey lands with G-17")
    suffix = Path(image.filename or "").suffix.lower()
    path = config.BLOCKS_DIR / f"{block_id}{suffix if suffix in _IMAGE_SUFFIXES else '.jpg'}"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(image.file.read())

    try:
        dets, source = detect.detect(path, config.ACTIVE_MODEL), "live"
    except Exception as e:  # missing model, broken torch, crash: the cache is the fallback
        cached = _cached_detections(path)
        if cached is None:
            raise HTTPException(503, f"detection failed ({type(e).__name__}: {e}) and no "
                                     f"detections are cached for this image")
        if cached.block_id != block_id or cached.model_version != config.ACTIVE_MODEL:
            raise HTTPException(503, f"detection failed ({type(e).__name__}: {e}) and the cached "
                                     f"detections are for block {cached.block_id} / model "
                                     f"{cached.model_version}, not {block_id} / {config.ACTIVE_MODEL}")
        dets, source = cached, "cache"
    try:
        survey_no = store.import_survey(dets)
    except ValueError as e:
        raise HTTPException(409, str(e))
    return {"block": store.get_block(block_id), "survey_no": survey_no, "source": source}


@app.get("/api/blocks/{block_id}")
def get_block(block_id: str) -> Block:
    block = store.get_block(block_id)
    if block is None:
        raise HTTPException(404, f"block {block_id} not found")
    return block


@app.get("/api/blocks/{block_id}/palms")
def get_palms(block_id: str) -> list[Palm]:
    palms = store.list_palms(block_id)
    if palms is None:
        raise HTTPException(404, f"block {block_id} not found")
    return palms


@app.get("/api/blocks/{block_id}/palms.geojson")
def get_palms_geojson(block_id: str) -> dict:
    """A standard GeoJSON palm layer, WGS84 lon/lat (spine AD-13).

    A crs that is not WGS84 is converted with pyproj, imported only here so
    the app runs without it until a block with a real coordinate system is
    exported. A geotransform with no crs is refused: RFC 7946's WGS84
    default describes the output file, not the input raster, and exporting
    projected metres as lon/lat would fake coordinates (AD-13).
    """
    block = store.get_block(block_id)
    if block is None:
        raise HTTPException(404, f"block {block_id} not found")
    if block.geotransform is None:
        # Never fake one: the public dataset is anonymised (AD-13).
        raise HTTPException(409, "block has no geotransform (public dataset is anonymised)")
    if block.crs is None:
        # Projected metres exported as lon/lat would be faked coordinates.
        raise HTTPException(409, "block has a geotransform but no crs")

    gt = block.geotransform
    to_wgs84 = None
    if block.crs.strip().lower() not in _WGS84:
        from pyproj import Transformer

        to_wgs84 = Transformer.from_crs(block.crs, "EPSG:4326", always_xy=True).transform

    features = []
    for p in store.list_palms(block_id):
        x = gt[0] + p.cx * gt[1] + p.cy * gt[2]
        y = gt[3] + p.cx * gt[4] + p.cy * gt[5]
        lon, lat = to_wgs84(x, y) if to_wgs84 else (x, y)
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": {"id": p.id, "status": p.status, "severity": p.severity,
                           "ai_class": p.ai_class, "ai_conf": p.ai_conf,
                           "model_version": p.model_version},
        })
    return JSONResponse(
        {"type": "FeatureCollection", "features": features},
        media_type="application/geo+json",  # RFC 7946 §12
    )


@app.post("/api/work-orders", status_code=201)
def post_work_order(new: NewWorkOrder) -> WorkOrder:
    try:
        return store.create_work_order(new)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/api/work-orders/{wo_id}")
def get_work_order(wo_id: str) -> WorkOrder:
    wo = store.get_work_order(wo_id)
    if wo is None:
        raise HTTPException(404, f"work order {wo_id} not found")
    return wo


# API routes go above this line: the static mount at "/" catches everything else.

if (config.FRONTEND_DIST / "index.html").exists():
    app.mount("/", StaticFiles(directory=config.FRONTEND_DIST, html=True), name="frontend")
else:
    @app.get("/", response_class=HTMLResponse)
    def placeholder() -> str:
        return "<h1>GanoLoop</h1><p>Backend running. Build the frontend: <code>cd frontend &amp;&amp; npm run build</code></p>"
