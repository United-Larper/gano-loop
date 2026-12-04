"""Train detector v0, check MIN_CONF on val and score it on eval (model doc §5.2 and §6, spine AD-7, AD-8).

    python ml/train_v0.py      # needs data/yolo/ from `python ml/convert_coco.py`

Fine-tunes yolo26n.pt (yolo11n.pt if YOLO26 won't load) on train, early-stopping on val.
MIN_CONF is backend/config.py's value, fixed at 0.25 before training: it is checked on val (ganoderma recall >= 0.80), never tuned.
Recall and precision are scored on eval at MIN_CONF; AP50 and mAP50 over the full confidence sweep.
Writes models/v0/weights.pt and models/v0/metrics.json once: a rerun refuses to overwrite them.
Ultralytics' own run output goes to runs/ and stays local. Offline only: the app never imports this.
"""
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # `python -I ml/train_v0.py` doesn't put the repo root on the path
from backend.retrain import DATA, score  # noqa: E402  the scorer every version shares
OUT = ROOT / "models" / "v0"
# MIN_CONF stays fixed: "highest conf with val recall >= 0.80" picked 0.819, on the cliff where
# this model's confidences bunch up, and eval recall there fell to 0.43.
RECIPE = dict(imgsz=640, epochs=80, patience=20, batch=16, flipud=0.5, fliplr=0.5,
              seed=0, deterministic=True, cache="disk")  # §5.2; batch 16 for the 6 GB RTX 4050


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
    score(weights, "v0", OUT, record)


if __name__ == "__main__":
    main()
