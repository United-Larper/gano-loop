// Fetch wrappers for /api. A failed call throws an Error carrying the server's `detail`.
import type { NewWorkOrder, Palm, WorkOrder } from './types'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`/api${path}`, init)
  const body = await r.json()
  if (!r.ok) throw new Error(typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail))
  return body as T
}

export const getPalms = (blockId: string) => request<Palm[]>(`/blocks/${blockId}/palms`)

export const createWorkOrder = (wo: NewWorkOrder) =>
  request<WorkOrder>('/work-orders', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(wo),
  })
