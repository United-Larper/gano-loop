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
