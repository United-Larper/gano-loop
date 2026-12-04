import importlib
import json
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend import app as app_module, config
from backend.contracts import Detection, Detections, FieldCheck, Palm

FIXTURE = config.ROOT / "contracts" / "fixtures" / "detections.sample.json"
NOW = datetime(2026, 12, 5, 3, 12, tzinfo=timezone.utc)


def test_fixture_validates():
    d = Detections.model_validate_json(FIXTURE.read_text())
    assert len(d.detections) == 30
    assert sum(x.cls == "ganoderma" for x in d.detections) == 4
    assert d.geotransform is None and d.crs is None
    for x in d.detections:
        assert x.tile_xy == (int(x.cx // config.TILE_PX) * config.TILE_PX, int(x.cy // config.TILE_PX) * config.TILE_PX)


def test_class_alias_round_trip():
    raw = json.loads(FIXTURE.read_text())["detections"][0]
    det = Detection.model_validate(raw)
    assert json.loads(det.model_dump_json())["class"] == raw["class"]
    assert "cls" not in det.model_dump()


def _palm(**over):
    base = dict(id="A01-P0001", block_id="A01", cx=1.0, cy=1.0, bbox=[0, 0, 2, 2], tile_id="t",
                tile_xy=[0, 0], ai_class="healthy", ai_conf=0.9, model_version="v0", status="healthy")
    return Palm.model_validate(base | over)


def test_bad_status_rejected():
    _palm()
    with pytest.raises(ValidationError):
        _palm(status="infected")


def test_geotransform_needs_six_numbers():
    raw = json.loads(FIXTURE.read_text())
    Detections.model_validate(raw | {"geotransform": [0, 1, 0, 0, 0, -1], "crs": "EPSG:32647"})
    with pytest.raises(ValidationError):
        Detections.model_validate(raw | {"geotransform": [0, 1, 0, 0, 0]})


@pytest.mark.parametrize("result,severity,ok", [
    ("infected", "mild", True),
    ("not_infected", None, True),
    ("infected", None, False),
    ("not_infected", "mild", False),
])
def test_field_check_severity_matches_result(result, severity, ok):
    fc = dict(id="FC-0001", palm_id="A01-P0001", work_order_id="WO-001", result=result,
              severity=severity, checked_by="Mandor Ali", checked_at=NOW)
    if ok:
        FieldCheck.model_validate(fc)
    else:
        with pytest.raises(ValidationError):
            FieldCheck.model_validate(fc)


def test_naive_timestamp_rejected():
    fc = dict(id="FC-0001", palm_id="A01-P0001", work_order_id="WO-001", result="not_infected",
              checked_by="Mandor Ali", checked_at="2026-12-05T03:12:00")
    with pytest.raises(ValidationError):
        FieldCheck.model_validate(fc)
    FieldCheck.model_validate(fc | {"checked_at": "2026-12-05T03:12:00Z"})


def _client(monkeypatch, dist):
    monkeypatch.setattr(config, "FRONTEND_DIST", dist)
    return TestClient(importlib.reload(app_module).app)


def test_root_serves_placeholder_when_frontend_not_built(monkeypatch, tmp_path):
    r = _client(monkeypatch, tmp_path / "missing").get("/")
    assert r.status_code == 200
    assert "Backend running" in r.text


def test_root_serves_built_frontend(monkeypatch, tmp_path):
    (tmp_path / "index.html").write_text("<title>built app</title>")
    r = _client(monkeypatch, tmp_path).get("/")
    assert r.status_code == 200
    assert "built app" in r.text
