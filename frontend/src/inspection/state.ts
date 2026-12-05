import { useReducer } from 'react'
import type { TwinJob } from '../types'
import type { FlaggedPalm } from './flagged'
import { VIEWS } from './symptoms'
import type { Shot, SymptomLabel, View } from './symptoms'

// Scenes 5-7 as one state machine: click a flagged palm, fly, take four photos, build the twin, tour it.
export type Phase = 'idle' | 'flying' | 'capturing' | 'building' | 'touring'

export type Manifest = Record<View, { imageUrl: string | null; labels: SymptomLabel[] }>

export type Inspection = {
  phase: Phase
  palm: FlaggedPalm | null
  shots: Shot[]
  active: View | null
  flash: boolean
  job: TwinJob | null
  buildStartedAt: number | null
  manifest: Manifest | null
  twin: { index: number; url: string } | null // replaces that palm's generic model; stays after the tour
}

export type InspectionAction =
  | { type: 'start'; palm: FlaggedPalm }
  | { type: 'manifest'; manifest: Manifest }
  | { type: 'arrived' }
  | { type: 'shot'; view: View; snapshot: string }
  | { type: 'flash'; on: boolean }
  | { type: 'photosDone' }
  | { type: 'job'; job: TwinJob }
  | { type: 'twinShown' }
  | { type: 'close' }
  | { type: 'reset' } // a new estate: the twin's palm no longer exists

const initial: Inspection = {
  phase: 'idle',
  palm: null,
  shots: [],
  active: null,
  flash: false,
  job: null,
  buildStartedAt: null,
  manifest: null,
  twin: null,
}

function reduce(state: Inspection, action: InspectionAction): Inspection {
  switch (action.type) {
    case 'start':
      if (state.phase !== 'idle') return state
      return {
        ...initial,
        phase: 'flying',
        palm: action.palm,
        shots: VIEWS.map(view => ({ view, imageUrl: null, labels: [] })),
      }
    case 'manifest':
      return { ...state, manifest: action.manifest }
    case 'arrived':
      return state.phase === 'flying' ? { ...state, phase: 'capturing', active: VIEWS[0] } : state
    case 'shot': {
      // The team's own photo wins over the scene snapshot once they supply one (manifest.json).
      const entry = state.manifest?.[action.view]
      const shots = state.shots.map(shot => shot.view !== action.view ? shot : {
        view: shot.view,
        imageUrl: entry?.imageUrl ?? action.snapshot,
        labels: entry?.labels ?? [],
      })
      const next = VIEWS[VIEWS.indexOf(action.view) + 1] ?? null
      return { ...state, shots, active: next, flash: true }
    }
    case 'flash':
      return { ...state, flash: action.on }
    case 'photosDone':
      return state.phase === 'capturing'
        ? { ...state, phase: 'building', active: null, buildStartedAt: performance.now() }
        : state
    case 'job':
      return state.phase === 'building' ? { ...state, job: action.job } : state
    case 'twinShown':
      return state.phase === 'building' && state.palm && state.job?.model_url
        ? { ...state, phase: 'touring', twin: { index: state.palm.index, url: state.job.model_url } }
        : state
    case 'close':
      return { ...initial, twin: state.twin }
    case 'reset':
      return initial
  }
}

export function useInspection() {
  return useReducer(reduce, initial)
}
