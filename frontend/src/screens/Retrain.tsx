import { useCallback, useEffect, useState } from 'react'
import { getModels, startRetrain } from '../api'
import { STATUS_COLOURS } from '../status'
import type { Metrics, Models } from '../types'

const POLL_MS = 2000

// Every number here is read from the version's metrics.json, scored on the held-out eval split (INV-2).
const ROWS: [keyof Metrics, string][] = [
  ['ganoderma_recall', 'Ganoderma recall'],
  ['ganoderma_precision', 'Ganoderma precision'],
  ['ganoderma_ap50', 'Ganoderma AP50'],
  ['map50', 'mAP50 (both classes)'],
]

const pct = (x: number | null) => (x === null ? '—' : `${(x * 100).toFixed(1)}%`)

export default function Retrain() {
  const [models, setModels] = useState<Models | null>(null)
  const [error, setError] = useState('')
  const [sending, setSending] = useState(false)
  const [readAt, setReadAt] = useState(0) // when `models` was fetched: the elapsed time counts to the last poll

  const load = useCallback(
    () =>
      getModels().then(
        (m) => {
          setModels(m)
          setReadAt(Date.now())
          setError('')
        },
        (e: Error) => setError(e.message),
      ),
    [],
  )
  useEffect(() => {
    load()
  }, [load])

  const running = models?.job.state === 'running'
  // While a run is going the server also applies its timeout on these reads, so keep polling.
  useEffect(() => {
    if (!running) return
    const timer = window.setInterval(load, POLL_MS)
    return () => window.clearInterval(timer)
  }, [running, load])

  async function retrain() {
    setSending(true)
    let failed = ''
    try {
      await startRetrain()
    } catch (e) {
      failed = (e as Error).message
    }
    await load() // clears a stale poll error, so the refusal is set after it
    setError(failed)
    setSending(false)
  }

  if (!models) return error ? <p role="alert">{error}</p> : null
  const { job } = models
  const elapsed = job.started_at ? Math.max(0, Math.round((readAt - Date.parse(job.started_at)) / 1000)) : 0

  return (
    <section style={{ maxWidth: 720 }}>
      <h2>Model · active {models.active}</h2>
      <table style={{ borderCollapse: 'collapse' }}>
        <thead>
          <tr>
            <th style={{ textAlign: 'left', paddingRight: 16 }}>Scored on held-out tiles</th>
            {models.versions.map((v) => (
              <th key={v.version} style={{ paddingRight: 16 }}>
                {v.version}
                {v.version === models.active && ' (active)'}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {ROWS.map(([key, label]) => (
            <tr key={key}>
              <td style={{ paddingRight: 16 }}>{label}</td>
              {models.versions.map((v) => (
                <td key={v.version} style={{ textAlign: 'right', paddingRight: 16 }}>
                  {pct(v.metrics[key])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <p>
        <button disabled={running || sending} onClick={retrain}>
          {running ? `Retraining… ${elapsed} s` : 'Retrain on the field checks'}
        </button>
      </p>
      {job.detail && (
        <p role="status" style={job.state === 'fallback' ? { color: STATUS_COLOURS.suspected } : undefined}>
          {job.detail}
        </p>
      )}
      {error && <p role="alert" style={{ color: STATUS_COLOURS.confirmed }}>{error}</p>}
    </section>
  )
}
