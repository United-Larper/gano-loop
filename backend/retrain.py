"""Retraining behind one function (spine AD-7). Owner: M1, implemented in G-19."""
from pathlib import Path

from backend.contracts import ModelVersion


def retrain(from_version: str, labels_dir: Path) -> ModelVersion:
    """Fine-tune `from_version` on the train set plus the field-check labels in `labels_dir`.

    Writes a new, never-modified models/<version>/ with weights.pt and metrics.json
    scored on the eval split, and returns it.
    """
    raise NotImplementedError("retrain() lands with G-19")
