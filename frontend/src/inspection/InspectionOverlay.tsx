import { useEffect, useState } from 'react'
import type { Dispatch } from 'react'
import CaptureStrip from './CaptureStrip'
import TwinPanel from './TwinPanel'
import type { FlaggedPalm } from './flagged'
import type { Inspection, InspectionAction } from './state'

// The page layer of scenes 5-7, outside the canvas: the idle hint, the photo strip and the twin panel.
export default function InspectionOverlay({ state, dispatch, flagged, onWorkOrder }: {
  state: Inspection
  dispatch: Dispatch<InspectionAction>
  flagged: FlaggedPalm[]
  onWorkOrder(): void
}) {
  const [now, setNow] = useState(() => performance.now())
  const building = state.phase === 'building'
  useEffect(() => {
    if (!building) return
    const timer = window.setInterval(() => setNow(performance.now()), 1000)
    return () => window.clearInterval(timer)
  }, [building])

  if (state.phase === 'idle') {
    return flagged.length > 0
      ? <p className="inspect-hint" role="status">{flagged.length} palms flagged · pick one to send the drone</p>
      : null
  }
  const elapsedS = state.buildStartedAt === null ? 0 : Math.max(0, Math.round((now - state.buildStartedAt) / 1000))
  return (
    <>
      {state.phase !== 'flying' && <CaptureStrip shots={state.shots} active={state.active} flash={state.flash} />}
      {(building || state.phase === 'touring') && (
        <TwinPanel
          job={state.job ?? { state: 'generating', source: null, detail: null }}
          elapsedS={elapsedS}
          onWorkOrder={() => {
            dispatch({ type: 'close' })
            onWorkOrder()
          }}
          onClose={() => dispatch({ type: 'close' })}
        />
      )}
    </>
  )
}
