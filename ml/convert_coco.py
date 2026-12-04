"""Get Mendeley v2, convert it from COCO to YOLO, and freeze the splits (spine AD-8, model doc §5.1).

    python ml/convert_coco.py              # from the repo root: download if needed, then convert
    python ml/convert_coco.py <dataset>    # convert an already-unzipped Ganoderma_UAV_RGB_Dataset_v2/

With no argument it downloads the 1.12 GB zip from Mendeley Data into data/mendeley/ (skipped when
the zip is already there), checks its SHA-256 and unzips it. Dataset: DOI 10.17632/s23jvbpnr3.2, CC BY 4.0.
Writes data/yolo/{images,labels}/{train,val,eval,demo}/ and, only if it doesn't exist yet,
ml/splits.json. Once committed, splits.json is never redrawn: a rerun reads it back.
Prints crown size and spacing, which set NEIGHBOUR_RADIUS_M.
Offline only: the app never imports this.
"""
import hashlib
import json
import math
import os
import random
import shutil
import statistics
import sys
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPLITS = ROOT / "ml" / "splits.json"
OUT = ROOT / "data" / "yolo"
RAW = ROOT / "data" / "mendeley"
ZIP_URL = ("https://data.mendeley.com/public-files/datasets/s23jvbpnr3/files/"
           "2ea0895d-8b88-453d-8e53-9d7608ed41f6/file_downloaded")
ZIP_SHA256 = "650c5f62ccd96c19844ad65367e349cce4753d345a27bbf78a26cb248e3fbe11"  # published by Mendeley
TILE = 640
GSD_M = 0.0408
DEMO_TILES = 9  # a 3 x 3 demo block, the same shape as the fixture
CLASS = {1: 0, 2: 1}  # COCO ganoderma_affected_palm -> 0 ganoderma, survey_negative_normal_palm -> 1 healthy
OFFICIAL = {"train": "train", "val": "validation", "test": "test"}


def fetch() -> Path:
    """Download (if missing), verify and unzip the dataset. Returns the unzipped folder."""
    src = RAW / "Ganoderma_UAV_RGB_Dataset_v2"
    if src.exists():
        return src
    RAW.mkdir(parents=True, exist_ok=True)
    zip_path = RAW / "dataset.zip"
    if not zip_path.exists():
        part = zip_path.with_suffix(".part")
        # Mendeley refuses urllib's default User-Agent
        req = urllib.request.Request(ZIP_URL, headers={"User-Agent": "ganoloop-dataset-fetch"})
        with urllib.request.urlopen(req) as r, open(part, "wb") as f:
            total, done = int(r.headers.get("Content-Length", 0)), 0
            while chunk := r.read(1 << 20):
                f.write(chunk)
                done += len(chunk)
                if done % (100 << 20) < (1 << 20):
                    print(f"downloaded {done >> 20} / {total >> 20} MB", flush=True)
        part.replace(zip_path)
    digest = hashlib.sha256()
    with open(zip_path, "rb") as f:
        while chunk := f.read(1 << 20):
            digest.update(chunk)
    if digest.hexdigest() != ZIP_SHA256:
        raise SystemExit(f"{zip_path} fails its SHA-256 check: delete it and run again")
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(RAW)
    return src


def load(src: Path):
    """tile_id -> (split, png path, [(coco_cat, x, y, w, h)])"""
    tiles = {}
    for ours, theirs in OFFICIAL.items():
        coco = json.loads((src / "annotations" / f"instances_{theirs}.json").read_text())
        boxes = defaultdict(list)
        for a in coco["annotations"]:
            boxes[a["image_id"]].append((a["category_id"], *a["bbox"]))
        for img in coco["images"]:
            tile_id = img["file_name"].split("_")[0] + "_" + img["file_name"].split("_")[1]
            tiles[tile_id] = (ours, src / "images" / theirs / img["file_name"], boxes[img["id"]])
    return tiles


def draw_splits(tiles) -> dict:
    by = defaultdict(list)
    for t, (split, _, _) in sorted(tiles.items()):
        by[split].append(t)
    positive = [t for t in by["test"] if any(b[0] == 1 for b in tiles[t][2])]
    demo = sorted(random.Random(0).sample(positive, DEMO_TILES))
    return {
        "source": "Mendeley Data v2, DOI 10.17632/s23jvbpnr3.2, CC BY 4.0",
        "rule": f"train/val official; demo = {DEMO_TILES} test tiles with ganoderma, random.Random(0); eval = test - demo",
        "train": by["train"],
        "val": by["val"],
        "demo": demo,
        "eval": [t for t in by["test"] if t not in demo],
    }


def write_yolo(tiles, splits: dict) -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    for split in ("train", "val", "eval", "demo"):
        (OUT / "images" / split).mkdir(parents=True)
        (OUT / "labels" / split).mkdir(parents=True)
        for t in splits[split]:
            _, png, boxes = tiles[t]
            try:
                os.link(png, OUT / "images" / split / f"{t}.png")  # same disk: no second 1 GB copy
            except OSError:
                shutil.copy2(png, OUT / "images" / split / f"{t}.png")
            lines = [f"{CLASS[c]} {(x + w / 2) / TILE:.6f} {(y + h / 2) / TILE:.6f} {w / TILE:.6f} {h / TILE:.6f}"
                     for c, x, y, w, h in boxes]
            (OUT / "labels" / split / f"{t}.txt").write_text("\n".join(lines) + "\n" if lines else "")


def crown_stats(tiles, tile_ids) -> dict:
    """Median crown side and nearest-neighbour centre spacing, within tiles."""
    sides, gaps = [], []
    for t in tile_ids:
        boxes = tiles[t][2]
        centres = [(x + w / 2, y + h / 2) for _, x, y, w, h in boxes]
        sides += [(w + h) / 2 for _, _, _, w, h in boxes]
        for i, c in enumerate(centres):
            others = [math.dist(c, o) for j, o in enumerate(centres) if j != i]
            if others:
                gaps.append(min(others))
    side, gap = statistics.median(sides), statistics.median(gaps)
    return {"tiles": len(tile_ids), "crown_px": round(side), "crown_m": round(side * GSD_M, 1),
            "spacing_px": round(gap), "spacing_m": round(gap * GSD_M, 1)}


def main(src: Path) -> None:
    tiles = load(src)
    if SPLITS.exists():
        splits = json.loads(SPLITS.read_text())
    else:
        splits = draw_splits(tiles)
        SPLITS.write_text(json.dumps(splits, indent=1) + "\n")
    write_yolo(tiles, splits)
    print({k: len(v) for k, v in splits.items() if isinstance(v, list)})
    print("5 demo tiles:", crown_stats(tiles, splits["demo"][:5]))
    print("all train tiles:", crown_stats(tiles, splits["train"]))


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else fetch())
