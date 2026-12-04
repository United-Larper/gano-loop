"""Stitch the 9 frozen demo tiles into the demo block image (G-13, G-03's finding on issue #4).

    python ml/stitch_demo.py    # from the repo root; needs data/yolo/ from convert_coco.py

Lays the demo tiles from ml/splits.json 3x3, sorted, row-major, into
data/blocks/A01.jpg (1920x1920, the fixture's shape) and writes
data/blocks/A01.tiles.json, which detect() reads to name each palm's source
tile. The dataset withholds tile positions, so the arrangement is ours; the
pitch says the layout is arranged. Offline only: the app never imports this.
"""
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # `python -I ml/stitch_demo.py` doesn't put the repo root on the path
from backend.config import TILE_PX  # noqa: E402  the one place 640 lives

BLOCK = "A01"
GRID = 3  # 9 tiles: sqrt(9); the same shape as the fixture


def main() -> None:
    demo = json.loads((ROOT / "ml" / "splits.json").read_text())["demo"]
    if len(demo) != GRID * GRID:
        raise SystemExit(f"expected {GRID * GRID} demo tiles in ml/splits.json, found {len(demo)}")
    src = ROOT / "data" / "yolo" / "images" / "demo"
    missing = [t for t in demo if not (src / f"{t}.png").exists()]
    if missing:
        raise SystemExit(f"demo tiles missing from {src}: {', '.join(missing)}; run ml/convert_coco.py first")

    canvas = Image.new("RGB", (TILE_PX * GRID, TILE_PX * GRID))
    layout = {}
    # sorted(): the layout is reproducible even if splits.json is ever regenerated
    for i, tile_id in enumerate(sorted(demo)):
        row, col = divmod(i, GRID)
        x, y = col * TILE_PX, row * TILE_PX
        canvas.paste(Image.open(src / f"{tile_id}.png"), (x, y))
        layout[tile_id] = [x, y]

    out = ROOT / "data" / "blocks"
    out.mkdir(parents=True, exist_ok=True)
    canvas.save(out / f"{BLOCK}.jpg", quality=92)
    # the sha binds the layout to these exact bytes: detect() ignores the layout
    # when a different image is later saved under the same block id (PR #36 review)
    (out / f"{BLOCK}.tiles.json").write_text(json.dumps(
        {"image_sha256": hashlib.sha256((out / f"{BLOCK}.jpg").read_bytes()).hexdigest(),
         "tiles": layout}, indent=1) + "\n")
    print(f"{out / (BLOCK + '.jpg')} ({TILE_PX * GRID}x{TILE_PX * GRID}) + {BLOCK}.tiles.json")
    print(json.dumps(layout))


if __name__ == "__main__":
    main()
