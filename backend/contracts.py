"""The single source of GanoLoop's data formats (spine AD-3).

Mirrored by frontend/src/types.ts: change both together.
Coordinates are block-image pixels, origin top-left (AD-5).
"""
from typing import Literal, Optional

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

Class = Literal["healthy", "ganoderma"]
Status = Literal["healthy", "suspected", "at_risk", "confirmed", "cleared"]
Severity = Literal["mild", "moderate", "severe"]
EventType = Literal["detected", "flagged", "work_order", "field_check", "retrained"]
WorkOrderStatus = Literal["open", "done"]
FieldResult = Literal["infected", "not_infected"]

BBox = tuple[float, float, float, float]  # x1, y1, x2, y2
TileXY = tuple[int, int]  # the tile's top-left corner in block pixels
GeoTransform = tuple[float, float, float, float, float, float]  # GDAL order (AD-13)


class _Model(BaseModel):
    # "class" is a Python keyword, so fields that need it use an alias.
    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)


class Block(_Model):
    block_id: str
    image: str
    image_size: tuple[int, int]
    gsd_m: float
    geotransform: Optional[GeoTransform] = None  # only from a real GeoTIFF, never derived
    crs: Optional[str] = None


class Detection(_Model):
    det_id: str
    bbox: BBox
    cx: float
    cy: float
    cls: Class = Field(alias="class")
    conf: float = Field(ge=0, le=1)
    tile_id: str  # the label export writes one file per tile
    tile_xy: TileXY


class Detections(_Model):
    """detections.json: written by detect(), imported by the store."""
    block_id: str
    image: str
    image_size: tuple[int, int]
    gsd_m: float
    model_version: str
    geotransform: Optional[GeoTransform] = None
    crs: Optional[str] = None
    detections: list[Detection]


class PalmEvent(_Model):
    at: AwareDatetime  # ISO-8601 with an offset; write UTC
    type: EventType
    detail: str = ""


class Palm(_Model):
    id: str  # A01-P0001, never reused
    block_id: str
    cx: float
    cy: float
    bbox: BBox
    tile_id: str
    tile_xy: TileXY
    ai_class: Class
    ai_conf: float
    model_version: str
    status: Status
    severity: Optional[Severity] = None  # set only by a field check (INV-1)
    events: list[PalmEvent] = []
    action: Optional[str] = None  # derived on read from store.ACTIONS, never stored (INV-4)


class WorkOrder(_Model):
    id: str  # WO-001
    block_id: str
    palm_ids: list[str]
    gang: str
    status: WorkOrderStatus = "open"
    created_at: AwareDatetime  # ISO-8601 with an offset; write UTC


class NewWorkOrder(_Model):
    """POST /api/work-orders body: the server assigns id, status and created_at."""
    block_id: str
    palm_ids: list[str] = Field(min_length=1)
    gang: str = Field(min_length=1)


class NewFieldCheck(_Model):
    """POST /api/field-checks body: the server assigns id, checked_by (the order's gang) and checked_at."""
    palm_id: str
    work_order_id: str
    result: FieldResult
    severity: Optional[Severity] = None

    @model_validator(mode="after")
    def _severity_matches_result(self):
        if (self.result == "infected") != (self.severity is not None):
            raise ValueError("severity is required when infected and must be null when not_infected")
        return self


class FieldCheck(NewFieldCheck):
    id: str  # FC-0001
    checked_by: str
    checked_at: AwareDatetime  # ISO-8601 with an offset; write UTC


class Metrics(_Model):
    """Scored on the eval split only (AD-8). Null until the version is scored."""
    ganoderma_recall: Optional[float] = None
    ganoderma_precision: Optional[float] = None
    ganoderma_ap50: Optional[float] = None
    map50: Optional[float] = None


class ModelVersion(_Model):
    version: str  # v0, v1, ...
    weights: str  # models/<version>/weights.pt
    metrics: Metrics
    created_at: AwareDatetime  # ISO-8601 with an offset; write UTC


RetrainState = Literal["idle", "running", "done", "fallback"]


class RetrainJob(_Model):
    """The one retrain the app tracks. `fallback` means the pre-run version was activated instead."""
    state: RetrainState = "idle"
    version: Optional[str] = None  # the version this run activated
    detail: Optional[str] = None
    started_at: Optional[AwareDatetime] = None


class Models(_Model):
    active: str
    versions: list[ModelVersion]  # only versions with a metrics.json (AD-7)
    job: RetrainJob


TwinState = Literal["generating", "ready", "fallback"]
TwinSource = Literal["live", "cached", "bundled"]


class NewTwinJob(_Model):
    palm_id: str = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")


class TwinJob(_Model):
    id: str
    palm_id: str
    state: TwinState
    source: Optional[TwinSource] = None
    model_url: Optional[str] = None
    detail: Optional[str] = None
    started_at: AwareDatetime
