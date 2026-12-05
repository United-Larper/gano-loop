import json
import threading
import time
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from backend import config, detect, labels, models, retrain, seed
from backend.app import app
from backend.contracts import Detections, ModelVersion, RetrainJob

client = TestClient(app)
FIXTURE = config.ROOT / "contracts" / "fixtures" / "detections.sample.json"
ONE_TILE = {"labels_dir": "x", "tiles": {"P6G_T000086": 7}, "skipped": {}}


def _write_version(v, metrics=True):
    d = config.MODELS_DIR / v
    d.mkdir(parents=True)
    (d / "weights.pt").write_bytes(b"")
    if metrics:
        record = json.loads((config.ROOT / "models" / "v1" / "metrics.json").read_text())
        (d / "metrics.json").write_text(json.dumps({**record, "version": v, "weights": f"models/{v}/weights.pt"}))


@pytest.fixture(autouse=True)
def tmp_state(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "MODELS_DIR", tmp_path / "models")
    monkeypatch.setattr(config, "ACTIVE_MODEL_FILE", tmp_path / "active_model")
    monkeypatch.setattr(config, "BLOCKS_DIR", tmp_path / "blocks")
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(config, "RETRAIN_LIVE", True)
    monkeypatch.setattr(models, "_job", RetrainJob())
    monkeypatch.setattr(labels, "export_labels", lambda out_dir: ONE_TILE)
    _write_version("v0")
    _write_version("v1")


def _fake_retrain(monkeypatch, release=None, fail=None):
    calls = []

    def fake(from_version, labels_dir):
        calls.append((from_version, labels_dir))
        if release is not None:
            release.wait(5)
        if fail:
            raise fail
        _write_version("v2")
        return ModelVersion.model_validate_json((config.MODELS_DIR / "v2" / "metrics.json").read_text())
    monkeypatch.setattr(retrain, "retrain", fake)
    return calls


def _settled():
    for _ in range(200):
        body = client.get("/api/models").json()
        if body["job"]["state"] != "running":
            return body
        time.sleep(0.01)
    raise AssertionError("retrain never finished")


def test_models_lists_complete_versions_only():
    _write_version("v2", metrics=False)  # mid-write: retrain() renames its folder only when scored
    body = client.get("/api/models").json()
    assert body["active"] == "v0"
    assert [v["version"] for v in body["versions"]] == ["v0", "v1"]
    assert body["versions"][1]["metrics"]["ganoderma_recall"] is not None
    assert body["job"]["state"] == "idle"
    with pytest.raises(ValueError, match="no metrics.json"):
        models.activate("v2")


def test_live_retrain_activates_the_new_version(monkeypatch):
    calls = _fake_retrain(monkeypatch)
    r = client.post("/api/retrain")
    assert r.status_code == 202 and r.json()["state"] == "running"
    body = _settled()
    assert body["job"]["state"] == "done" and body["job"]["version"] == "v2"
    assert body["active"] == "v2"
    assert calls[0][0] == "v0"
    assert not calls[0][1].exists()  # the run's private labels folder is cleaned up


def test_prerun_switch_activates_v1_at_once(monkeypatch):
    monkeypatch.setattr(config, "RETRAIN_LIVE", False)
    calls = _fake_retrain(monkeypatch)
    r = client.post("/api/retrain")
    assert r.status_code == 202 and r.json()["state"] == "done" and r.json()["version"] == "v1"
    assert "pre-run" in r.json()["detail"]
    assert models.active() == "v1" and calls == []


def test_prerun_switch_refuses_a_missing_prerun(monkeypatch):
    monkeypatch.setattr(config, "RETRAIN_LIVE", False)
    monkeypatch.setattr(config, "PRERUN_VERSION", "v9")
    r = client.post("/api/retrain")
    assert r.status_code == 409 and "v9 has no metrics.json" in r.json()["detail"]
    assert models.active() == "v0"


def test_nothing_to_learn_is_409(monkeypatch):
    calls = _fake_retrain(monkeypatch)
    monkeypatch.setattr(labels, "export_labels",
                        lambda out_dir: {"labels_dir": "x", "tiles": {}, "skipped": {"T1": "unchecked palms"}})
    r = client.post("/api/retrain")
    assert r.status_code == 409
    assert "no field-checked demo tile" in r.json()["detail"] and "T1: unchecked palms" in r.json()["detail"]
    assert calls == [] and models.view().job.state == "idle"


def test_double_click_is_409_and_first_run_continues(monkeypatch):
    release = threading.Event()
    calls = _fake_retrain(monkeypatch, release=release)
    assert client.post("/api/retrain").status_code == 202
    r = client.post("/api/retrain")
    assert r.status_code == 409 and r.json()["detail"] == "a retrain is already running"
    release.set()
    assert _settled()["active"] == "v2"
    assert len(calls) == 1


def test_failed_run_falls_back_to_prerun(monkeypatch):
    _fake_retrain(monkeypatch, fail=RuntimeError("CUDA out of memory"))
    assert client.post("/api/retrain").status_code == 202
    body = _settled()
    assert body["job"]["state"] == "fallback" and body["job"]["version"] == "v1"
    assert "CUDA out of memory" in body["job"]["detail"] and "pre-run v1" in body["job"]["detail"]
    assert body["active"] == "v1"


def test_stalled_run_falls_back_and_its_late_finish_is_ignored(monkeypatch):
    release = threading.Event()
    _fake_retrain(monkeypatch, release=release)
    assert client.post("/api/retrain").status_code == 202
    started = models._job.started_at - timedelta(seconds=config.RETRAIN_TIMEOUT_S + 1)
    monkeypatch.setattr(models, "_job", models._job.model_copy(update={"started_at": started}))
    body = client.get("/api/models").json()
    assert body["job"]["state"] == "fallback" and body["active"] == "v1"
    assert "still running" in body["job"]["detail"]
    release.set()
    for t in threading.enumerate():
        if t.name == "retrain":
            t.join(5)
    assert models.active() == "v1" and models.view().job.state == "fallback"  # v2 was written, never activated


def test_stalled_lock_blocks_a_new_live_run(monkeypatch):
    _fake_retrain(monkeypatch)
    assert retrain._running.acquire(blocking=False)
    try:
        r = client.post("/api/retrain")
        assert r.status_code == 409 and "restart the app" in r.json()["detail"]
    finally:
        retrain._running.release()


def test_upload_detects_with_the_active_model(monkeypatch):
    models.activate("v1")
    seen = []

    def fake_detect(path, version):
        seen.append(version)
        return Detections.model_validate({**json.loads(FIXTURE.read_text()), "block_id": "A01"})
    monkeypatch.setattr(detect, "detect", fake_detect)
    r = client.post("/api/blocks", data={"block_id": "A01"}, files={"image": ("A01.jpg", b"jpg", "image/jpeg")})
    assert r.status_code == 201 and seen == ["v1"]


def test_seed_resets_the_active_model(monkeypatch):
    monkeypatch.setattr(config, "BLOCKS_DIR", config.ROOT / "data" / "blocks")  # the committed demo block
    models.activate("v1")
    seed.main()
    assert models.active() == "v0" and not config.ACTIVE_MODEL_FILE.exists()
