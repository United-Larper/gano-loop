"""Detection behind one function (spine AD-2). Owner: M1, implemented in G-13."""
from pathlib import Path

from backend.contracts import Detections


def detect(image_path: Path, model_version: str) -> Detections:
    """Run the detector for `model_version` on a block image.

    Boxes are in the block image's pixels. Each detection carries the tile it
    falls in (`tile_id`, `tile_xy`). Detections below config.MIN_CONF are dropped.
    """
    raise NotImplementedError("detect() lands with G-13; use contracts/fixtures/detections.sample.json until then")
