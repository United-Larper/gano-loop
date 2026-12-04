from collections import Counter

import pytest
from fastapi.testclient import TestClient

from backend import config, store
from backend.app import app
from backend.contracts import Detections

FIXTURE = config.ROOT / "contracts" / "fixtures" / "detections.sample.json"


@pytest.fixture(autouse=True)
def tmp_db(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")


def _fixture(**over) -> Detections:
    return Detections.model_validate_json(FIXTURE.read_text()).model_copy(update=over)


def _det(det_id, cx, cls="healthy", conf=0.8):
    return {"det_id": det_id, "bbox": [cx - 50, 50, cx + 50, 150], "cx": cx, "cy": 100.0, "class": cls,
            "conf": conf, "tile_id": "T_r0c0", "tile_xy": [0, 0]}


def _block(*dets, gsd_m=0.0408) -> Detections:
    return Detections.model_validate({"block_id": "T01", "image": "blocks/T01.jpg", "image_size": [640, 640],
                                      "gsd_m": gsd_m, "model_version": "v0", "detections": list(dets)})


def _statuses(block_id):
    return {p.id: p.status for p in store.list_palms(block_id)}


def test_fixture_import():
    assert store.import_survey(_fixture()) == 1
    palms = store.list_palms("A01")
    assert [p.id for p in palms] == [f"A01-P{i:04d}" for i in range(1, 31)]
    assert Counter(p.status for p in palms) == {"healthy": 21, "suspected": 4, "at_risk": 5}
    by_id = {p.id: p.status for p in palms}
    assert {i for i, s in by_id.items() if s == "at_risk"} == {"A01-P0008", "A01-P0011", "A01-P0013",
                                                              "A01-P0015", "A01-P0029"}
    assert all(p.severity is None for p in palms)


def test_low_confidence_ganoderma_is_healthy():
    store.import_survey(_block(_det("d1", 100, "ganoderma", config.MIN_CONF - 0.01),
                               _det("d2", 600, "ganoderma", config.MIN_CONF)))
    assert _statuses("T01") == {"T01-P0001": "healthy", "T01-P0002": "suspected"}


def test_exactly_at_radius_is_at_risk():
    # gsd 0.0625 is exact in binary, so the radius is a whole number of pixels and the boundary is exact
    r_px = config.NEIGHBOUR_RADIUS_M / 0.0625
    assert r_px == int(r_px)
    store.import_survey(_block(_det("d1", 100, "ganoderma"), _det("d2", 100 + r_px),
                               _det("d3", 100 + 2 * r_px + 1), gsd_m=0.0625))
    assert _statuses("T01") == {"T01-P0001": "suspected", "T01-P0002": "at_risk", "T01-P0003": "healthy"}


def test_second_block_numbers_from_one():
    store.import_survey(_fixture())
    store.import_survey(_fixture(block_id="B02"))
    assert store.list_palms("B02")[0].id == "B02-P0001"
    assert len(store.list_palms("A01")) == 30


def test_block_already_imported_raises_and_writes_nothing():
    store.import_survey(_fixture())
    with pytest.raises(ValueError, match="G-17"):
        store.import_survey(_fixture())
    assert len(store.list_palms("A01")) == 30
    with store.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM surveys").fetchone()[0] == 1


def test_events():
    store.import_survey(_fixture())
    for p in store.list_palms("A01"):
        types = [e.type for e in p.events]
        assert types == (["detected", "flagged"] if p.status == "at_risk" else ["detected"])
        assert all(e.at.utcoffset().total_seconds() == 0 for e in p.events)


def test_palms_route():
    store.import_survey(_fixture())
    r = TestClient(app).get("/api/blocks/A01/palms")
    assert r.status_code == 200
    body = r.json()
    assert len(body) == 30
    assert {"id", "status", "ai_class", "events", "tile_xy"} <= body[0].keys()


def test_unknown_block_404():
    r = TestClient(app).get("/api/blocks/ZZZ/palms")
    assert r.status_code == 404
    assert r.json() == {"detail": "block ZZZ not found"}
