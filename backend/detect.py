"""Detection behind one function (spine AD-2). Owner: M1, implemented in G-13."""
import functools
import hashlib
import json
import logging
import os
from dataclasses import dataclass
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
GANODERMA, HEALTHY = 0, 1  # class indices in ml/ganoloop.yaml
# loaded once per version: loading takes seconds on CPU. Retrains write a NEW
# version dir (G-19, like models/v1), never overwrite one in place, so the
# cache never serves stale weights.
_models: dict[str, object] = {}


def _load(model_version: str):
    weights = config.MODELS_DIR / model_version / "weights.pt"
    if not weights.exists():
        raise FileNotFoundError(f"no weights for model version {model_version}: {weights}")
    # one instance per rule: ultralytics reuses the last call's predictor when none is named, so an argmax
    # predict on an instance that ran the cost rule's predictor would silently run that one
    key = f"{model_version}:{config.DECISION_RULE}"
    if key not in _models:
        from ultralytics import YOLO  # here, not at module top: the app starts without torch loaded

        _models[key] = YOLO(str(weights))
    return _models[key]


def sha256(path: Path) -> str:
    """The cache key and the layout guard: one hash of the image bytes."""
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def cache_path(image_path: Path) -> Path:
    """data/cache/<sha>.json, or <sha>.cost.json under the cost rule: a rule switch never serves the other's survey."""
    suffix = "" if config.DECISION_RULE == "argmax" else f".{config.DECISION_RULE}"
    return config.CACHE_DIR / f"{sha256(image_path)}{suffix}.json"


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


@dataclass
class Crown:
    bbox: list[float]
    s_g: float  # best ganoderma score among the crown's boxes, 0 when it has none
    s_h: float
    cls: str
    conf: float  # the chosen class's score


def crowns(xyxy, conf, cls, t_ganoderma: float) -> list[Crown]:
    """The cost rule (model doc §9.2, §9.4): one crown per group of overlapping boxes, ganoderma when s_g >= T.

    Takes class-aware, multi-label boxes. Each box, highest score first, seeds a crown and takes the other
    class's best unassigned box with IoU >= NMS_IOU. The crown keeps the seed's box. MIN_CONF gates crown
    presence here and nowhere else.
    """
    order = sorted(range(len(conf)), key=lambda i: -float(conf[i]))
    used, out = set(), []
    for i in order:
        if i in used:
            continue
        used.add(i)
        scores = {int(cls[i]): float(conf[i])}
        for j in order:
            if j not in used and int(cls[j]) not in scores and _iou(xyxy[i], xyxy[j]) >= config.NMS_IOU:
                used.add(j)
                scores[int(cls[j])] = float(conf[j])
        s_g, s_h = scores.get(GANODERMA, 0.0), scores.get(HEALTHY, 0.0)
        if max(s_g, s_h) < config.MIN_CONF:
            continue
        g = s_g >= t_ganoderma
        out.append(Crown([float(v) for v in xyxy[i]], s_g, s_h, "ganoderma" if g else "healthy", s_g if g else s_h))
    return out


def _iou(a, b) -> float:
    w = max(0.0, min(float(a[2]), float(b[2])) - max(float(a[0]), float(b[0])))
    h = max(0.0, min(float(a[3]), float(b[3])) - max(float(a[1]), float(b[1])))
    union = (float(a[2]) - float(a[0])) * (float(a[3]) - float(a[1])) \
        + (float(b[2]) - float(b[0])) * (float(b[3]) - float(b[1])) - w * h
    return w * h / union if union > 0 else 0.0


@functools.cache  # one class: ultralytics rebuilds its predictor whenever the class differs
def _multi_label_predictor():
    from ultralytics.models.yolo.detect import DetectionPredictor
    from ultralytics.utils import nms

    class MultiLabel(DetectionPredictor):
        # predict() keeps only each anchor's best class, so a crown called healthy never shows its ganoderma
        # score. val() keeps every class above conf (multi_label=True); this does the same, per class.
        def postprocess(self, preds, img, orig_imgs, **kwargs):
            preds = nms.non_max_suppression(preds, self.args.conf, self.args.iou, agnostic=False,
                                            multi_label=True, max_det=self.args.max_det)
            if not isinstance(orig_imgs, list):
                from ultralytics.utils import ops
                orig_imgs = ops.convert_torch2numpy_batch(orig_imgs)[..., ::-1]
            return self.construct_results(preds, img, orig_imgs, **kwargs)

    return MultiLabel


def predict_boxes(model, image_path: Path, imgsz: int) -> tuple[list, list, list]:
    """The one predict call behind the cost rule, shared by detect() and the scorer: (xyxy, conf, cls) for crowns()."""
    result = model.predict(source=str(image_path), imgsz=imgsz, conf=config.CROWN_SCORE_FLOOR, iou=config.NMS_IOU,
                           predictor=_multi_label_predictor(), verbose=False)[0]
    names = [CLASS_NAMES[result.names[int(c)]] for c in result.boxes.cls]
    cls = [GANODERMA if n == "ganoderma" else HEALTHY for n in names]
    return result.boxes.xyxy.tolist(), result.boxes.conf.tolist(), cls


def t_ganoderma(model_version: str) -> float:
    """The version's fitted cost-rule threshold, from its metrics.json (spine AD-7: it lives with the weights)."""
    record = json.loads((config.MODELS_DIR / model_version / "metrics.json").read_text())
    if "t_ganoderma" not in record:
        raise ValueError(f"{model_version} has no t_ganoderma: run `python ml/rescore.py {model_version} \"...\"`")
    return float(record["t_ganoderma"])


def detect(image_path: Path, model_version: str) -> Detections:
    """Run the detector for `model_version` on a block image (spine AD-2, model doc §5.3).

    Boxes are in the block image's pixels. Each detection carries the tile it
    falls in (`tile_id`, `tile_xy`). Crowns scoring below config.MIN_CONF on both classes are
    dropped; under the "cost" rule a ganoderma crown's own conf can sit below it (model doc §9.2).
    The result is also written to cache_file(image_path), the fallback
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
    if config.DECISION_RULE == "cost":
        t = t_ganoderma(model_version)  # before predicting: a version without T fails fast
        found = [(c.bbox, c.cls, c.conf) for c in crowns(*predict_boxes(model, image_path, imgsz), t)]
    else:  # "argmax"
        result = model.predict(source=str(image_path), imgsz=imgsz, conf=config.MIN_CONF,
                               iou=config.NMS_IOU, agnostic_nms=config.NMS_AGNOSTIC, verbose=False)[0]
        found = []
        for i in range(len(result.boxes)):
            name = result.names[int(result.boxes.cls[i])]
            if name not in CLASS_NAMES:
                raise ValueError(f"unexpected class name {name} from {model_version}")
            found.append(([float(v) for v in result.boxes.xyxy[i]], CLASS_NAMES[name], float(result.boxes.conf[i])))

    block_id = image_path.stem
    layout = _layout_for(image_path)
    detections = []
    for i, ((x1, y1, x2, y2), cls, conf) in enumerate(found):
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        tile_id, tile_xy = _tile(block_id, cx, cy, layout)
        detections.append({"det_id": f"d{i + 1:04d}", "bbox": [x1, y1, x2, y2], "cx": cx, "cy": cy,
                           "class": cls, "conf": conf,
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
    cache_file = cache_path(image_path)
    tmp = cache_file.with_name(cache_file.name + ".tmp")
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
