"""In-memory twin jobs and their background generation."""
import logging
import os
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from backend import config, hi3d
from backend.contracts import TwinJob

logger = logging.getLogger(__name__)
_jobs: dict[str, TwinJob] = {}
_lock = threading.Lock()
_counter = 0


def _fallback(job: TwinJob, detail: str) -> TwinJob:
    cached = (config.TWINS_DIR / "first-success.glb").is_file()
    return job.model_copy(update={"state": "fallback", "source": "cached" if cached else "bundled",
                                  "model_url": "/api/twins/fallback.glb" if cached else "/models/wilted.glb",
                                  "detail": detail})


def create(palm_id: str) -> TwinJob:
    global _counter
    views = hi3d.find_photos(palm_id)
    with _lock:
        _counter += 1
        job = TwinJob(id=f"TW-{_counter:04d}", palm_id=palm_id, state="generating",
                      started_at=datetime.now(timezone.utc))
        if not os.getenv("HI3D_ACCESS_KEY") or not os.getenv("HI3D_SECRET_KEY"):
            job = _fallback(job, "Hi3D credentials are not configured.")
        elif views is None:
            job = _fallback(job, "Four inspection photos are not available.")
        _jobs[job.id] = job
    if job.state == "generating":
        try:
            threading.Thread(target=_generate, args=(job.id, views), daemon=True).start()
        except RuntimeError:
            with _lock:
                _jobs[job.id] = _fallback(job, "The twin generation could not start.")
                return _jobs[job.id]
    return job


def get(job_id: str) -> TwinJob | None:
    with _lock:
        return _jobs.get(job_id)


def _generate(job_id: str, views: dict[str, Path]):
    temp = config.TWINS_DIR / f".{job_id}.tmp"
    try:
        config.TWINS_DIR.mkdir(parents=True, exist_ok=True)
        client = hi3d.Hi3DClient()
        deadline = time.monotonic() + config.HI3D_TIMEOUT_S
        task_id = client.submit(views)
        while time.monotonic() < deadline:
            try:
                result = client.query(task_id)
            except hi3d.Hi3DTimeout:
                time.sleep(min(config.HI3D_POLL_S, max(0, deadline - time.monotonic())))
                continue
            if result.get("state") == "failed":
                raise hi3d.Hi3DError("Hi3D could not build this model.")
            if result.get("state") == "success":
                if not result.get("url"):
                    raise hi3d.Hi3DError("Hi3D returned no model.")
                client.download(result["url"], temp)
                with _lock:
                    dest = config.TWINS_DIR / f"{job_id}.glb"
                    temp.replace(dest)
                    cache = config.TWINS_DIR / "first-success.glb"
                    if not cache.exists():
                        # Hard link publishes a complete file once, without exposing partial bytes.
                        try:
                            os.link(dest, cache)
                        except FileExistsError:
                            pass
                    _jobs[job_id] = _jobs[job_id].model_copy(update={"state": "ready", "source": "live",
                        "model_url": f"/api/twins/{job_id}/model.glb"})
                return
            time.sleep(min(config.HI3D_POLL_S, max(0, deadline - time.monotonic())))
        raise hi3d.Hi3DError("Hi3D generation timed out.")
    except Exception as exc:
        logger.warning("Twin generation failed for %s: %s", job_id, exc)
        with _lock:
            _jobs[job_id] = _fallback(_jobs[job_id], "Hi3D generation timed out." if isinstance(exc, hi3d.Hi3DTimeout) or
                                      str(exc) == "Hi3D generation timed out." else "Hi3D could not build the model.")
    finally:
        temp.unlink(missing_ok=True)
