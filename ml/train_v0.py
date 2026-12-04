"""Train detector v0, check MIN_CONF on val and score it on eval (model doc §5.2 and §6, spine AD-7, AD-8).

    python ml/train_v0.py      # needs data/yolo/ from `python ml/convert_coco.py`

Fine-tunes yolo26n.pt (yolo11n.pt if YOLO26 won't load) on train, early-stopping on val.
MIN_CONF is backend/config.py's value, fixed at 0.25 before training: it is checked on val (ganoderma recall >= 0.80), never tuned.
Recall and precision are scored on eval at MIN_CONF; AP50 and mAP50 over the full confidence sweep.
Writes models/v0/weights.pt and models/v0/metrics.json once: a rerun refuses to overwrite them.
Ultralytics' own run output goes to runs/ and stays local. Offline only: the app never imports this.
"""
import json
import os
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # `python -I ml/train_v0.py` doesn't put the repo root on the path
from backend.config import MIN_CONF, NMS_IOU  # noqa: E402  the app's thresholds: scored at the values the app uses
DATA = "ml/ganoloop.yaml"
OUT = ROOT / "models" / "v0"
RECALL_TARGET = 0.80
# MIN_CONF stays fixed: "highest conf with val recall >= 0.80" picked 0.819, on the cliff where
# this model's confidences bunch up, and eval recall there fell to 0.43.
GANODERMA = 0  # class index in ml/ganoloop.yaml
RECIPE = dict(imgsz=640, epochs=80, patience=20, batch=16, flipud=0.5, fliplr=0.5,
              seed=0, deterministic=True, cache="disk")  # §5.2; batch 16 for the 6 GB RTX 4050


def ganoderma_row(box) -> int:
    # the curves have one row per class present in the labels, in ap_class_index order
    return list(box.ap_class_index).index(GANODERMA)


def main() -> None:
    os.chdir(ROOT)  # ganoloop.yaml's `path: data/yolo` is relative to the repo root
    if OUT.exists():
        sys.exit(f"{OUT} already exists: v0 is written once. Delete it by hand to retrain.")
    if not (ROOT / "data" / "yolo" / "images" / "train").is_dir():
        sys.exit("data/yolo/images/train is missing: run `python ml/convert_coco.py` first.")

    import torch
    import ultralytics
    from ultralytics import YOLO

    base, base_note = "yolo26n.pt", None
    try:
        model = YOLO(base)
    except Exception as e:  # older ultralytics, or the weights won't download
        base_note = f"yolo26n.pt failed to load ({type(e).__name__}: {e}); fell back to yolo11n.pt"
        print(base_note)
        base, model = "yolo11n.pt", YOLO("yolo11n.pt")

    start = time.monotonic()
    model.train(data=DATA, project=str(ROOT / "runs"), name="v0", **RECIPE)
    wall_s = round(time.monotonic() - start)
    trainer = model.trainer

    OUT.mkdir(parents=True)
    weights = OUT / "weights.pt"
    shutil.copy2(trainer.best, weights)
    record = {
        "base_model": base,
        "base_model_note": base_note,
        "optimizer": type(trainer.optimizer).__name__,
        "epochs_run": trainer.epoch + 1,
        "best_epoch": trainer.stopper.best_epoch,  # the stopper already counts from 1
        "device": f"{trainer.device} ({torch.cuda.get_device_name(0)})" if torch.cuda.is_available()
                  else str(trainer.device),
        "wall_time_s": wall_s,
        "recipe": RECIPE,
        "ultralytics": ultralytics.__version__,
        "torch": torch.__version__,
    }
    score(weights, record)


def score(weights: Path, train_info: dict) -> None:
    """Check MIN_CONF on val, score eval, write metrics.json next to the weights."""
    from ultralytics import YOLO

    os.chdir(ROOT)  # ganoloop.yaml's `path: data/yolo` is relative to the repo root
    model = YOLO(str(weights))
    common = dict(data=DATA, imgsz=RECIPE["imgsz"], batch=RECIPE["batch"], iou=NMS_IOU,
                  plots=False, project=str(ROOT / "runs"), name="v0_score", exist_ok=True)

    val = model.val(split="val", **common).box
    val_recall = float(np.interp(MIN_CONF, val.px, val.r_curve[ganoderma_row(val)]))

    sweep = model.val(split="test", **common).box  # AP50 and mAP50 over the whole confidence sweep
    at_op = model.val(split="test", conf=MIN_CONF, **common).box  # only detections the app would keep
    op_row = ganoderma_row(at_op)
    # with every detection >= MIN_CONF, the curves at px = 0 hold recall and precision over all of them
    metrics = {
        "ganoderma_recall": round(float(at_op.r_curve[op_row][0]), 4),
        "ganoderma_precision": round(float(at_op.p_curve[op_row][0]), 4),
        "ganoderma_ap50": round(float(sweep.all_ap[ganoderma_row(sweep), 0]), 4),
        "map50": round(float(sweep.map50), 4),
    }
    record = {
        "version": "v0",
        "weights": "models/v0/weights.pt",
        "metrics": metrics,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        # extra keys, ignored by contracts.ModelVersion
        "scored_on": "eval",
        "n_eval_tiles": len(list((ROOT / "data" / "yolo" / "images" / "eval").glob("*.png"))),
        "map50_95": round(float(sweep.map), 4),
        "min_conf": MIN_CONF,
        "nms_iou": NMS_IOU,
        "min_conf_rule": f"fixed at {MIN_CONF} before training; checked on val (ganoderma recall >= {RECALL_TARGET}, IoU 0.5); never tuned on eval",
        "min_conf_note": None if val_recall >= RECALL_TARGET else
            f"val ganoderma recall at MIN_CONF is {val_recall:.3f}, under the {RECALL_TARGET} target",
        "val_ganoderma_recall_at_min_conf": round(val_recall, 4),
        **train_info,
    }
    (OUT / "metrics.json").write_text(json.dumps(record, indent=1) + "\n")
    print(json.dumps(metrics, indent=1))
    print(f"MIN_CONF = {MIN_CONF}  (val ganoderma recall {val_recall:.3f}, target {RECALL_TARGET})")


if __name__ == "__main__":
    main()
