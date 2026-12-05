"""Field checks become YOLO training labels for retrain() (model doc §7.1). Reads the store, never writes it."""
import json
from contextlib import closing
from pathlib import Path

from backend import config, store
from backend.contracts import Palm
from backend.detect import GANODERMA, HEALTHY
from backend.retrain import SPLITS

_FIELD_CLASS = {"confirmed": GANODERMA, "cleared": HEALTHY}  # only a field check sets these statuses (AD-4)


def _line(p: Palm) -> str:
    """The palm's YOLO line in its own tile, its box clipped to that tile.

    The demo block's seams are not real ground (ml/stitch_demo.py): past the seam is another photo, so a crown is
    never labelled in a neighbouring tile.
    """
    s = config.TILE_PX
    x0, y0 = p.tile_xy
    x1, y1, x2, y2 = p.bbox
    cx1, cy1 = max(x1, x0), max(y1, y0)
    cx2, cy2 = min(x2, x0 + s), min(y2, y0 + s)
    cls = _FIELD_CLASS.get(p.status, GANODERMA if p.ai_class == "ganoderma" else HEALTHY)
    return (f"{cls} {((cx1 + cx2) / 2 - x0) / s:.6f} {((cy1 + cy2) / 2 - y0) / s:.6f} "
            f"{(cx2 - cx1) / s:.6f} {(cy2 - cy1) / s:.6f}")


def _no_honest_label(p: Palm) -> bool:
    """An unchecked palm whose AI class can't be trusted as a training label."""
    if p.status in _FIELD_CLASS:
        return False
    if config.DECISION_RULE == "cost":  # model doc §9.5: a low-score ganoderma call would be label noise
        return p.ai_class == "ganoderma"
    return p.ai_conf < config.MIN_CONF


def export_labels(out_dir: Path) -> dict:
    """Rewrite out_dir with one <tile_id>.txt per demo tile that holds a field-checked palm.

    Every crown in such a tile gets a line: an unlabelled crown would train as background.
    A tile with an unchecked palm under MIN_CONF is skipped: that palm has no label it can honestly get. Under the
    cost rule, so is a tile with any unchecked ganoderma palm (model doc §9.5).
    """
    demo = set(json.loads(SPLITS.read_text())["demo"])
    with closing(store.connect()) as conn:
        block_ids = [r["block_id"] for r in conn.execute("SELECT block_id FROM blocks ORDER BY block_id")]
    files, skipped = {}, {}
    for b in block_ids:
        palms = store.list_palms(b)
        for tile_id in sorted({p.tile_id for p in palms if p.status in _FIELD_CLASS}):
            if tile_id not in demo:  # retrain() refuses any other tile (AD-8)
                skipped[tile_id] = "not a demo tile"
                continue
            here = [p for p in palms if p.tile_id == tile_id]
            unsure = [p.id for p in here if _no_honest_label(p)]
            if unsure:
                skipped[tile_id] = f"unchecked palms with no trustworthy label: {', '.join(unsure)}"
                continue
            files[tile_id] = [_line(p) for p in here]

    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.txt"):  # retrain() trains on every file here: only this export may remain
        old.unlink()
    for tile_id, lines in files.items():
        (out_dir / f"{tile_id}.txt").write_text("\n".join(lines) + "\n")
    try:
        shown = out_dir.resolve().relative_to(config.ROOT.resolve()).as_posix()
    except ValueError:
        shown = str(out_dir)
    return {"labels_dir": shown, "tiles": {t: len(ls) for t, ls in files.items()}, "skipped": skipped}
