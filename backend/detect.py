"""Detection behind one function (spine AD-2). Owner: M1, implemented in G-13."""
import hashlib
import json
import logging
import os
from pathlib import Path

from backend import config
from backend.contracts import Detections

logger = logging.getLogger(__name__)

# the model's class names map to the app's whatever the training data called them
CLASS_NAMES = {
    "ganoderma": "ganoderma",
    "ganoderma_affected_palm": "ganoderma",
    "healthy": "healthy",
    "survey_negative_normal_palm": "healthy",
}
# loaded once per version: loading takes seconds on CPU. Retrains write a NEW
# version dir (G-19, like models/v1), never overwrite one in place, so the
# cache never serves stale weights.
_models: dict[str, object] = {}


def _load(model_version: str):
    weights = config.MODELS_DIR / model_version / "weights.pt"
    if not weights.exists():
        raise FileNotFoundError(f"no weights for model version {model_version}: {weights}")
    if model_version not in _models:
        from ultralytics import YOLO  # here, not at module top: the app starts without torch loaded

        _models[model_version] = YOLO(str(weights))
    return _models[model_version]


def sha256(path: Path) -> str:
    """The cache key and the layout guard: one hash of the image bytes."""
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def _layout_for(image_path: Path) -> dict[str, list[int]]:
    """tile_id -> [x, y]: the stitched block's tile layout, when it applies.

    A layout file that records `image_sha256` applies only to the image it was
    stitched from: a different photo saved under the same block id gets no
    layout and falls back to grid naming (PR #36 review, carried to G-14).
    """
    layout_file = image_path.with_name(image_path.stem + ".tiles.json")
    if not layout_file.exists():
        return {}
    data = json.loads(layout_file.read_text())
    if "image_sha256" in data:
        return data["tiles"] if data["image_sha256"] == sha256(image_path) else {}
    return data  # old flat format, no sha recorded


def _tile(block_id: str, cx: float, cy: float, layout: dict[str, list[int]]) -> tuple[str, tuple[int, int]]:
    """The tile a palm at (cx, cy) belongs to: the layout's cell, else the 640-px grid."""
    for tile_id, (x, y) in layout.items():
        if x <= cx < x + config.TILE_PX and y <= cy < y + config.TILE_PX:
            return tile_id, (x, y)
    col, row = int(cx // config.TILE_PX), int(cy // config.TILE_PX)
    return f"{block_id}_r{row}c{col}", (col * config.TILE_PX, row * config.TILE_PX)


def detect(image_path: Path, model_version: str) -> Detections:
    """Run the detector for `model_version` on a block image (spine AD-2, model doc §5.3).

    Boxes are in the block image's pixels. Each detection carries the tile it
    falls in (`tile_id`, `tile_xy`). Detections below config.MIN_CONF are dropped.
    The result is also written to data/cache/<image_sha>.json, the fallback
    when detection fails or runs too slowly at demo time. G-14's reader must
    validate block_id and model_version inside that JSON before trusting it.
    """
    image_path = Path(image_path)
    from PIL import Image, ImageOps  # pillow ships with ultralytics

    # exif_transpose: ultralytics applies EXIF orientation to what it predicts,
    # so image_size must be the oriented size or boxes and size disagree
    width, height = ImageOps.exif_transpose(Image.open(image_path)).size
    model = _load(model_version)
    # §5.3: predict at the image's own size, rounded up to the network's stride
    # of 32 -- never downscaled to 640, so crowns keep their trained pixel scale
    # NMS at config.NMS_IOU and config.NMS_AGNOSTIC: the same values every scoring run uses (§5.3)
    imgsz = -(-max(width, height) // 32) * 32
    result = model.predict(source=str(image_path), imgsz=imgsz, conf=config.MIN_CONF,
                           iou=config.NMS_IOU, agnostic_nms=config.NMS_AGNOSTIC, verbose=False)[0]

    block_id = image_path.stem
    layout = _layout_for(image_path)
    detections = []
    boxes = result.boxes
    for i in range(len(boxes)):
        x1, y1, x2, y2 = (float(v) for v in boxes.xyxy[i])
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        cls = CLASS_NAMES.get(result.names[int(boxes.cls[i])])
        if cls is None:
            raise ValueError(f"unexpected class name {result.names[int(boxes.cls[i])]} from {model_version}")
        tile_id, tile_xy = _tile(block_id, cx, cy, layout)
        detections.append({"det_id": f"d{i + 1:04d}", "bbox": [x1, y1, x2, y2], "cx": cx, "cy": cy,
                           "class": cls, "conf": float(boxes.conf[i]),
                           "tile_id": tile_id, "tile_xy": list(tile_xy)})

    try:
        image = str(image_path.resolve().relative_to(config.DATA_DIR.resolve())).replace("\\", "/")
    except ValueError:  # outside data/: name only (tests)
        image = image_path.name
    dets = Detections.model_validate({
        "block_id": block_id, "image": image, "image_size": [width, height], "gsd_m": config.GSD_M,
        "model_version": model_version, "geotransform": None, "crs": None,  # AD-13: never derived
        "detections": detections,
    })
    cache_file = config.CACHE_DIR / f"{sha256(image_path)}.json"
    tmp = cache_file.with_suffix(".json.tmp")
    try:  # the cache is a fallback (AD-2): never a reason to fail a detection
        config.CACHE_DIR.mkdir(parents=True, exist_ok=True)
        tmp.write_text(dets.model_dump_json(by_alias=True))
        os.replace(tmp, cache_file)  # atomic: readers never see a partial file
    except OSError as e:
        logger.warning("detection cache write failed (%s): demo fallback missing for %s", e, image_path)
        try:
            tmp.unlink()
        except OSError:
            pass  # nothing to clean up, or the dir is unwritable anyway
    return dets
