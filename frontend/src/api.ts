// Fetch wrappers for /api. A failed call throws an Error carrying the server's `detail`.
import type { FieldCheck, Models, NewFieldCheck, NewWorkOrder, Palm, RetrainJob, WorkOrder } from './types'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`/api${path}`, init)
  const body = await r.json()
  if (!r.ok) throw new Error(typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail))
  return body as T
}

export const getPalms = (blockId: string) => request<Palm[]>(`/blocks/${blockId}/palms`)

const post = <T>(path: string, body: unknown) =>
  request<T>(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })

export const createWorkOrder = (wo: NewWorkOrder) => post<WorkOrder>('/work-orders', wo)

export const getWorkOrder = (id: string) => request<WorkOrder>(`/work-orders/${encodeURIComponent(id)}`)

export const createFieldCheck = (fc: NewFieldCheck) => post<FieldCheck>('/field-checks', fc)

export const createTwin = (palmId: string) => post<import('./types').TwinJob>('/twins', { palm_id: palmId })
export const getTwin = (id: string) => request<import('./types').TwinJob>(`/twins/${encodeURIComponent(id)}`)

export const getModels = () => request<Models>('/models')
export const startRetrain = () => post<RetrainJob>('/retrain', {})
