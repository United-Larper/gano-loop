"""Palm store: the only place a palm's status changes (spine AD-4)."""
import json
import math
import sqlite3
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from backend import config
from backend.contracts import Block, Detections, FieldCheck, NewFieldCheck, NewWorkOrder, Palm, WorkOrder

SCHEMA = """
CREATE TABLE IF NOT EXISTS blocks (
  block_id TEXT PRIMARY KEY, image TEXT NOT NULL, image_size TEXT NOT NULL,
  gsd_m REAL NOT NULL, geotransform TEXT, crs TEXT);
CREATE TABLE IF NOT EXISTS surveys (
  block_id TEXT NOT NULL REFERENCES blocks, survey_no INTEGER NOT NULL,
  model_version TEXT NOT NULL, at TEXT NOT NULL, PRIMARY KEY (block_id, survey_no));
CREATE TABLE IF NOT EXISTS palms (
  id TEXT PRIMARY KEY, block_id TEXT NOT NULL REFERENCES blocks, seq INTEGER NOT NULL,
  cx REAL NOT NULL, cy REAL NOT NULL, bbox TEXT NOT NULL, tile_id TEXT NOT NULL, tile_xy TEXT NOT NULL,
  ai_class TEXT NOT NULL, ai_conf REAL NOT NULL, model_version TEXT NOT NULL,
  status TEXT NOT NULL, severity TEXT);
CREATE TABLE IF NOT EXISTS palm_events (
  palm_id TEXT NOT NULL REFERENCES palms, at TEXT NOT NULL, type TEXT NOT NULL, detail TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS work_orders (
  id TEXT PRIMARY KEY, block_id TEXT NOT NULL REFERENCES blocks, gang TEXT NOT NULL,
  status TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS work_order_palms (
  work_order_id TEXT NOT NULL REFERENCES work_orders, palm_id TEXT NOT NULL REFERENCES palms,
  PRIMARY KEY (work_order_id, palm_id));
CREATE TABLE IF NOT EXISTS field_checks (
  id TEXT PRIMARY KEY, palm_id TEXT NOT NULL REFERENCES palms,
  work_order_id TEXT NOT NULL REFERENCES work_orders, result TEXT NOT NULL, severity TEXT,
  checked_by TEXT NOT NULL, checked_at TEXT NOT NULL);
"""


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _event(conn, palm_id: str, type_: str, detail: str) -> None:
    conn.execute("INSERT INTO palm_events VALUES (?, ?, ?, ?)", (palm_id, _now(), type_, detail))


_FIELD_CHECK = "Send for a field check. No treatment until the field result is in"
ACTIONS = {  # the only treatments GanoLoop names (INV-4, research D2); a missing key means no action
    ("suspected", None): _FIELD_CHECK, ("at_risk", None): _FIELD_CHECK,
    ("confirmed", "mild"): "Hexaconazole trunk injection",
    ("confirmed", "moderate"): "Hexaconazole trunk injection",
    ("confirmed", "severe"): "Mark for sanitation at replanting",
    ("cleared", None): "Clear and keep in the next survey",
}


def _apply_neighbour_rule(conn, block_id: str) -> None:
    """AD-10: healthy <-> at_risk by distance to a suspected or confirmed palm. Field truth is never touched."""
    gsd_m = conn.execute("SELECT gsd_m FROM blocks WHERE block_id = ?", (block_id,)).fetchone()["gsd_m"]
    palms = conn.execute("SELECT id, cx, cy, status FROM palms WHERE block_id = ?", (block_id,)).fetchall()
    sources = [p for p in palms if p["status"] in ("suspected", "confirmed")]
    r_px = config.NEIGHBOUR_RADIUS_M / gsd_m
    # ponytail: O(n·k) scan, fine for one block of hundreds of palms; add a grid index at tens of thousands
    for p in palms:
        if p["status"] not in ("healthy", "at_risk"):
            continue
        near = any(math.dist((p["cx"], p["cy"]), (s["cx"], s["cy"])) <= r_px for s in sources)
        new = "at_risk" if near else "healthy"
        if new != p["status"]:
            conn.execute("UPDATE palms SET status = ? WHERE id = ?", (new, p["id"]))
            r = f"{config.NEIGHBOUR_RADIUS_M:g} m"
            rule = f"within {r} of an infected palm" if near else f"no infected palm within {r}"
            _event(conn, p["id"], "flagged", f"{new}: rule: {rule}")


def import_survey(dets: Detections) -> int:
    """Import a block's first survey: one palm per detection. Returns the survey number."""
    conn = connect()
    try:
        with conn:  # one transaction: commits on success, rolls back on any error
            return _import(conn, dets)
    finally:
        conn.close()


def _import(conn, dets: Detections) -> int:
    b = dets.block_id
    if conn.execute("SELECT 1 FROM palms WHERE block_id = ? LIMIT 1", (b,)).fetchone():
        raise ValueError(f"block {b} already has palms; re-survey matching lands with G-17")
    conn.execute(
        "INSERT OR REPLACE INTO blocks VALUES (?, ?, ?, ?, ?, ?)",
        (b, dets.image, json.dumps(dets.image_size), dets.gsd_m,
         json.dumps(dets.geotransform) if dets.geotransform else None, dets.crs),
    )
    survey_no = conn.execute(
        "SELECT COALESCE(MAX(survey_no), 0) + 1 FROM surveys WHERE block_id = ?", (b,)).fetchone()[0]
    conn.execute("INSERT INTO surveys VALUES (?, ?, ?, ?)", (b, survey_no, dets.model_version, _now()))
    seq = conn.execute("SELECT COALESCE(MAX(seq), 0) FROM palms WHERE block_id = ?", (b,)).fetchone()[0]
    for d in dets.detections:
        seq += 1
        pid = f"{b}-P{seq:04d}"
        # trusts cls: detect() already applied MIN_CONF, and under the cost rule a ganoderma crown's own
        # score can sit below MIN_CONF (model doc §9.4)
        status = "suspected" if d.cls == "ganoderma" else "healthy"
        conn.execute(
            "INSERT INTO palms VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)",
            (pid, b, seq, d.cx, d.cy, json.dumps(d.bbox), d.tile_id, json.dumps(d.tile_xy),
             d.cls, d.conf, dets.model_version, status),
        )
        _event(conn, pid, "detected", f"{dets.model_version} {d.cls} {d.conf:.2f} -> {status}")
    _apply_neighbour_rule(conn, b)
    return survey_no


def get_block(block_id: str) -> Block | None:
    """One block's metadata, or None when the block is unknown."""
    conn = connect()
    try:
        r = conn.execute("SELECT * FROM blocks WHERE block_id = ?", (block_id,)).fetchone()
        if r is None:
            return None
        return Block(block_id=r["block_id"], image=r["image"], image_size=json.loads(r["image_size"]),
                     gsd_m=r["gsd_m"],
                     geotransform=json.loads(r["geotransform"]) if r["geotransform"] else None,
                     crs=r["crs"])
    finally:
        conn.close()


def list_palms(block_id: str) -> list[Palm] | None:
    """All palms of a block with their events, or None when the block is unknown."""
    conn = connect()
    try:
        if not conn.execute("SELECT 1 FROM blocks WHERE block_id = ?", (block_id,)).fetchone():
            return None
        events: dict[str, list[dict]] = {}
        for e in conn.execute(
            "SELECT e.* FROM palm_events e JOIN palms p ON p.id = e.palm_id WHERE p.block_id = ? ORDER BY e.rowid",
            (block_id,),
        ):
            events.setdefault(e["palm_id"], []).append({"at": e["at"], "type": e["type"], "detail": e["detail"]})
        rows = conn.execute("SELECT * FROM palms WHERE block_id = ? ORDER BY seq", (block_id,)).fetchall()
        return [
            Palm(id=r["id"], block_id=r["block_id"], cx=r["cx"], cy=r["cy"], bbox=json.loads(r["bbox"]),
                 tile_id=r["tile_id"], tile_xy=json.loads(r["tile_xy"]), ai_class=r["ai_class"],
                 ai_conf=r["ai_conf"], model_version=r["model_version"], status=r["status"],
                 severity=r["severity"], events=events.get(r["id"], []),
                 action=ACTIONS.get((r["status"], r["severity"])))
            for r in rows
        ]
    finally:
        conn.close()


def create_work_order(new: NewWorkOrder) -> WorkOrder:
    """Send palms to a gang. Adds a work_order event to each palm; statuses don't change."""
    palm_ids = list(dict.fromkeys(new.palm_ids))
    conn = connect()
    try:
        with conn:
            marks = ",".join("?" * len(palm_ids))
            found = {r["id"] for r in conn.execute(
                f"SELECT id FROM palms WHERE block_id = ? AND id IN ({marks})", (new.block_id, *palm_ids))}
            missing = [p for p in palm_ids if p not in found]
            if missing:
                raise ValueError(f"palms not in block {new.block_id}: {', '.join(missing)}")
            n = conn.execute("SELECT COUNT(*) FROM work_orders").fetchone()[0] + 1  # orders are never deleted
            at = _now()
            wo = WorkOrder(id=f"WO-{n:03d}", block_id=new.block_id, palm_ids=palm_ids, gang=new.gang, created_at=at)
            conn.execute("INSERT INTO work_orders VALUES (?, ?, ?, ?, ?)", (wo.id, wo.block_id, wo.gang, wo.status, at))
            for pid in palm_ids:
                conn.execute("INSERT INTO work_order_palms VALUES (?, ?)", (wo.id, pid))
                _event(conn, pid, "work_order", f"{wo.id} -> {wo.gang}")
        return wo
    finally:
        conn.close()


def get_work_order(wo_id: str) -> WorkOrder | None:
    conn = connect()
    try:
        r = conn.execute("SELECT * FROM work_orders WHERE id = ?", (wo_id,)).fetchone()
        if r is None:
            return None
        palm_ids = [p["palm_id"] for p in conn.execute(
            "SELECT palm_id FROM work_order_palms WHERE work_order_id = ? ORDER BY rowid", (wo_id,))]
        return WorkOrder(id=r["id"], block_id=r["block_id"], palm_ids=palm_ids, gang=r["gang"],
                         status=r["status"], created_at=r["created_at"])
    finally:
        conn.close()


def apply_field_check(new: NewFieldCheck) -> FieldCheck:
    """A gang's answer for one palm on its work order: confirmed with a severity, or cleared (AD-4, INV-1).

    A palm can be checked again, to correct a mis-tap: the latest check wins.
    """
    conn = connect()
    try:
        with conn:
            # take the write lock before counting: two gangs answering at once must not share an FC id
            conn.execute("BEGIN IMMEDIATE")
            wo = conn.execute("SELECT * FROM work_orders WHERE id = ?", (new.work_order_id,)).fetchone()
            if wo is None:
                raise ValueError(f"work order {new.work_order_id} not found")
            if not conn.execute("SELECT 1 FROM work_order_palms WHERE work_order_id = ? AND palm_id = ?",
                                (new.work_order_id, new.palm_id)).fetchone():
                raise ValueError(f"palm {new.palm_id} is not on {new.work_order_id}")
            n = conn.execute("SELECT COUNT(*) FROM field_checks").fetchone()[0] + 1  # checks are never deleted
            at = _now()
            fc = FieldCheck(id=f"FC-{n:04d}", checked_by=wo["gang"], checked_at=at, **new.model_dump())
            conn.execute("INSERT INTO field_checks VALUES (?, ?, ?, ?, ?, ?, ?)",
                         (fc.id, fc.palm_id, fc.work_order_id, fc.result, fc.severity, fc.checked_by, at))
            status = "confirmed" if fc.result == "infected" else "cleared"
            conn.execute("UPDATE palms SET status = ?, severity = ? WHERE id = ?", (status, fc.severity, fc.palm_id))
            answer = f"infected, {fc.severity}" if fc.severity else "not infected"
            _event(conn, fc.palm_id, "field_check", f"{fc.id} {fc.work_order_id} {fc.checked_by}: {answer} -> {status}")
            _apply_neighbour_rule(conn, wo["block_id"])
        return fc
    finally:
        conn.close()


if __name__ == "__main__":
    dets = Detections.model_validate_json(Path(sys.argv[1]).read_text())
    survey = import_survey(dets)
    palms = list_palms(dets.block_id)
    print(f"{dets.block_id} survey {survey}: {len(palms)} palms", dict(Counter(p.status for p in palms)))
