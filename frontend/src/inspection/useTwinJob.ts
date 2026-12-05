import { useEffect } from 'react'
import type { Dispatch } from 'react'
import { createTwin, getTwin } from '../api'
import type { TwinJob } from '../types'
import { loadManifest } from './symptoms'
import type { Inspection, InspectionAction } from './state'

export const BUNDLED_TWIN_URL = '/models/wilted.glb'
const POLL_MS = 2000

// The network side of scenes 5-7: the photo manifest when a sequence starts, and the Hi3D job while
// the twin builds. Any failure lands on the bundled model, so the stage is never empty (spec anti-goal).
export function useTwinJob(state: Inspection, dispatch: Dispatch<InspectionAction>) {
  const palmId = state.palm?.id
  const building = state.phase === 'building'

  useEffect(() => {
    if (!palmId) return
    let cancelled = false
    loadManifest(palmId).then(manifest => { if (!cancelled) dispatch({ type: 'manifest', manifest }) })
    return () => { cancelled = true }
  }, [palmId, dispatch])

  useEffect(() => {
    if (!building || !palmId) return
    let cancelled = false
    let timer: number | undefined
    const fallback = () => cancelled || dispatch({ type: 'job', job: {
      id: 'local',
      palm_id: palmId,
      state: 'fallback',
      source: 'bundled',
      model_url: BUNDLED_TWIN_URL,
      detail: 'The twin service could not be reached, so this is the bundled palm model.',
      started_at: new Date().toISOString(),
    } })
    const follow = (job: TwinJob) => {
      if (cancelled) return
      dispatch({ type: 'job', job })
      if (job.state === 'generating') {
        timer = window.setTimeout(() => getTwin(job.id).then(follow, fallback), POLL_MS)
      }
    }
    createTwin(palmId).then(follow, fallback)
    return () => {
      cancelled = true
      window.clearTimeout(timer)
    }
  }, [building, palmId, dispatch])
}
