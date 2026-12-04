"""Pre-run v1: one retrain cycle on simulated field labels (model doc §7.2, spine AD-7).

    python ml/prerun_v1.py      # needs data/yolo/ from `python ml/convert_coco.py`, and the GPU

The "gang's" answers are the dataset's own labels for the 9 demo tiles, as if every palm was checked.
Writes models/v1/ once; the app ships it so the live retrain can be cut (cut-order item 2).
"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # `python -I ml/prerun_v1.py` doesn't put the repo root on the path
from backend.retrain import retrain  # noqa: E402

LIVE_BOUND_S = 300  # spine: the live retrain has to finish in 5 min


def main() -> None:
    if (ROOT / "models" / "v1").exists():
        sys.exit("models/v1 already exists: it is written once. Delete it by hand to pre-run again.")
    start = time.monotonic()
    v1 = retrain("v0", ROOT / "data" / "yolo" / "labels" / "demo")
    total = round(time.monotonic() - start)

    v0 = json.loads((ROOT / "models" / "v0" / "metrics.json").read_text())["metrics"]
    new = v1.metrics.model_dump()
    print(f"\n{v1.version}: {total} s end to end (train + score)"
          f"{'' if total <= LIVE_BOUND_S else f', over the {LIVE_BOUND_S} s live bound: show the pre-run v1'}")
    print(f"{'eval metric':<22}{'v0':>8}{v1.version:>8}")
    for k in ("ganoderma_recall", "ganoderma_precision", "ganoderma_ap50", "map50"):
        print(f"{k:<22}{v0[k]:>8.4f}{new[k]:>8.4f}")


if __name__ == "__main__":
    main()
