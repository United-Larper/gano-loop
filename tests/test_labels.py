import pytest
from fastapi.testclient import TestClient

from backend import config, retrain, store
from backend.app import app
from backend.contracts import Detections, NewFieldCheck, NewWorkOrder

T00, T01 = "P6G_T000062", "P6G_T000076"  # demo tiles at x 0 and x 640 of the stitched block


@pytest.fixture(autouse=True)
def tmp_paths(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(config, "LABELS_DIR", tmp_path / "labels")


def _det(n, x1, x2, cls="healthy", conf=0.8, tile=T00):
    origin = [0, 0] if tile == T00 else [640, 0] if tile == T01 else [0, 640]
    return {"det_id": f"d{n}", "bbox": [x1, 100, x2, 200], "cx": (x1 + x2) / 2, "cy": 150.0, "class": cls,
            "conf": conf, "tile_id": tile, "tile_xy": origin}


def _import(*dets):
    store.import_survey(Detections.model_validate({
        "block_id": "A01", "image": "blocks/A01.jpg", "image_size": [1920, 1920], "gsd_m": 0.0408,
        "model_version": "v0", "detections": list(dets)}))


def _check(palm_id, result, severity=None):
    wo = store.create_work_order(NewWorkOrder(block_id="A01", palm_ids=[palm_id], gang="Gang A"))
    store.apply_field_check(NewFieldCheck(palm_id=palm_id, work_order_id=wo.id, result=result, severity=severity))


def _rows(tile):
    return [ln.split() for ln in (config.LABELS_DIR / f"{tile}.txt").read_text().splitlines()]


def test_export_classes_and_clip():
    _import(_det(1, 100, 200, "ganoderma"),  # P1: checked not infected -> healthy
            _det(2, 300, 400, "ganoderma"),  # P2: unchecked -> keeps ganoderma
            _det(3, 590, 690),  # P3: crosses the seam, clipped to its own tile
            _det(4, 1000, 1100, tile=T01),  # P4: wholly in T01
            _det(5, 1260, 1290, tile=T01))
    _check("A01-P0001", "not_infected")
    r = TestClient(app).get("/api/labels/export").json()
    assert r["tiles"] == {T00: 3} and r["skipped"] == {}
    assert [ln[0] for ln in _rows(T00)] == ["1", "0", "1"]
    assert _rows(T00)[0] == ["1", "0.234375", "0.234375", "0.156250", "0.156250"]  # 150/640, 100/640
    assert _rows(T00)[2][1:4] == ["0.960938", "0.234375", "0.078125"]  # clipped to 590..640
    assert not (config.LABELS_DIR / f"{T01}.txt").exists()  # no field check in T01


def test_crown_labelled_in_its_own_tile_only_and_confirmed_is_ganoderma():
    _import(_det(1, 600, 700, tile=T01),  # crosses the seam: clipped to 640..700 in T01, absent from T00
            _det(2, 1000, 1100, tile=T01),
            _det(3, 1100, 1200, tile=T01),
            _det(4, 100, 200))
    _check("A01-P0003", "infected", "mild")
    _check("A01-P0001", "not_infected")
    _check("A01-P0004", "not_infected")
    r = TestClient(app).get("/api/labels/export").json()
    assert r["tiles"] == {T00: 1, T01: 3}
    assert [ln[0] for ln in _rows(T01)] == ["1", "1", "0"]
    assert _rows(T01)[0][1:4] == ["0.046875", "0.234375", "0.093750"]  # centre 670-640=30, width 60
    assert len(_rows(T00)) == 1


def test_low_conf_unchecked_skips_tile_and_old_files_go():
    config.LABELS_DIR.mkdir()
    (config.LABELS_DIR / "P6G_T000999.txt").write_text("stale\n")
    _import(_det(1, 100, 200), _det(2, 300, 400, "ganoderma", 0.15))
    _check("A01-P0001", "not_infected")
    r = TestClient(app).get("/api/labels/export").json()
    assert r["tiles"] == {} and "A01-P0002" in r["skipped"][T00]
    assert list(config.LABELS_DIR.iterdir()) == []


def test_non_demo_tile_skipped():
    _import(_det(1, 100, 200, tile="A01_r1c0"))
    _check("A01-P0001", "not_infected")
    assert TestClient(app).get("/api/labels/export").json()["skipped"] == {"A01_r1c0": "not a demo tile"}


def test_retrain_accepts_the_export(monkeypatch, tmp_path):
    _import(_det(1, 100, 200, "ganoderma"))
    _check("A01-P0001", "infected", "severe")
    TestClient(app).get("/api/labels/export")
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    img = tmp_path / "yolo" / "images" / "demo" / f"{T00}.png"
    img.parent.mkdir(parents=True)
    img.write_bytes(b"png")
    staged = retrain.stage("v9", [T00], config.LABELS_DIR)
    assert (staged / "labels" / f"{T00}_0.txt").read_text().startswith("0 ")


def test_cost_rule_skips_tile_with_unchecked_ganoderma(monkeypatch):
    _import(_det(1, 100, 200), _det(2, 300, 400, "ganoderma", 0.6))
    _check("A01-P0001", "not_infected")
    monkeypatch.setattr(config, "DECISION_RULE", "cost")
    assert "A01-P0002" in TestClient(app).get("/api/labels/export").json()["skipped"][T00]
    _check("A01-P0002", "infected", "mild")
    assert TestClient(app).get("/api/labels/export").json()["tiles"] == {T00: 2}
