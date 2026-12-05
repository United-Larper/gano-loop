"""Reset the demo to its start state, in one command (G-14, spine Structural seed).

    python -m backend.seed    # from the repo root, before every rehearsal and the pitch

Deletes data/ganoloop.db (and its -journal/-wal/-shm siblings), so the next
upload re-imports survey 1 live (INV-3: the demo runs the real loop, it does
not depend on preloaded state). Verifies the start-of-demo state: the active
model's weights, the demo block image, and that the block still is the image
the committed tile layout was stitched from. Leaves data/cache/ alone -- it
is the AD-2 fallback, not demo state.

Also sets the active model back to config.ACTIVE_MODEL (v0): a retrain
switches it at runtime through config.ACTIVE_MODEL_FILE, which is deleted here.
"""
import json

from backend import config, detect, models


def main() -> None:
    removed = False
    for suffix in ("", "-journal", "-wal", "-shm"):
        db = config.DB_PATH.with_name(config.DB_PATH.name + suffix)
        if db.exists():
            try:
                db.unlink()
            except PermissionError:  # Windows: the running app holds the file
                raise SystemExit(f"cannot delete {db}: stop the app (uvicorn) first, then rerun")
            print(f"deleted {db}")
            removed = True
    if not removed:
        print(f"no {config.DB_PATH} to delete (already fresh)")

    config.ACTIVE_MODEL_FILE.unlink(missing_ok=True)
    active = models.active()
    weights = config.MODELS_DIR / active / "weights.pt"
    if not weights.exists():
        raise SystemExit(f"missing {weights}: the active model {active} cannot run")
    print(f"active model: {active} ({weights})")

    block = config.BLOCKS_DIR / "A01.jpg"
    layout_file = config.BLOCKS_DIR / "A01.tiles.json"
    for missing in (block, layout_file):
        if not missing.exists():
            raise SystemExit(f"missing {missing}: run `uv run --with-requirements requirements.txt "
                             f"python ml/convert_coco.py` then `python ml/stitch_demo.py` first")
    layout = json.loads(layout_file.read_text())
    if layout.get("image_sha256") != detect.sha256(block):
        # a different photo was saved as A01.jpg: the tile ids would silently be wrong
        raise SystemExit(f"{block} is not the image {layout_file} was stitched from: "
                         f"rerun `python ml/stitch_demo.py` (or restore the committed A01.jpg)")
    print(f"demo block: {block} (layout sha matches)")

    print("start the app:  uv run --with-requirements requirements.txt uvicorn backend.app:app")
    print("then upload the demo block at POST /api/blocks -- survey 1 runs live")


if __name__ == "__main__":
    main()
