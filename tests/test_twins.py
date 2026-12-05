import io
import json
import threading

import pytest
from fastapi.testclient import TestClient

from backend import config, hi3d, twins
from backend.app import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "INSPECTION_DIR", tmp_path / "inspection")
    monkeypatch.setattr(config, "TWINS_DIR", tmp_path / "twins")
    monkeypatch.delenv("HI3D_ACCESS_KEY", raising=False)
    monkeypatch.delenv("HI3D_SECRET_KEY", raising=False)
    with twins._lock:
        twins._jobs.clear()


def photos(monkeypatch):
    monkeypatch.setenv("HI3D_ACCESS_KEY", "access")
    monkeypatch.setenv("HI3D_SECRET_KEY", "secret")
    directory = config.INSPECTION_DIR / "default"
    directory.mkdir(parents=True)
    for view in hi3d.VIEWS:
        (directory / f"{view}.jpg").write_bytes(view.encode())
    return hi3d.find_photos("P1")


def test_missing_keys_and_fallback_order():
    r = client.post("/api/twins", json={"palm_id": "P1"})
    assert r.status_code == 202
    assert r.json()["source"] == "bundled"
    assert r.json()["model_url"] == "/models/wilted.glb"
    config.TWINS_DIR.mkdir()
    (config.TWINS_DIR / "first-success.glb").write_bytes(b"cached")
    r = client.post("/api/twins", json={"palm_id": "P1"})
    assert r.json()["source"] == "cached"
    assert client.get(r.json()["model_url"]).content == b"cached"
    assert client.get("/api/twins/unknown").status_code == 404
    assert client.post("/api/twins", json={"palm_id": "../bad"}).status_code == 422


def test_missing_photos(monkeypatch):
    monkeypatch.setenv("HI3D_ACCESS_KEY", "a")
    monkeypatch.setenv("HI3D_SECRET_KEY", "b")
    r = client.post("/api/twins", json={"palm_id": "P1"})
    assert r.json()["state"] == "fallback"
    assert "photos" in r.json()["detail"]


def test_multipart_and_api_error(monkeypatch):
    views = photos(monkeypatch)
    requests = []
    def fake_open(req, timeout):
        requests.append(req)
        result = {"code": 200, "data": {"task_id": "task"}}
        return io.BytesIO(json.dumps(result).encode())
    monkeypatch.setattr(hi3d, "urlopen", fake_open)
    api = hi3d.Hi3DClient()
    api.token = "token"
    assert api.submit(views) == "task"
    data = requests[0].data
    for field, value in (("request_type", "3"), ("model", "hi3dv3.0"), ("resolution", "2048quality"),
                         ("format", "2"), ("multi_images_bit", "1111"), ("face", "300000")):
        assert f'name="{field}"\r\n\r\n{value}\r\n'.encode() in data
    assert [data.index(f'filename="{v}.jpg"'.encode()) for v in hi3d.VIEWS] == sorted(
        data.index(f'filename="{v}.jpg"'.encode()) for v in hi3d.VIEWS)
    monkeypatch.setattr(hi3d, "urlopen", lambda *a, **k: io.BytesIO(b'{"code": 401, "data": {}}'))
    with pytest.raises(hi3d.Hi3DError):
        api.query("task")
    monkeypatch.setattr(hi3d, "urlopen", lambda *a, **k: io.BytesIO(b'{"code": "200", "data": {"state": "queueing"}}'))
    assert api.query("task") == {"state": "queueing"}


def test_background_success_cache_written_once_and_failure(monkeypatch):
    photos(monkeypatch)
    finished = threading.Event()
    release = threading.Event()
    generate = twins._generate
    def tracked_generate(*args):
        try:
            generate(*args)
        finally:
            finished.set()
    monkeypatch.setattr(twins, "_generate", tracked_generate)
    class FakeClient:
        def submit(self, views):
            assert set(views) == set(hi3d.VIEWS)
            release.wait(5)
            return "task"
        def query(self, task):
            return {"state": "success", "url": "https://example.test/model"}
        def download(self, url, dest):
            dest.write_bytes(b"first")
    monkeypatch.setattr(hi3d, "Hi3DClient", FakeClient)
    r = client.post("/api/twins", json={"palm_id": "P1"})
    assert r.json()["state"] == "generating"
    job_id = r.json()["id"]
    release.set()
    assert finished.wait(5)
    job = client.get(f"/api/twins/{job_id}").json()
    assert job["state"] == "ready" and job["source"] == "live"
    assert client.get(job["model_url"]).content == b"first"
    class SecondClient(FakeClient):
        def download(self, url, dest):
            dest.write_bytes(b"second")
    monkeypatch.setattr(hi3d, "Hi3DClient", SecondClient)
    finished.clear()
    second = client.post("/api/twins", json={"palm_id": "P1"}).json()
    assert finished.wait(5)
    assert client.get('/api/twins/' + second['id']).json()['state'] == 'ready'
    assert (config.TWINS_DIR / "first-success.glb").read_bytes() == b"first"
    class BrokenClient:
        def submit(self, views):
            raise hi3d.Hi3DError("failed")
    monkeypatch.setattr(hi3d, "Hi3DClient", BrokenClient)
    finished.clear()
    other = client.post("/api/twins", json={"palm_id": "P1"}).json()
    assert finished.wait(5)
    assert client.get('/api/twins/' + other['id']).json()['source'] == 'cached'
    assert (config.TWINS_DIR / "first-success.glb").read_bytes() == b"first"
