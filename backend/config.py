"""Every tunable value and path in one place (spine: Consistency conventions)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "ganoloop.db"
CACHE_DIR = DATA_DIR / "cache"
BLOCKS_DIR = DATA_DIR / "blocks"
MODELS_DIR = ROOT / "models"
FRONTEND_DIST = ROOT / "frontend" / "dist"

MIN_CONF = 0.25  # detections below this are dropped; fixed before v0 trained, checked on val (models/v0/metrics.json)
NMS_IOU = 0.5  # NMS suppression IoU; the same value in detect() and every scoring run (model doc §5.3)
GSD_M = 0.0408  # the dataset's ground sample distance; every block this weekend is the demo block
NEIGHBOUR_RADIUS_M = 9.0  # about one palm spacing; confirm against measured crown spacing
ACTIVE_MODEL = "v0"  # start-of-demo model; the app switches it after a retrain
TILE_PX = 640  # dataset tiles are 640 x 640 px
BLOCK_ID_MAX_LEN = 32  # block ids become filenames and URL parts
MAX_UPLOAD_BYTES = 20 * 1024 * 1024  # a block photo is a few MB; anything huge is refused, not buffered

for _d in (DATA_DIR, CACHE_DIR, BLOCKS_DIR):
    _d.mkdir(parents=True, exist_ok=True)
