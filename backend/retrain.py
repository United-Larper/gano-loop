"""Retraining behind one function (spine AD-7, AD-8, model doc §7), and the eval scorer every version shares.

Ultralytics is imported inside the functions so the app can import this module cheaply.
"""
import json
import os
import shutil
import statistics
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from backend import config
from backend.config import MIN_CONF, NMS_AGNOSTIC, NMS_IOU
from backend.contracts import ModelVersion

ROOT = config.ROOT
DATA = "ml/ganoloop.yaml"  # relative: ganoloop.yaml's `path: data/yolo` resolves from the repo root
SPLITS = ROOT / "ml" / "splits.json"
GANODERMA = 0  # class index in ml/ganoloop.yaml
RECALL_TARGET = 0.80
_running = threading.Lock()  # overlapping runs would share a version name, its staging and its temp folder


def next_version(models_dir: Path) -> str:
    """v{highest existing + 1}; hidden temp folders (.v1.tmp) are not versions."""
    nums = [int(p.name[1:]) for p in models_dir.iterdir()
            if p.is_dir() and p.name.startswith("v") and p.name[1:].isdigit()]
    return f"v{max(nums, default=-1) + 1}"


def retrain(from_version: str, labels_dir: Path) -> ModelVersion:
    """Fine-tune `from_version` on the train set plus the field-check labels in `labels_dir`.

    Each `labels_dir/<tile_id>.txt` holds one demo tile's YOLO labels. Writes a new, never-modified
    models/<version>/ with weights.pt and metrics.json scored on the eval split, and returns it.
    """
    if not _running.acquire(blocking=False):
        raise RuntimeError("a retrain is already running")
    try:
        return _retrain(from_version, labels_dir)
    finally:
        _running.release()


def _retrain(from_version: str, labels_dir: Path) -> ModelVersion:
    models_dir = config.MODELS_DIR
    v = next_version(models_dir)
    out = models_dir / v
    if out.exists():
        raise FileExistsError(f"{out} already exists: versions are written once")
    base = models_dir / from_version / "weights.pt"
    if not base.is_file():
        raise FileNotFoundError(f"{base} is missing")
    tile_ids = sorted(p.stem for p in Path(labels_dir).glob("*.txt"))
    if not tile_ids:
        raise ValueError(f"no label files in {labels_dir}")
    demo = set(json.loads(SPLITS.read_text())["demo"])
    if foreign := [t for t in tile_ids if t not in demo]:  # AD-8: eval and val tiles never enter training
        raise ValueError(f"not demo tiles, refused: {foreign}")

    staged = stage(v, tile_ids, Path(labels_dir))
    data_yaml = staged / "data.yaml"
    names = _class_names()
    data_dir = config.DATA_DIR
    data_yaml.write_text(json.dumps({  # JSON is valid YAML
        "path": data_dir.as_posix(),
        "train": ["yolo/images/train", (staged / "images").relative_to(data_dir).as_posix()],
        "val": "yolo/images/val",
        "test": "yolo/images/eval",
        "names": names,
    }, indent=1))

    import torch
    import ultralytics
    from ultralytics import YOLO

    start = time.monotonic()
    model = YOLO(str(base))
    model.train(data=str(data_yaml), project=str(ROOT / "runs"), name=v, exist_ok=True, **config.RETRAIN_RECIPE)
    wall_s = round(time.monotonic() - start)
    trainer = model.trainer

    tmp = models_dir / f".{v}.tmp"  # renamed last, so a crash never leaves a version G-20 could activate
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir()
    shutil.copy2(trainer.best, tmp / "weights.pt")
    record = score(tmp / "weights.pt", v, tmp, {
        "from_version": from_version,
        "label_tiles": tile_ids,
        "repeat": config.RETRAIN_REPEAT,
        "optimizer": type(trainer.optimizer).__name__,
        "epochs_run": trainer.epoch + 1,
        "device": f"{trainer.device} ({torch.cuda.get_device_name(0)})" if torch.cuda.is_available()
                  else str(trainer.device),
        "wall_time_s": wall_s,
        "recipe": config.RETRAIN_RECIPE,
        "ultralytics": ultralytics.__version__,
        "torch": torch.__version__,
    })
    tmp.rename(out)  # fails if `out` appeared meanwhile: versions are never overwritten
    return ModelVersion.model_validate(record)


def stage(v: str, tile_ids: list[str], labels_dir: Path) -> Path:
    """Copy each demo tile and its labels RETRAIN_REPEAT times into data/retrain/<v>/, under distinct names."""
    staged = config.DATA_DIR / "retrain" / v
    shutil.rmtree(staged, ignore_errors=True)  # leftovers of a crashed run
    (staged / "images").mkdir(parents=True)
    (staged / "labels").mkdir()
    for t in tile_ids:
        image = config.DATA_DIR / "yolo" / "images" / "demo" / f"{t}.png"
        if not image.is_file():
            raise FileNotFoundError(f"{image} is missing: run `python ml/convert_coco.py` first")
        for i in range(config.RETRAIN_REPEAT):  # distinct names, so the repeats aren't dropped as duplicates
            shutil.copy2(image, staged / "images" / f"{t}_{i}.png")
            shutil.copy2(labels_dir / f"{t}.txt", staged / "labels" / f"{t}_{i}.txt")
    return staged


def _class_names() -> dict:
    import yaml  # an ultralytics dependency

    return yaml.safe_load((ROOT / DATA).read_text())["names"]


def ganoderma_row(box) -> int:
    # the curves have one row per class present in the labels, in ap_class_index order
    return list(box.ap_class_index).index(GANODERMA)


def score(weights: Path, version: str, out: Path, train_info: dict) -> dict:
    """Check MIN_CONF on val, score eval, write out/metrics.json, and return the record."""
    import numpy as np
    from ultralytics import YOLO

    # ponytail: chdir is process-wide; harmless while the app also runs from the repo root
    os.chdir(ROOT)
    model = YOLO(str(weights))
    # rect=False: val() otherwise letterboxes each 640 tile to 672 (pad 0.5), an input detect() never sees,
    # and v0's borderline ganoderma boxes crossed MIN_CONF only under that padding (eval recall 1.00 vs 0.82)
    common = dict(data=DATA, imgsz=640, batch=16, iou=NMS_IOU, agnostic_nms=NMS_AGNOSTIC, rect=False,  # v0's imgsz, batch
                  plots=False, project=str(ROOT / "runs"), name=f"{version}_score", exist_ok=True)

    val = model.val(split="val", **common).box
    val_recall = float(np.interp(MIN_CONF, val.px, val.r_curve[ganoderma_row(val)]))

    sweep = model.val(split="test", **common).box  # AP50 and mAP50 over the whole confidence sweep
    at_op = model.val(split="test", conf=MIN_CONF, **common).box  # only detections the app would keep
    op_row = ganoderma_row(at_op)
    # with every detection >= MIN_CONF, the curves at px = 0 hold recall and precision over all of them
    argmax = {
        "ganoderma_recall": round(float(at_op.r_curve[op_row][0]), 4),
        "ganoderma_precision": round(float(at_op.p_curve[op_row][0]), 4),
        "ganoderma_ap50": round(float(sweep.all_ap[ganoderma_row(sweep), 0]), 4),
        "map50": round(float(sweep.map50), 4),
    }
    cost_metrics, cost_info = cost_rule(model, argmax)
    by_rule = {"argmax": argmax, "cost": {**cost_metrics, "ap50_map50": "threshold-free, from val(): same as argmax"}}
    metrics = argmax if config.DECISION_RULE == "argmax" else cost_metrics
    record = {
        "version": version,
        "weights": f"models/{version}/weights.pt",
        "metrics": metrics,
        "decision_rule": config.DECISION_RULE,
        "metrics_by_rule": by_rule,
        **cost_info,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        # extra keys, ignored by contracts.ModelVersion
        "scored_on": "eval",
        "n_eval_tiles": len(list((config.DATA_DIR / "yolo" / "images" / "eval").glob("*.png"))),
        "map50_95": round(float(sweep.map), 4),
        "min_conf": MIN_CONF,
        "nms_iou": NMS_IOU,
        "nms_agnostic": NMS_AGNOSTIC,
        "min_conf_rule": f"fixed at {MIN_CONF} before training; checked on val (ganoderma recall >= {RECALL_TARGET}, IoU 0.5); never tuned on eval",
        "min_conf_note": None if val_recall >= RECALL_TARGET else
            f"val ganoderma recall at MIN_CONF is {val_recall:.3f}, under the {RECALL_TARGET} target",
        "val_ganoderma_recall_at_min_conf": round(val_recall, 4),
        **train_info,
    }
    (out / "metrics.json").write_text(json.dumps(record, indent=1) + "\n")
    print(json.dumps(metrics, indent=1))
    print(f"MIN_CONF = {MIN_CONF}  (val ganoderma recall {val_recall:.3f}, target {RECALL_TARGET})")
    print(f"cost rule: T = {cost_info['t_ganoderma']} at r = {config.COST_RATIO}: {cost_metrics}")
    return record


T_GRID = [round(0.05 + 0.01 * k, 2) for k in range(56)]  # 0.05 .. 0.60 (model doc §9.3)


def fit_t(curve: list[tuple[float, int, int]], r: float) -> float:
    """The median of the grid values whose cost r·FN + FP is within 5% of the minimum (model doc §9.3)."""
    costs = [(t, r * fn + fp) for t, fn, fp in curve]
    low = min(c for _, c in costs)
    return statistics.median_low([t for t, c in costs if c <= low * 1.05])


def _gt_ganoderma(split: str, tile: str) -> list[list[float]]:
    """Ganoderma ground-truth boxes of one 640 tile, in pixels."""
    f = config.DATA_DIR / "yolo" / "labels" / split / f"{tile}.txt"
    rows = [line.split() for line in f.read_text().splitlines() if line.strip()] if f.exists() else []
    s = config.TILE_PX
    return [[(float(x) - float(w) / 2) * s, (float(y) - float(h) / 2) * s,
             (float(x) + float(w) / 2) * s, (float(y) + float(h) / 2) * s]
            for c, x, y, w, h in rows if int(c) == GANODERMA]


def _count(tiles: list[tuple[list, list]], t: float) -> tuple[int, int, int]:
    """TP, FP, FN for ganoderma at T: IoU >= 0.5 to an unmatched ganoderma GT, highest conf first (model doc §6)."""
    from backend.detect import _iou, crowns

    tp = fp = fn = 0
    for boxes, gt in tiles:
        flagged = sorted((c for c in crowns(*boxes, t) if c.cls == "ganoderma"), key=lambda c: -c.conf)
        free = list(gt)
        for c in flagged:
            best = max(free, key=lambda g: _iou(c.bbox, g), default=None)
            if best is not None and _iou(c.bbox, best) >= 0.5:
                free.remove(best)
                tp += 1
            else:
                fp += 1
        fn += len(free)
    return tp, fp, fn


def cost_rule(model, argmax: dict) -> tuple[dict, dict]:
    """Fit T on val for COST_RATIO and score eval at T through detect()'s own crowns() path (model doc §9.3, §9.4).

    Returns the cost rule's metrics and the extra metrics.json keys. AP50 and mAP50 are copied from the val() sweep:
    they cover every threshold, so T doesn't change them.
    """
    from backend.detect import predict_boxes

    def tiles(split):
        return [(predict_boxes(model, p, config.TILE_PX), _gt_ganoderma(split, p.stem))
                for p in sorted((config.DATA_DIR / "yolo" / "images" / split).glob("*.png"))]

    val, ev = tiles("val"), tiles("eval")
    curve = [(t, fn, fp) for t in T_GRID for _, fp, fn in [_count(val, t)]]

    def at(r):
        t = fit_t(curve, r)
        tp, fp, fn = _count(ev, t)
        vtp, _, vfn = _count(val, t)
        return t, {"ganoderma_recall": round(tp / (tp + fn), 4) if tp + fn else None,
                   "ganoderma_precision": round(tp / (tp + fp), 4) if tp + fp else None,
                   "false_alarms": fp, "val_ganoderma_recall": round(vtp / (vtp + vfn), 4) if vtp + vfn else None}

    t, live = at(config.COST_RATIO)
    metrics = {"ganoderma_recall": live["ganoderma_recall"], "ganoderma_precision": live["ganoderma_precision"],
               "ganoderma_ap50": argmax["ganoderma_ap50"], "map50": argmax["map50"]}
    info = {
        "t_ganoderma": t,
        "cost_ratio": config.COST_RATIO,
        "cost_rule_note": "recall and precision from crowns() at t_ganoderma; ap50 and map50 are threshold-free, from val()"
            + ("" if (live["val_ganoderma_recall"] or 0) >= RECALL_TARGET else
               f"; val ganoderma recall at T is {live['val_ganoderma_recall']}, under the {RECALL_TARGET} target"),
        "cost_eval_false_alarms": live["false_alarms"],
        "val_ganoderma_recall_at_t": live["val_ganoderma_recall"],
        "val_cost_curve": [[t_, fn, fp, config.COST_RATIO * fn + fp] for t_, fn, fp in curve],  # T, FN, FP, cost
        "cost_sensitivity": {str(r): {"t_ganoderma": t_, **m} for r in (2, 5, 10, 20) for t_, m in [at(r)]},
    }
    return metrics, info
