"""One process serves /api and the built frontend (spine AD-1)."""
import logging
import re
import sqlite3
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend import config, detect, labels, models, store, twins
from backend.contracts import (Block, Detections, FieldCheck, Models, NewFieldCheck, NewTwinJob, NewWorkOrder, Palm,
                               RetrainJob, TwinJob, WorkOrder)

logger = logging.getLogger(__name__)

app = FastAPI(title="GanoLoop")

_WGS84 = {"epsg:4326", "ogc:crs84", "wgs84", "wgs 84"}
_BLOCK_ID = re.compile(r"^[A-Za-z0-9_-]+$")  # block_id becomes a filename: no path parts
_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}


def _already_imported(block_id: str) -> str:
    # the store's own wording (store._import raises the same), so G-17 can match
    # any 409 this conflict produces, pre-check or race, in one way
    return f"block {block_id} already has palms; re-survey matching lands with G-17"


def _cached_detections(path: Path) -> Detections | None:
    """The AD-2 fallback: this image's cached detections, or None when unusable."""
    cache_file = detect.cache_path(path)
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
    if not (_BLOCK_ID.fullmatch(block_id) and len(block_id) <= config.BLOCK_ID_MAX_LEN):
        raise HTTPException(400, f"invalid block_id {block_id!r}: up to {config.BLOCK_ID_MAX_LEN} "
                                 f"letters, digits, - and _ only")
    if store.get_block(block_id) is not None:
        raise HTTPException(409, _already_imported(block_id))
    suffix = Path(image.filename or "").suffix.lower()
    path = config.BLOCKS_DIR / f"{block_id}{suffix if suffix in _IMAGE_SUFFIXES else '.jpg'}"
    data = image.file.read(config.MAX_UPLOAD_BYTES + 1)  # never buffer more than the cap
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"image over {config.MAX_UPLOAD_BYTES // (1024 * 1024)} MB "
                                 f"is not a block photo")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)

    model = models.active()
    try:
        dets, source = detect.detect(path, model), "live"
    except Exception:
        # INV-3: the fallback must never be silent -- a demo running on cache
        # while the model is broken has to be visible in the server log
        cached = _cached_detections(path)
        if cached is None:
            logger.exception("detection failed on %s and no cache applies", path)
            raise HTTPException(503, "detection failed and no detections are cached for this image")
        if cached.block_id != block_id or cached.model_version != model:
            logger.exception("detection failed on %s; cache mismatch (block %s, model %s)",
                             path, cached.block_id, cached.model_version)
            raise HTTPException(503, f"detection failed and the cached detections are for block "
                                     f"{cached.block_id} / model {cached.model_version}, not "
                                     f"{block_id} / {model}")
        logger.exception("detection failed on %s: serving the cached survey", path)
        dets, source = cached, "cache"
    try:
        survey_no = store.import_survey(dets)
    except ValueError as e:
        raise HTTPException(409, str(e))
    except sqlite3.IntegrityError:  # lost a concurrent upload of the same block: the DB is the authority
        raise HTTPException(409, _already_imported(block_id))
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


@app.post("/api/field-checks", status_code=201)
def post_field_check(new: NewFieldCheck) -> FieldCheck:
    try:
        return store.apply_field_check(new)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/api/labels/export")
def export_labels() -> dict:
    """Write field checks out as YOLO labels, one file per demo tile, for retrain() (model doc §7.1)."""
    return labels.export_labels(config.LABELS_DIR)


@app.post("/api/retrain", status_code=202)
def post_retrain() -> RetrainJob:
    """Retrain the active model on the field checks in the background (spine AD-7); poll GET /api/models."""
    try:
        return models.start_retrain()
    except (RuntimeError, ValueError) as e:
        raise HTTPException(409, str(e))


@app.get("/api/models")
def get_models() -> Models:
    """The active version, every scored version with its eval metrics, and the retrain job."""
    return models.view()


@app.post("/api/twins", status_code=202)
def post_twin(new: NewTwinJob) -> TwinJob:
    return twins.create(new.palm_id)


@app.get("/api/twins/fallback.glb")
def get_twin_fallback() -> FileResponse:
    path = config.TWINS_DIR / "first-success.glb"
    if not path.is_file():
        raise HTTPException(404, "No cached twin available")
    return FileResponse(path, media_type="model/gltf-binary")


@app.get("/api/twins/{job_id}")
def get_twin(job_id: str) -> TwinJob:
    job = twins.get(job_id)
    if job is None:
        raise HTTPException(404, "Twin job not found")
    return job


@app.get("/api/twins/{job_id}/model.glb")
def get_twin_model(job_id: str) -> FileResponse:
    job = twins.get(job_id)
    path = config.TWINS_DIR / f"{job_id}.glb"
    if job is None or job.state != "ready" or not path.is_file():
        raise HTTPException(404, "Twin model not found")
    return FileResponse(path, media_type="model/gltf-binary")


# API routes go above this line: the static mount at "/" catches everything else.

if (config.FRONTEND_DIST / "index.html").exists():
    @app.get("/field/{wo_id}", include_in_schema=False)
    def field_page(wo_id: str) -> FileResponse:
        # the gang's page is a client-side path; StaticFiles has no SPA fallback
        return FileResponse(config.FRONTEND_DIST / "index.html")

    app.mount("/", StaticFiles(directory=config.FRONTEND_DIST, html=True), name="frontend")
else:
    @app.get("/", response_class=HTMLResponse)
    def placeholder() -> str:
        return "<h1>GanoLoop</h1><p>Backend running. Build the frontend: <code>cd frontend &amp;&amp; npm run build</code></p>"
