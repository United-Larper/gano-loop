"""Every tunable value and path in one place (spine: Consistency conventions)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "ganoloop.db"
CACHE_DIR = DATA_DIR / "cache"
BLOCKS_DIR = DATA_DIR / "blocks"
MODELS_DIR = ROOT / "models"
LABELS_DIR = DATA_DIR / "labels"  # the label export's output, retrain()'s labels_dir (model doc §7.1)
FRONTEND_DIST = ROOT / "frontend" / "dist"

MIN_CONF = 0.25  # detections below this are dropped; fixed before v0 trained, checked on val (models/v0/metrics.json)
NMS_IOU = 0.5  # NMS suppression IoU; the same value in detect() and every scoring run (model doc §5.3)
NMS_AGNOSTIC = True  # NMS across classes: a crown gets one class, never a healthy and a ganoderma box (model doc §5.3)
# How a crown's class is chosen (model doc §9). "argmax": the higher score wins (the NMS above). "cost": ganoderma when
# its own score >= the version's t_ganoderma, fitted on val by COST_RATIO. After switching, run
# `python ml/rescore.py <v> "..."` per version so metrics.json's `metrics` shows the live rule (both are in metrics_by_rule).
# Don't switch to "cost" for a version fine-tuned on field checks (v1): its T is fitted on val, which is not the estate
# it learned, and on eval it cost 10 more false alarms for 1 more palm. Measured in model doc §9.3.
DECISION_RULE = "argmax"
COST_RATIO = 10  # one missed infected palm = this many wasted field visits. Placeholder until M4 sources a figure
CROWN_SCORE_FLOOR = 0.01  # "cost" predicts down to this, so a crown called healthy still shows its ganoderma score
GSD_M = 0.0408  # the dataset's ground sample distance; every block this weekend is the demo block
NEIGHBOUR_RADIUS_M = 9.0  # about one palm spacing; confirm against measured crown spacing
ACTIVE_MODEL = "v0"  # start-of-demo model; a retrain switches it at runtime via ACTIVE_MODEL_FILE
ACTIVE_MODEL_FILE = DATA_DIR / "active_model"  # the runtime active model, kept across restarts; seed deletes it
RETRAIN_LIVE = True  # False: the retrain button activates PRERUN_VERSION at once (cut-order item 2)
PRERUN_VERSION = "v1"  # shipped pre-run result: the fallback when a live retrain fails, stalls or is cut
RETRAIN_TIMEOUT_S = 360  # a normal live run takes ~229 s on the demo laptop; past this, show the pre-run
TILE_PX = 640  # dataset tiles are 640 x 640 px
RETRAIN_REPEAT = 3  # each field-check tile is listed 3x, to weigh against the 1128 train tiles (model doc §7.3)
# One field-check fine-tune (model doc §7.3), with v0's imgsz, batch, flips and seed. optimizer must be explicit
# ("auto" ignores lr0), and explicit loses auto's zero bias warmup and 0.9 momentum, so both are set back here.
RETRAIN_RECIPE = dict(epochs=12, optimizer="AdamW", lr0=0.001, momentum=0.9, warmup_bias_lr=0.0,
                      imgsz=640, batch=16, flipud=0.5, fliplr=0.5, seed=0, deterministic=True)
BLOCK_ID_MAX_LEN = 32  # block ids become filenames and URL parts
MAX_UPLOAD_BYTES = 20 * 1024 * 1024  # a block photo is a few MB; anything huge is refused, not buffered

for _d in (DATA_DIR, CACHE_DIR, BLOCKS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

HI3D_BASE_URL = "https://api.hitem3d.ai"
HI3D_MODEL = "hi3dv3.0"
HI3D_RESOLUTION = "2048quality"
HI3D_FACE = 300000
HI3D_POLL_S = 5
HI3D_TIMEOUT_S = 600
INSPECTION_DIR = DATA_DIR / "inspection"
TWINS_DIR = DATA_DIR / "twins"
