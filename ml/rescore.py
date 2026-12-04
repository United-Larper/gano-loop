"""Re-score an existing version on eval with the current scorer, keeping its weights and training record.

    python ml/rescore.py v0 "why it was re-scored"

Only for a scorer change: the weights never change. The reason is prepended to `rescore_note`, so the
file keeps its history, and `created_at` stays the version's own.
"""
import json
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # `python -I ml/rescore.py` doesn't put the repo root on the path
from backend.retrain import score  # noqa: E402


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    version, reason = sys.argv[1], sys.argv[2]
    path = ROOT / "models" / version / "metrics.json"
    old = json.loads(path.read_text())
    with tempfile.TemporaryDirectory() as tmp:
        new = score(ROOT / "models" / version / "weights.pt", version, Path(tmp), {})
    note = f"re-scored {date.today().isoformat()}: {reason}"
    if old.get("rescore_note"):
        note += f" | earlier: {old['rescore_note']}"
    record = {**old, **new, "created_at": old["created_at"], "rescore_note": note}
    path.write_text(json.dumps(record, indent=1) + "\n")
    print(f"{version}: {old['metrics']} -> {new['metrics']}")


if __name__ == "__main__":
    main()
