"""G-14: upload -> detect -> import, and demo reset (spine AD-1, AD-2, INV-3)."""
import hashlib
import json

import pytest
from fastapi.testclient import TestClient

from backend import config, detect, seed, store
from backend.app import app
from backend.contracts import Detections

FIXTURE = config.ROOT / "contracts" / "fixtures" / "detections.sample.json"
V0 = config.MODELS_DIR / "v0" / "weights.pt"
DEMO_BLOCK = config.ROOT / "data" / "blocks" / "A01.jpg"
DIST = config.FRONTEND_DIST / "index.html"
client = TestClient(app)

IMG = b"jpgbytes"  # the route saves bytes and hashes them; detect is faked in the fast tests


@pytest.fixture(autouse=True)
def tmp_state(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(config, "BLOCKS_DIR", tmp_path / "blocks")
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path / "cache")


def _dets(block_id="A01", model_version=None):
    d = Detections.model_validate_json(FIXTURE.read_text())
    return d.model_copy(update={"block_id": block_id,
                                "model_version": model_version or config.ACTIVE_MODEL})


def _upload(block_id="A01", content=IMG, name="A01.jpg"):
    return client.post("/api/blocks", data={"block_id": block_id},
                       files={"image": (name, content, "image/jpeg")})


def _kill_detect(monkeypatch):
    def boom(path, version):
        raise RuntimeError("model dead")
    monkeypatch.setattr(detect, "detect", boom)


def _write_cache(content, dets):
    config.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    sha = hashlib.sha256(content).hexdigest()
    (config.CACHE_DIR / f"{sha}.json").write_text(dets.model_dump_json(by_alias=True))
    return sha


def test_upload_runs_survey_1_live(monkeypatch):
    monkeypatch.setattr(detect, "detect", lambda path, version: _dets("A01"))
    r = _upload()
    assert r.status_code == 201, r.text
    assert r.json() == {"block": {"block_id": "A01", "image": "blocks/A01.jpg",
                                  "image_size": [1920, 1920], "gsd_m": 0.0408,
                                  "geotransform": None, "crs": None},
                        "survey_no": 1, "source": "live"}
    assert (config.BLOCKS_DIR / "A01.jpg").read_bytes() == IMG  # the image was saved
    assert len(store.list_palms("A01")) == 30  # the fixture's palms, imported


def test_reupload_is_refused(monkeypatch):
    monkeypatch.setattr(detect, "detect", lambda path, version: _dets("A01"))
    assert _upload().status_code == 201
    r = _upload()
    assert r.status_code == 409
    assert "re-survey lands with G-17" in r.json()["detail"]


def test_bad_block_id_is_refused(monkeypatch):
    monkeypatch.setattr(detect, "detect", lambda path, version: _dets())
    for bad in ("../evil", "A 01", "A/01"):
        r = _upload(block_id=bad)
        assert r.status_code == 400, (bad, r.status_code)
    assert _upload(block_id="").status_code == 422  # FastAPI's own empty-field refusal
    assert not (config.BLOCKS_DIR / "evil.jpg").exists()  # nothing was written


def test_get_block_and_404(monkeypatch):
    monkeypatch.setattr(detect, "detect", lambda path, version: _dets("A01"))
    _upload()
    r = client.get("/api/blocks/A01")
    assert r.status_code == 200
    assert r.json()["block_id"] == "A01" and r.json()["geotransform"] is None  # AD-13
    assert client.get("/api/blocks/B02").status_code == 404


def test_cache_fallback_served(monkeypatch):
    _kill_detect(monkeypatch)
    _write_cache(IMG, _dets("A01"))
    r = _upload()
    assert r.status_code == 201, r.text
    assert r.json()["source"] == "cache" and r.json()["survey_no"] == 1
    assert len(store.list_palms("A01")) == 30


def test_cache_rejected_on_model_mismatch(monkeypatch):
    _kill_detect(monkeypatch)
    monkeypatch.setattr(config, "ACTIVE_MODEL", "v1")
    _write_cache(IMG, _dets("A01", model_version="v0"))  # cached under the old model
    r = _upload()
    assert r.status_code == 503
    assert "v0" in r.json()["detail"] and "v1" in r.json()["detail"]


def test_cache_rejected_on_block_mismatch(monkeypatch):
    _kill_detect(monkeypatch)
    _write_cache(IMG, _dets("B02"))  # same bytes, imported once as another block
    r = _upload()
    assert r.status_code == 503
    assert "B02" in r.json()["detail"]


def test_no_cache_is_an_honest_503(monkeypatch):
    _kill_detect(monkeypatch)
    r = _upload()
    assert r.status_code == 503
    assert "no detections are cached" in r.json()["detail"]


def test_corrupt_cache_is_no_fallback(monkeypatch):
    _kill_detect(monkeypatch)
    config.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    (config.CACHE_DIR / f"{hashlib.sha256(IMG).hexdigest()}.json").write_text("{not json")
    r = _upload()
    assert r.status_code == 503


def test_layout_sha_guard(tmp_path):
    img = tmp_path / "A01.jpg"
    img.write_bytes(b"stitched bytes")
    layout = json.dumps({"image_sha256": hashlib.sha256(b"stitched bytes").hexdigest(),
                         "tiles": {"P6G_T000062": [0, 0]}})
    (tmp_path / "A01.tiles.json").write_text(layout)
    assert detect._layout_for(img) == {"P6G_T000062": [0, 0]}
    img.write_bytes(b"a different photo, same name")  # must not inherit the demo tiles
    assert detect._layout_for(img) == {}
    (tmp_path / "A01.tiles.json").write_text(json.dumps({"T_r0c0": [0, 0]}))  # old flat format
    assert detect._layout_for(img) == {"T_r0c0": [0, 0]}


def test_seed_resets_the_db(monkeypatch):
    monkeypatch.setattr(detect, "detect", lambda path, version: _dets("A01"))
    _upload()
    assert config.DB_PATH.exists()
    (config.BLOCKS_DIR / "A01.tiles.json").write_text("{}")  # seed verifies the demo block
    seed.main()
    assert not config.DB_PATH.exists()  # the next upload re-imports survey 1 live
    assert store.list_palms("A01") is None


@pytest.mark.skipif(not (V0.exists() and DEMO_BLOCK.exists()),
                    reason="models/v0/weights.pt or data/blocks/A01.jpg not present")
def test_upload_real_demo_block(tmp_path):
    """The real thing: A01.jpg through the API, live v0 census (G-13's 52 palms)."""
    # the committed layout sits next to the demo image, as it does on the demo laptop
    config.BLOCKS_DIR.mkdir(parents=True, exist_ok=True)
    (config.BLOCKS_DIR / "A01.tiles.json").write_text(
        (DEMO_BLOCK.parent / "A01.tiles.json").read_text())
    r = _upload(content=DEMO_BLOCK.read_bytes())
    assert r.status_code == 201, r.text
    assert r.json()["source"] == "live" and r.json()["survey_no"] == 1
    palms = client.get("/api/blocks/A01/palms").json()
    assert len(palms) > 0
    assert {p["tile_id"] for p in palms} <= set(json.loads(
        (config.BLOCKS_DIR / "A01.tiles.json").read_text())["tiles"])


@pytest.mark.skipif(not DIST.exists(), reason="frontend not built (npm run build)")
def test_frontend_is_served():
    r = client.get("/")
    assert r.status_code == 200
    assert "html" in r.headers["content-type"]
