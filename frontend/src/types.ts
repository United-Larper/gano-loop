// Mirrors backend/contracts.py (spine AD-3). Change both together.
// Coordinates are block-image pixels, origin top-left (AD-5).

export type Class = 'healthy' | 'ganoderma'
export type Status = 'healthy' | 'suspected' | 'at_risk' | 'confirmed' | 'cleared'
export type Severity = 'mild' | 'moderate' | 'severe'
export type EventType = 'detected' | 'flagged' | 'work_order' | 'field_check' | 'retrained'
export type WorkOrderStatus = 'open' | 'done'
export type FieldResult = 'infected' | 'not_infected'

export type BBox = [x1: number, y1: number, x2: number, y2: number]
export type TileXY = [x: number, y: number]
export type GeoTransform = [number, number, number, number, number, number]
export type Iso8601 = string

export interface Block {
  block_id: string
  image: string
  image_size: [number, number]
  gsd_m: number
  geotransform: GeoTransform | null
  crs: string | null
}

export interface Detection {
  det_id: string
  bbox: BBox
  cx: number
  cy: number
  class: Class
  conf: number
  tile_id: string
  tile_xy: TileXY
}

export interface Detections {
  block_id: string
  image: string
  image_size: [number, number]
  gsd_m: number
  model_version: string
  geotransform: GeoTransform | null
  crs: string | null
  detections: Detection[]
}

export interface PalmEvent {
  at: Iso8601
  type: EventType
  detail: string
}

export interface Palm {
  id: string
  block_id: string
  cx: number
  cy: number
  bbox: BBox
  tile_id: string
  tile_xy: TileXY
  ai_class: Class
  ai_conf: number
  model_version: string
  status: Status
  severity: Severity | null
  events: PalmEvent[]
  action: string | null // derived on read from the store's treatment table (INV-4)
}

export interface WorkOrder {
  id: string
  block_id: string
  palm_ids: string[]
  gang: string
  status: WorkOrderStatus
  created_at: Iso8601
}

export interface NewWorkOrder {
  block_id: string
  palm_ids: string[]
  gang: string
}

export interface NewFieldCheck {
  palm_id: string
  work_order_id: string
  result: FieldResult
  severity: Severity | null // required when infected, null when not_infected
}

export interface FieldCheck extends NewFieldCheck {
  id: string
  checked_by: string // the work order's gang, set by the server
  checked_at: Iso8601
}

export interface Metrics {
  ganoderma_recall: number | null
  ganoderma_precision: number | null
  ganoderma_ap50: number | null
  map50: number | null
}

export interface ModelVersion {
  version: string
  weights: string
  metrics: Metrics
  created_at: Iso8601
}

export type RetrainState = 'idle' | 'running' | 'done' | 'fallback'
export interface RetrainJob {
  state: RetrainState
  version: string | null
  detail: string | null
  started_at: Iso8601 | null
}

export interface Models {
  active: string
  versions: ModelVersion[]
  job: RetrainJob
}

export type TwinState = 'generating' | 'ready' | 'fallback'
export type TwinSource = 'live' | 'cached' | 'bundled'
export interface NewTwinJob { palm_id: string }
export interface TwinJob {
  id: string
  palm_id: string
  state: TwinState
  source: TwinSource | null
  model_url: string | null
  detail: string | null
  started_at: Iso8601
}
