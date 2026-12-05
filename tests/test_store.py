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


def test_low_score_ganoderma_stays_suspected():
    # the cost rule can call a crown ganoderma at a score under MIN_CONF; the store must not undo it
    store.import_survey(_block(_det("d1", 100, "ganoderma", 0.15),
                               _det("d2", 600, "ganoderma", config.MIN_CONF)))
    assert _statuses("T01") == {"T01-P0001": "suspected", "T01-P0002": "suspected"}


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


def _send(client, palm_ids, gang="Gang A (Mandor Ali)", block_id="A01"):
    return client.post("/api/work-orders", json={"block_id": block_id, "palm_ids": palm_ids, "gang": gang})


def test_work_order_created_and_fetched():
    store.import_survey(_fixture())
    c = TestClient(app)
    r = _send(c, ["A01-P0009", "A01-P0008", "A01-P0009"])
    assert r.status_code == 201
    wo = r.json()
    assert (wo["id"], wo["palm_ids"], wo["status"]) == ("WO-001", ["A01-P0009", "A01-P0008"], "open")
    assert c.get("/api/work-orders/WO-001").json() == wo
    assert _send(c, ["A01-P0010"], gang="Gang B").json()["id"] == "WO-002"


def test_work_order_adds_event_and_keeps_status():
    store.import_survey(_fixture())
    before = _statuses("A01")
    _send(TestClient(app), ["A01-P0009"])
    assert _statuses("A01") == before
    p9 = next(p for p in store.list_palms("A01") if p.id == "A01-P0009")
    assert (p9.events[-1].type, p9.events[-1].detail) == ("work_order", "WO-001 -> Gang A (Mandor Ali)")


@pytest.mark.parametrize("palm_ids,block_id,code", [
    (["A01-P0099"], "A01", 400),  # unknown palm
    (["A01-P0001"], "B02", 400),  # palm from another block
    ([], "A01", 422),  # nothing picked
])
def test_work_order_rejected_writes_nothing(palm_ids, block_id, code):
    store.import_survey(_fixture())
    c = TestClient(app)
    r = _send(c, palm_ids, block_id=block_id)
    assert r.status_code == code
    assert c.get("/api/work-orders/WO-001").status_code == 404


def _set(palm_id, status, severity=None):
    with store.connect() as conn:  # stands in for G-11's apply_field_check
        conn.execute("UPDATE palms SET status = ?, severity = ? WHERE id = ?", (status, severity, palm_id))


def test_actions_from_survey():
    store.import_survey(_fixture())
    for p in store.list_palms("A01"):
        if p.status == "healthy":
            assert p.action is None
        else:
            assert p.action == "Send for a field check. No treatment until the field result is in"


@pytest.mark.parametrize("status,severity,action", [
    ("confirmed", "mild", "Hexaconazole trunk injection"),
    ("confirmed", "moderate", "Hexaconazole trunk injection"),
    ("confirmed", "severe", "Mark for sanitation at replanting"),
    ("cleared", None, "Clear and keep in the next survey"),
    ("confirmed", None, None),  # a store bug G-11 never writes: no action, and no crash for the map
])
def test_actions_after_field_result(status, severity, action):
    store.import_survey(_fixture())
    _set("A01-P0009", status, severity)
    r = TestClient(app).get("/api/blocks/A01/palms")
    assert r.status_code == 200
    assert next(p for p in r.json() if p["id"] == "A01-P0009")["action"] == action


def test_healthy_palm_on_a_work_order_keeps_its_order_and_no_action():
    # the screen keeps it in stage 2 for the manager to decide: it needs the work_order event and no action
    store.import_survey(_fixture())
    c = TestClient(app)
    _send(c, ["A01-P0008"])
    _set("A01-P0008", "healthy")
    p8 = next(p for p in c.get("/api/blocks/A01/palms").json() if p["id"] == "A01-P0008")
    assert p8["action"] is None
    assert p8["events"][-1]["detail"] == "WO-001 -> Gang A (Mandor Ali)"
