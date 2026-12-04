"""G-26: the GIS export route (spine AD-13)."""
import pytest
from fastapi.testclient import TestClient

from backend import config, store
from backend.app import app
from backend.contracts import Detections

FIXTURE = config.ROOT / "contracts" / "fixtures" / "detections.sample.json"


@pytest.fixture(autouse=True)
def tmp_db(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")


def _import_fixture():
    return store.import_survey(Detections.model_validate_json(FIXTURE.read_text()))


def _geo_block(geotransform, crs):
    """A one-palm block with a made-up transform. Test data only: never in
    seed or demo data (AD-13: demo tiles have no coordinates)."""
    store.import_survey(Detections.model_validate({
        "block_id": "T01", "image": "blocks/T01.jpg", "image_size": [640, 640],
        "gsd_m": 0.5, "model_version": "v0", "geotransform": list(geotransform), "crs": crs,
        "detections": [{"det_id": "d1", "bbox": [50, 150, 150, 250], "cx": 100.0, "cy": 200.0,
                        "class": "healthy", "conf": 0.9, "tile_id": "T_r0c0", "tile_xy": [0, 0]}],
    }))


def _features():
    return TestClient(app).get("/api/blocks/T01/palms.geojson").json()["features"]


def test_unknown_block_404():
    r = TestClient(app).get("/api/blocks/ZZZ/palms.geojson")
    assert r.status_code == 404
    assert r.json() == {"detail": "block ZZZ not found"}


def test_demo_data_has_no_geotransform_409():
    # The fixture is the demo data, and it must never carry coordinates (AD-13).
    _import_fixture()
    r = TestClient(app).get("/api/blocks/A01/palms.geojson")
    assert r.status_code == 409
    assert r.json() == {"detail": "block has no geotransform (public dataset is anonymised)"}


def test_utm_transform_converts_to_wgs84():
    # Made-up north-up raster, 0.5 m/px, UTM 47N, top-left corner (600000 E, 400000 N).
    # The palm sits at column 100, row 200: X = 600050, Y = 399900.
    # Expected lon/lat from an independent hand derivation (not pyproj):
    # zone 47N, CM 99.0 E, false easting 500000, k0 = 0.9996; footpoint from
    # M = 399900/0.9996 with the WGS84 meridian arc series, minus the
    # nu*tan(phi)*A^2/2 northing term for the 100050 m easting offset. The
    # series is good to about 1e-5 deg, so the assertion is too.
    _geo_block((600000.0, 0.5, 0.0, 400000.0, 0.0, -0.5), "EPSG:32647")
    r = TestClient(app).get("/api/blocks/T01/palms.geojson")
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/geo+json"
    body = r.json()
    assert body["type"] == "FeatureCollection"
    assert len(body["features"]) == 1
    f = body["features"][0]
    assert f["type"] == "Feature"
    assert f["geometry"]["type"] == "Point"
    lon, lat = f["geometry"]["coordinates"]
    assert (lon, lat) == pytest.approx((99.90087, 3.61752), abs=1e-5)
    assert f["properties"] == {"id": "T01-P0001", "status": "healthy", "severity": None,
                               "ai_class": "healthy", "ai_conf": 0.9, "model_version": "v0"}


def test_wgs84_block_exports_without_conversion():
    # A block already in WGS84 goes through the affine untouched: the palm at
    # column 100, row 200 of a (100.5, 2**-12, 0, 4.0, 0, -(2**-12)) transform
    # is (100.5244140625, 3.951171875).
    _geo_block((100.5, 2**-12, 0.0, 4.0, 0.0, -(2**-12)), "EPSG:4326")
    f = _features()[0]
    assert f["geometry"]["coordinates"] == [100.5244140625, 3.951171875]


def test_geotransform_without_crs_gets_409():
    # A projected geotransform with no crs would export metres as lon/lat:
    # RFC 7946's WGS84 default describes the output file, not the input
    # raster. AD-13 forbids faking coordinates, so the route refuses.
    _geo_block((100.5, 2**-12, 0.0, 4.0, 0.0, -(2**-12)), None)
    r = TestClient(app).get("/api/blocks/T01/palms.geojson")
    assert r.status_code == 409
    assert r.json() == {"detail": "block has a geotransform but no crs"}
