"""G-19: retrain()'s guards and staging. No real training here: ml/prerun_v1.py is that check."""
import pytest

from backend import config, retrain

DEMO = ["P6G_T000062", "P6G_T000076"]  # in ml/splits.json["demo"]


@pytest.fixture
def dirs(monkeypatch, tmp_path):
    data, models, labels = tmp_path / "data", tmp_path / "models", tmp_path / "labels"
    (data / "yolo" / "images" / "demo").mkdir(parents=True)
    (models / "v0").mkdir(parents=True)
    (models / "v0" / "weights.pt").write_bytes(b"")
    labels.mkdir()
    for t in DEMO:
        (data / "yolo" / "images" / "demo" / f"{t}.png").write_bytes(b"png")
        (labels / f"{t}.txt").write_text("0 0.5 0.5 0.3 0.3\n")
    monkeypatch.setattr(config, "DATA_DIR", data)
    monkeypatch.setattr(config, "MODELS_DIR", models)
    return data, models, labels


def test_staging_repeats_each_tile_three_times(dirs):
    data, _, labels = dirs
    staged = retrain.stage("v1", DEMO, labels)
    assert staged == data / "retrain" / "v1"
    for t in DEMO:
        for i in range(3):
            assert (staged / "images" / f"{t}_{i}.png").read_bytes() == b"png"
            assert (staged / "labels" / f"{t}_{i}.txt").read_text() == "0 0.5 0.5 0.3 0.3\n"
    assert len(list((staged / "images").iterdir())) == len(list((staged / "labels").iterdir())) == 3 * len(DEMO)


def test_refuses_a_tile_outside_the_demo_split(dirs):
    data, _, labels = dirs
    (labels / "P6G_T999999.txt").write_text("0 0.5 0.5 0.3 0.3\n")
    with pytest.raises(ValueError, match="P6G_T999999"):
        retrain.retrain("v0", labels)
    assert not (data / "retrain").exists()  # refused before anything was staged


def test_next_version_follows_the_existing_folders(tmp_path):
    for name in ("v0", "v1", "v3", ".v4.tmp", "notes"):
        (tmp_path / name).mkdir()
    assert retrain.next_version(tmp_path) == "v4"
    assert retrain.next_version(tmp_path / "v0") == "v0"  # empty


def test_refuses_an_existing_version_folder(dirs, monkeypatch):
    _, models, labels = dirs
    monkeypatch.setattr(retrain, "next_version", lambda _: "v0")  # a folder that appeared after next_version() looked
    with pytest.raises(FileExistsError, match="written once"):
        retrain.retrain("v0", labels)
    assert sorted(p.name for p in models.iterdir()) == ["v0"]


def test_refuses_while_another_retrain_runs(dirs):
    _, _, labels = dirs
    with retrain._running:
        with pytest.raises(RuntimeError, match="already running"):
            retrain.retrain("v0", labels)
    assert not retrain._running.locked()


def test_fit_t_takes_the_median_of_the_plateau():
    # cost r·FN + FP with r = 10: a cliff at 0.05 (FP 40), a flat floor 0.08-0.12, misses climbing after
    curve = [(0.05, 0, 40), (0.06, 0, 25), (0.07, 1, 14), (0.08, 1, 10), (0.09, 1, 10), (0.10, 1, 10),
             (0.11, 1, 10), (0.12, 1, 10), (0.13, 2, 9), (0.14, 3, 8)]
    assert retrain.fit_t(curve, 10) == 0.10
    assert retrain.fit_t(curve, 10) == retrain.fit_t(list(curve), 10)  # same input, same T
    assert retrain.fit_t(curve, 0.5) == 0.14  # misses cheaper than visits: the highest T wins
