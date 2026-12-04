"""One process serves /api and the built frontend (spine AD-1)."""
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from backend import config

app = FastAPI(title="GanoLoop")

# API routes go above this line: the static mount at "/" catches everything else.

if (config.FRONTEND_DIST / "index.html").exists():
    app.mount("/", StaticFiles(directory=config.FRONTEND_DIST, html=True), name="frontend")
else:
    @app.get("/", response_class=HTMLResponse)
    def placeholder() -> str:
        return "<h1>GanoLoop</h1><p>Backend running. Build the frontend: <code>cd frontend &amp;&amp; npm run build</code></p>"
