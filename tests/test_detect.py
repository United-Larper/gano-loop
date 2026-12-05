"""G-13: detect() behind one function (spine AD-2, model doc §5.3)."""
import hashlib
import json
import shutil
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from backend import config, detect
from backend.contracts import Detections

V0 = config.MODELS_DIR / "v0" / "weights.pt"
DEMO_BLOCK = config.BLOCKS_DIR / "A01.jpg"


@pytest.fixture(autouse=True)
def tmp_cache(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path / "cache")


def _block_image(path, size=(1920, 1920)):
    """A green field with lighter circles standing in for crowns."""
    img = Image.new("RGB", size, (40, 90, 40))
    d = ImageDraw.Draw(img)
    for x in range(200, size[0], 300):
        for y in range(200, size[1], 300):
            d.ellipse((x - 90, y - 90, x + 90, y + 90), fill=(95, 145, 75))
    img.save(path, quality=92)
    return path


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _detect(tmp_path, size=(1920, 1920)):
    # the real model runs on CPU: this suite takes a few seconds, by design
    return detect.detect(_block_image(tmp_path / "A01.jpg", size), "v0")


@pytest.mark.skipif(not V0.exists(), reason="models/v0/weights.pt not present")
def test_returns_contract_with_cache(tmp_path):
    img = tmp_path / "A01.jpg"
    dets = _detect(tmp_path)
    assert isinstance(dets, Detections)
    assert (dets.block_id, dets.model_version, dets.gsd_m) == ("A01", "v0", config.GSD_M)
    # tmp_path is outside data/: the name-only fallback branch; the real
    # blocks/ path is covered by test_real_demo_block_detections below
    assert dets.image_size == (1920, 1920) and dets.image == "A01.jpg"
    assert dets.geotransform is None and dets.crs is None  # AD-13: never derived
    cache = config.CACHE_DIR / f"{_sha(img)}.json"
    assert Detections.model_validate_json(cache.read_text()) == dets


@pytest.mark.skipif(not (V0.exists() and DEMO_BLOCK.exists()),
                    reason="models/v0/weights.pt or data/blocks/A01.jpg not present")
def test_conf_floor_and_tile_grid(tmp_path):
    # the real demo block, copied so no .tiles.json sits next to it: grid tile
    # naming, and real detections, so the assertions below actually bite
    # (v0 finds nothing in the synthetic circles -- checked)
    img = tmp_path / "A01.jpg"
    shutil.copy2(DEMO_BLOCK, img)
    dets = detect.detect(img, "v0")
    assert len(dets.detections) > 0  # the loop below must actually bite
    for d in dets.detections:
        assert d.conf >= config.MIN_CONF
        assert d.cls in ("healthy", "ganoderma")
        # independent of _tile's formula: the tile is the 640-px cell holding
        # the palm's centre, on a grid of multiples of 640 within the image
        tx, ty = d.tile_xy
        assert tx % 640 == 0 and ty % 640 == 0
        assert 0 <= tx <= 1920 - 640 and 0 <= ty <= 1920 - 640
        assert tx <= d.cx < tx + 640 and ty <= d.cy < ty + 640
        assert d.tile_id == f"A01_r{ty // 640}c{tx // 640}"
        assert d.bbox[0] <= d.cx <= d.bbox[2] and d.bbox[1] <= d.cy <= d.bbox[3]


def test_tile_layout_names_source_tile(tmp_path):
    layout = {"P6G_T000062": [640, 640]}
    assert detect._tile("A01", 700.0, 900.0, layout) == ("P6G_T000062", (640, 640))
    # outside every layout cell: back to the grid naming
    assert detect._tile("A01", 10.0, 10.0, layout) == ("A01_r0c0", (0, 0))
    assert detect._tile("A01", 700.0, 900.0, {}) == ("A01_r1c1", (640, 640))


def test_layout_file_is_read(tmp_path, monkeypatch):
    img = _block_image(tmp_path / "A01.jpg")
    (tmp_path / "A01.tiles.json").write_text(json.dumps({"P6G_T000062": [0, 0]}))
    assert detect._layout_for(img) == {"P6G_T000062": [0, 0]}
    assert detect._layout_for(tmp_path / "B02.jpg") == {}


def test_unknown_model_version_refused(tmp_path):
    img = _block_image(tmp_path / "A01.jpg")
    with pytest.raises(FileNotFoundError, match="no weights"):
        detect.detect(img, "v99")


@pytest.mark.skipif(not DEMO_BLOCK.exists(), reason="data/blocks/A01.jpg not stitched yet")
def test_real_demo_block_detections():
    dets = detect.detect(DEMO_BLOCK, "v0")
    assert isinstance(dets, Detections)
    assert dets.image == "blocks/A01.jpg"  # the path G-14's fallback reader consumes
    assert dets.image_size == (1920, 1920)
    assert len(dets.detections) > 0
    assert {d.tile_id for d in dets.detections} <= set(json.loads(
        (config.BLOCKS_DIR / "A01.tiles.json").read_text())["tiles"])



def _iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    return w * h / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - w * h)


@pytest.mark.skipif(not (DEMO_BLOCK.exists() and (config.MODELS_DIR / "v1" / "weights.pt").exists()),
                    reason="needs data/blocks/A01.jpg and models/v1")
def test_one_class_per_crown():
    # without NMS across classes, v1 put a ganoderma 0.51 and a healthy 0.27 box on one crown of the
    # demo block, and the store would import them as two palms
    ds = detect.detect(DEMO_BLOCK, "v1").detections
    assert not [(a.det_id, b.det_id) for i, a in enumerate(ds) for b in ds[i + 1:]
                if a.cls != b.cls and _iou(a.bbox, b.bbox) > config.NMS_IOU]


# G-27: the cost rule (model doc §9)
G, H = detect.GANODERMA, detect.HEALTHY
CROWN = [100.0, 100.0, 300.0, 300.0]


def test_two_classes_on_one_crown_follow_t():
    boxes = [CROWN, [105.0, 100.0, 305.0, 300.0]], [0.745, 0.259], [H, G]
    (c,) = detect.crowns(*boxes, 0.20)
    assert (c.cls, c.conf, c.s_g, c.s_h, c.bbox) == ("ganoderma", 0.259, 0.259, 0.745, CROWN)
    (c,) = detect.crowns(*boxes, 0.30)
    assert (c.cls, c.conf) == ("healthy", 0.745)


def test_one_class_only_and_separate_crowns():
    (c,) = detect.crowns([CROWN], [0.8], [H], 0.2)
    assert (c.cls, c.s_g) == ("healthy", 0.0)
    cs = detect.crowns([CROWN, [400.0, 100.0, 600.0, 300.0]], [0.8, 0.6], [H, G], 0.2)
    assert [c.cls for c in cs] == ["healthy", "ganoderma"]


def test_crown_under_min_conf_is_dropped():
    assert detect.crowns([CROWN, CROWN], [config.MIN_CONF - 0.01, 0.1], [H, G], 0.05) == []


def test_cost_rule_without_t_refused(tmp_path, monkeypatch):
    (tmp_path / "v7").mkdir()
    (tmp_path / "v7" / "metrics.json").write_text("{}")
    monkeypatch.setattr(config, "MODELS_DIR", tmp_path)
    with pytest.raises(ValueError, match="v7 has no t_ganoderma"):
        detect.t_ganoderma("v7")


V1 = config.MODELS_DIR / "v1"
EVAL_TILE = config.DATA_DIR / "yolo" / "images" / "eval" / "P6G_T000073.png"


@pytest.mark.skipif(not (EVAL_TILE.exists() and (V1 / "metrics.json").exists()
                         and "t_ganoderma" in (V1 / "metrics.json").read_text()),
                    reason="needs eval tile P6G_T000073 and models/v1 rescored with t_ganoderma")
def test_detect_and_scorer_agree_under_cost(monkeypatch):
    monkeypatch.setattr(config, "DECISION_RULE", "cost")
    t = detect.t_ganoderma("v1")
    ds = detect.detect(EVAL_TILE, "v1").detections
    scorer = detect.crowns(*detect.predict_boxes(detect._load("v1"), EVAL_TILE, config.TILE_PX), t)
    assert [(d.bbox, d.cls) for d in ds] == [(tuple(c.bbox), c.cls) for c in scorer]
    assert ds


def test_cache_file_is_per_rule(tmp_path, monkeypatch):
    img = _block_image(tmp_path / "A01.jpg")
    assert detect.cache_path(img).name == f"{_sha(img)}.json"  # argmax keeps the name G-14's fallback reads
    monkeypatch.setattr(config, "DECISION_RULE", "cost")
    assert detect.cache_path(img).name == f"{_sha(img)}.cost.json"
