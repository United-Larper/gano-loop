"""Which model version is active, and the retrain that switches it (spine AD-7, brief step 8).

Only this module changes the active model. A version is complete once models/<v>/metrics.json exists
(retrain() writes into a temp folder and renames it last), and only a complete version is activated.
"""
import logging
import os
import shutil
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path

from backend import config, labels, retrain
from backend.contracts import Models, ModelVersion, RetrainJob

logger = logging.getLogger(__name__)
_lock = threading.Lock()  # guards _job and _gen
_job = RetrainJob()
_gen = 0  # bumped per run, so a run abandoned after a timeout can never write the job or activate


def _complete(v: str) -> bool:
    return (config.MODELS_DIR / v / "metrics.json").is_file()


def active() -> str:
    f = config.ACTIVE_MODEL_FILE
    return (f.read_text().strip() if f.is_file() else "") or config.ACTIVE_MODEL


def activate(v: str) -> None:
    if not _complete(v):
        raise ValueError(f"{v} has no metrics.json: only a complete, scored version can be active")
    tmp = config.ACTIVE_MODEL_FILE.with_suffix(".tmp")
    tmp.write_text(v)
    os.replace(tmp, config.ACTIVE_MODEL_FILE)  # atomic: an upload reading it mid-swap never sees an empty file


def versions() -> list[ModelVersion]:
    found = [p for p in config.MODELS_DIR.iterdir()
             if p.is_dir() and p.name.startswith("v") and p.name[1:].isdigit() and _complete(p.name)]
    return [ModelVersion.model_validate_json((p / "metrics.json").read_text())
            for p in sorted(found, key=lambda p: int(p.name[1:]))]


def view() -> Models:
    """The active version, every complete version, and the retrain job. Applies the timeout lazily: the UI polls."""
    global _job
    with _lock:
        if _job.state == "running" and \
                (datetime.now(timezone.utc) - _job.started_at).total_seconds() > config.RETRAIN_TIMEOUT_S:
            # the thread can't be stopped and keeps retrain()'s lock; see start_retrain()
            _job = _fall_back(f"the live retrain is still running after {config.RETRAIN_TIMEOUT_S} s")
        return Models(active=active(), versions=versions(), job=_job)


def start_retrain() -> RetrainJob:
    """Export the field-check labels and fine-tune the active model in a background thread.

    Raises RuntimeError while a retrain runs, ValueError when there is nothing to learn from
    or the pre-run version is missing.
    """
    global _job, _gen
    with _lock:
        if _job.state == "running":
            raise RuntimeError("a retrain is already running")
        now = datetime.now(timezone.utc)
        if not config.RETRAIN_LIVE:
            activate(config.PRERUN_VERSION)
            _job = RetrainJob(state="done", version=config.PRERUN_VERSION, started_at=now,
                              detail=f"showing the pre-run {config.PRERUN_VERSION} (live retrain is switched off)")
            return _job
        if retrain._running.locked():
            raise RuntimeError("a stalled retrain still holds the lock: restart the app to retrain live again")

        # a folder of its own, so GET /api/labels/export can't rewrite the labels while retrain() reads them
        tmp_root = config.DATA_DIR / "retrain"
        tmp_root.mkdir(parents=True, exist_ok=True)
        labels_dir = Path(tempfile.mkdtemp(prefix="labels-", dir=tmp_root))
        export = labels.export_labels(labels_dir)
        if not export["tiles"]:
            shutil.rmtree(labels_dir, ignore_errors=True)
            why = "; ".join(f"{t}: {r}" for t, r in export["skipped"].items())
            raise ValueError("no field-checked demo tile to learn from yet" + (f" ({why})" if why else ""))

        _gen += 1
        source = active()
        _job = RetrainJob(state="running", started_at=now,
                          detail=f"fine-tuning {source} on {len(export['tiles'])} field-checked tile(s)")
        threading.Thread(target=_run, args=(_gen, source, labels_dir), daemon=True, name="retrain").start()
        return _job


def _run(gen: int, source: str, labels_dir: Path) -> None:
    global _job
    try:
        made, error = retrain.retrain(source, labels_dir), None
    except Exception as e:
        logger.exception("live retrain failed")
        made, error = None, e
    finally:
        shutil.rmtree(labels_dir, ignore_errors=True)
    with _lock:
        if gen != _gen or _job.state != "running":
            logger.warning("a retrain abandoned after the timeout finished; its result is not activated")
            return
        if error is not None:
            _job = _fall_back(f"the live retrain failed ({error})")
            return
        try:
            activate(made.version)
        except ValueError as e:
            _job = _fall_back(str(e))
            return
        _job = _job.model_copy(update={"state": "done", "version": made.version,
                                       "detail": f"{made.version} fine-tuned from {source} on the field checks"})


def _fall_back(reason: str) -> RetrainJob:
    """Activate the pre-run version instead (cut-order item 2), saying why. Call with _lock held."""
    logger.warning("live retrain fell back to the pre-run %s: %s", config.PRERUN_VERSION, reason)
    try:
        activate(config.PRERUN_VERSION)
    except ValueError as e:
        return _job.model_copy(update={"state": "fallback", "version": None, "detail": f"{reason}; {e}"})
    return _job.model_copy(update={"state": "fallback", "version": config.PRERUN_VERSION,
                                   "detail": f"{reason}: showing the pre-run {config.PRERUN_VERSION}"})
