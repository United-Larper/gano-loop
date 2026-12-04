import pytest

from ml import train_v0


def test_refuses_to_overwrite_v0(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)  # main() changes directory; monkeypatch puts it back
    monkeypatch.setattr(train_v0, "OUT", tmp_path)  # exists already
    with pytest.raises(SystemExit, match="written once"):
        train_v0.main()


def test_refuses_without_the_dataset(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(train_v0, "ROOT", tmp_path)
    monkeypatch.setattr(train_v0, "OUT", tmp_path / "models" / "v0")
    with pytest.raises(SystemExit, match="convert_coco"):
        train_v0.main()
