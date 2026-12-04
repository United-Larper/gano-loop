"""One process serves /api and the built frontend (spine AD-1)."""
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend import config, store
from backend.contracts import NewWorkOrder, Palm, WorkOrder

app = FastAPI(title="GanoLoop")

_WGS84 = {"epsg:4326", "ogc:crs84", "wgs84", "wgs 84"}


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
