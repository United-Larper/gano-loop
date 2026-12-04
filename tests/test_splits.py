import json

from backend import config

SPLITS = json.loads((config.ROOT / "ml" / "splits.json").read_text())


def test_splits_are_disjoint_and_complete():
    sets = {k: set(SPLITS[k]) for k in ("train", "val", "eval", "demo")}
    assert {k: len(v) for k, v in sets.items()} == {"train": 1128, "val": 106, "eval": 109, "demo": 9}
    names = list(sets)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            assert not sets[a] & sets[b], f"{a} and {b} overlap"


def test_demo_and_eval_are_the_official_test_split():
    # 118 official test tiles: the demo is carved out of test, never out of train or val
    assert len(set(SPLITS["demo"]) | set(SPLITS["eval"])) == 118
