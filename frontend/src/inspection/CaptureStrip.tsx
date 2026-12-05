// Capture strip for scene 6: four drone photo slots (front, right, back, left), the shutter
// flash, and symptom labels as visual hints only (INV-1 — field truth wins).
// Pure DOM, driven entirely by props; the scenes branch owns the drone and the canvas.

import { VIEWS } from './symptoms'
import type { Shot, View } from './symptoms'
import './inspection.css'

type CaptureStripProps = { shots: Shot[]; active: View | null; flash: boolean }

export default function CaptureStrip({ shots, active, flash }: CaptureStripProps) {
  const byView = new Map(shots.map((shot) => [shot.view, shot]))
  const hasLabels = shots.some((shot) => shot.labels.length > 0)

  return (
    <>
      {flash && <div className="inspection-flash" aria-hidden />}
      <div className="inspection-strip" role="group" aria-label="Drone photos of the palm">
        {VIEWS.map((view) => {
          const shot = byView.get(view)
          const filled = Boolean(shot?.imageUrl)
          return (
            <figure
              key={view}
              className={'inspection-slot' + (active === view ? ' is-active' : '')}
              data-view={view}
            >
              {filled ? (
                <>
                  <div className="inspection-slot-photo">
                    <img className="inspection-slot-img" src={shot!.imageUrl!} alt={`${view} view of the palm`} />
                    {shot!.labels.map((label, index) => (
                      <i
                        key={index}
                        aria-hidden
                        className="inspection-pin"
                        style={{ left: `${label.x * 100}%`, top: `${label.y * 100}%` }}
                      />
                    ))}
                  </div>
                  <figcaption className="inspection-slot-labels">
                    {shot!.labels.map((label, index) => (
                      <span key={index}>{label.text}</span>
                    ))}
                  </figcaption>
                </>
              ) : (
                <figcaption className="inspection-slot-empty">{view}</figcaption>
              )}
            </figure>
          )
        })}
        {hasLabels && <p className="inspection-strip-note">Visual sign · confirm in field check</p>}
      </div>
    </>
  )
}
