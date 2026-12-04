"""Reset the demo to its start state, in one command (G-14, spine Structural seed).

    python -m backend.seed    # from the repo root, before every rehearsal and the pitch

Deletes data/ganoloop.db, so the next upload re-imports survey 1 live (INV-3:
the demo runs the real loop, it does not depend on preloaded state). Verifies
the start-of-demo state exists: the active model's weights and the demo block
image. Leaves data/cache/ alone -- it is the AD-2 fallback, not demo state.

ACTIVE_MODEL is v0, set in backend/config.py. When G-20 adds a runtime model
swap, this reset must also set the active model back to v0.
"""
from backend import config


def main() -> None:
    if config.DB_PATH.exists():
        config.DB_PATH.unlink()
        print(f"deleted {config.DB_PATH}")
    else:
        print(f"no {config.DB_PATH} to delete (already fresh)")

    weights = config.MODELS_DIR / config.ACTIVE_MODEL / "weights.pt"
    if not weights.exists():
        raise SystemExit(f"missing {weights}: the active model {config.ACTIVE_MODEL} cannot run")
    print(f"active model: {config.ACTIVE_MODEL} ({weights})")

    block = config.BLOCKS_DIR / "A01.jpg"
    if not block.exists():
        raise SystemExit(f"missing {block}: run `uv run --with-requirements requirements.txt "
                         f"python ml/convert_coco.py` then `python ml/stitch_demo.py` first")
    layout = config.BLOCKS_DIR / "A01.tiles.json"
    if not layout.exists():
        raise SystemExit(f"missing {layout}: run `python ml/stitch_demo.py` first")
    print(f"demo block: {block}")

    print("start the app:  uv run --with-requirements requirements.txt uvicorn backend.app:app")
    print("then upload the demo block at POST /api/blocks -- survey 1 runs live")


if __name__ == "__main__":
    main()
