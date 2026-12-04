"""One process serves /api and the built frontend (spine AD-1)."""
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from backend import config, store
from backend.contracts import NewWorkOrder, Palm, WorkOrder

app = FastAPI(title="GanoLoop")


@app.get("/api/blocks/{block_id}/palms")
def get_palms(block_id: str) -> list[Palm]:
    palms = store.list_palms(block_id)
    if palms is None:
        raise HTTPException(404, f"block {block_id} not found")
    return palms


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
