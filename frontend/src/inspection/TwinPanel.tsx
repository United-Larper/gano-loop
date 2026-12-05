// Twin panel for scene 7: Hi3D twin progress, ready state, or calm fallback, with the two
// hand-off buttons. Pure DOM, driven entirely by props; the twin job comes from the backend.

import './inspection.css'

type TwinJobView = {
  state: 'generating' | 'ready' | 'fallback'
  source: 'live' | 'cached' | 'bundled' | null
  detail: string | null
}

type TwinPanelProps = {
  job: TwinJobView | null
  elapsedS: number
  onWorkOrder(): void
  onClose(): void
}

function clock(seconds: number) {
  const total = Math.max(0, Math.floor(seconds))
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, '0')}`
}

export default function TwinPanel({ job, elapsedS, onWorkOrder, onClose }: TwinPanelProps) {
  if (!job) return null

  return (
    <aside className="inspection-twin" aria-live="polite">
      {job.state === 'generating' && (
        <p className="inspection-twin-status">Building 3D twin with Hi3D… {clock(elapsedS)}</p>
      )}
      {job.state === 'ready' && (
        <p className="inspection-twin-status">3D twin ready (Hi3D, {job.source ?? 'live'})</p>
      )}
      {job.state === 'fallback' && (
        <div className="inspection-twin-status">
          <p>{job.source === 'bundled' ? 'Showing a sample palm model' : 'Showing the last model that worked'}</p>
          {job.detail && <p className="inspection-twin-detail">{job.detail}</p>}
        </div>
      )}
      <div className="inspection-twin-actions">
        <button type="button" className="inspection-button" onClick={onWorkOrder}>Create work order</button>
        <button type="button" className="inspection-button inspection-button-secondary" onClick={onClose}>Back to estate</button>
      </div>
    </aside>
  )
}
