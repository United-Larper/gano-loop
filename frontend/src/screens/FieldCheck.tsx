import { useCallback, useEffect, useState } from 'react'
import { createFieldCheck, getPalms, getWorkOrder } from '../api'
import { STATUS_COLOURS } from '../status'
import type { NewFieldCheck, Palm, Severity, WorkOrder } from '../types'

type Answer = Pick<NewFieldCheck, 'result' | 'severity'>

const SEVERITIES: Severity[] = ['mild', 'moderate', 'severe']
const ANSWERS: (Answer & { label: string })[] = [
  { result: 'not_infected', severity: null, label: 'Not infected' },
  ...SEVERITIES.map((s) => ({ result: 'infected' as const, severity: s, label: `Infected · ${s}` })),
]

// What the gang has already answered for a palm, read from the store's status (AD-4).
const answered = (p: Palm, a: Answer) =>
  a.result === 'not_infected' ? p.status === 'cleared' : p.status === 'confirmed' && p.severity === a.severity

const tap = (pressed: boolean) =>
  ({ minHeight: 44, padding: '8px 12px', fontSize: 16, fontWeight: pressed ? 700 : 400,
     outline: pressed ? '3px solid #222' : undefined }) as const

// The mandor's page (AD-9): one tap per palm records the field answer. Phone width, no login.
export default function FieldCheck({ workOrderId }: { workOrderId: string }) {
  const [wo, setWo] = useState<WorkOrder | null>(null)
  const [palms, setPalms] = useState<Palm[]>([])
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')

  // AD-6: palms always come from the server, refetched after every answer.
  const load = useCallback(
    () =>
      getWorkOrder(workOrderId)
        .then(async (order) => {
          const all = await getPalms(order.block_id)
          setWo(order)
          setPalms(order.palm_ids.flatMap((id) => all.find((p) => p.id === id) ?? []))
        })
        .catch((e: Error) => setError(e.message)),
    [workOrderId],
  )
  useEffect(() => {
    load()
  }, [load])

  async function answer(palm_id: string, a: Answer) {
    setError('')
    setBusy(palm_id)
    try {
      await createFieldCheck({ palm_id, work_order_id: workOrderId, result: a.result, severity: a.severity })
      await load()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy('')
    }
  }

  const done = palms.filter((p) => p.status === 'confirmed' || p.status === 'cleared').length

  return (
    <section style={{ maxWidth: 420, margin: '0 auto' }}>
      <h2>Field check · {workOrderId}</h2>
      {wo && (
        <p>
          {wo.gang} · block {wo.block_id} · {done} of {palms.length} checked
        </p>
      )}
      {error && <p role="alert" style={{ color: STATUS_COLOURS.confirmed }}>{error}</p>}

      <ul style={{ listStyle: 'none', padding: 0 }}>
        {palms.map((p) => (
          <li key={p.id} style={{ borderTop: '1px solid #ccc', padding: '12px 0' }}>
            <p style={{ display: 'flex', gap: 8, alignItems: 'center', margin: '0 0 8px' }}>
              <span aria-hidden style={{ width: 14, height: 14, borderRadius: 7, background: STATUS_COLOURS[p.status] }} />
              <strong>{p.id}</strong>
              <span>{p.status === 'confirmed' ? `infected, ${p.severity}` : p.status === 'cleared' ? 'not infected' : 'not checked yet'}</span>
            </p>
            <div role="group" aria-label={`${p.id} field result`} style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
              {ANSWERS.map((a) => {
                const pressed = answered(p, a)
                return (
                  <button
                    key={a.label}
                    style={tap(pressed)}
                    disabled={busy === p.id}
                    aria-pressed={pressed}
                    onClick={() => pressed || answer(p.id, a)} // a double tap must not log the same answer twice
                  >
                    {a.label}
                  </button>
                )
              })}
            </div>
          </li>
        ))}
      </ul>
    </section>
  )
}
