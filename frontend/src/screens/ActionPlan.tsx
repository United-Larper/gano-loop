import { useCallback, useEffect, useState } from 'react'
import { createWorkOrder, getPalms } from '../api'
import { STATUS_COLOURS } from '../status'
import type { Palm, WorkOrder } from '../types'

const GANGS = ['Gang A (Mandor Ali)', 'Gang B'] // mock gangs (build plan §2)

// The work order a palm was last sent on, from its "WO-001 -> Gang A (Mandor Ali)" event.
function lastOrder(p: Palm) {
  const detail = p.events.findLast((e) => e.type === 'work_order')?.detail
  if (!detail) return null
  const [wo, gang] = detail.split(' -> ')
  return { wo, gang }
}

const flagged = (p: Palm) => p.status === 'suspected' || p.status === 'at_risk'
// Field results worst first; cleared palms last.
const RESULT_ORDER = ['severe', 'moderate', 'mild', null]
const resultRank = (p: Palm) => (p.status === 'cleared' ? RESULT_ORDER.length : RESULT_ORDER.indexOf(p.severity))

function reason(p: Palm) {
  switch (p.status) {
    case 'suspected':
      return `suspected (AI ${p.ai_conf.toFixed(2)})`
    case 'at_risk':
      return 'at risk (rule: near an infected palm)'
    case 'confirmed':
      return `infected, ${p.severity ?? 'severity missing'}`
    case 'cleared':
      return 'not infected'
    case 'healthy':
      return 'rule no longer flags it: manager decides whether the gang still checks it'
  }
}

function Dot({ p }: { p: Palm }) {
  return <span aria-hidden style={{ width: 12, height: 12, borderRadius: 6, flex: 'none', background: STATUS_COLOURS[p.status] }} />
}

const row = { display: 'flex', gap: 8, alignItems: 'center', padding: '4px 0' } as const

export default function ActionPlan({ blockId }: { blockId: string }) {
  const [palms, setPalms] = useState<Palm[]>([])
  const [picked, setPicked] = useState<Set<string>>(new Set())
  const [gang, setGang] = useState(GANGS[0])
  const [created, setCreated] = useState<WorkOrder | null>(null)
  const [error, setError] = useState('')

  // AD-6: the list always comes from the server, refetched after every change.
  const load = useCallback(
    () => getPalms(blockId).then(setPalms, (e: Error) => setError(e.message)),
    [blockId],
  )
  useEffect(() => {
    load()
  }, [load])

  // Stages are display grouping only; the store owns status (AD-4) and the action text (INV-4).
  const needsCheck = palms
    .filter((p) => flagged(p) && !lastOrder(p))
    .sort((a, b) => Number(a.status === 'at_risk') - Number(b.status === 'at_risk'))
  const waiting = palms.filter((p) => (flagged(p) || p.status === 'healthy') && lastOrder(p))
  const results = palms
    .filter((p) => p.status === 'confirmed' || p.status === 'cleared')
    .sort((a, b) => resultRank(a) - resultRank(b))

  function toggle(id: string) {
    const next = new Set(picked)
    if (next.has(id)) next.delete(id)
    else next.add(id)
    setPicked(next)
  }

  async function send() {
    setError('')
    try {
      setCreated(await createWorkOrder({ block_id: blockId, palm_ids: [...picked], gang }))
      setPicked(new Set())
      await load()
    } catch (e) {
      setError((e as Error).message)
    }
  }

  return (
    <section style={{ maxWidth: 720 }}>
      <h2>Action plan · block {blockId}</h2>

      {needsCheck.length > 0 && (
        <>
          <h3>1. Needs a field check ({needsCheck.length})</h3>
          <ul style={{ listStyle: 'none', padding: 0 }}>
            {needsCheck.map((p) => (
              <li key={p.id} style={row}>
                {/* the action stays outside the label so the checkbox's name is just the palm */}
                <label style={row}>
                  <input type="checkbox" checked={picked.has(p.id)} onChange={() => toggle(p.id)} />
                  <Dot p={p} />
                  <strong>{p.id}</strong>
                  <span>{reason(p)}</span>
                </label>
                <em>{p.action}</em>
              </li>
            ))}
          </ul>
          <label>
            Gang{' '}
            <select value={gang} onChange={(e) => setGang(e.target.value)}>
              {GANGS.map((g) => (
                <option key={g}>{g}</option>
              ))}
            </select>
          </label>{' '}
          <button disabled={picked.size === 0} onClick={send}>
            Send {picked.size} palm{picked.size === 1 ? '' : 's'} for a field check
          </button>
        </>
      )}
      {created && (
        <p role="status">
          {created.id} created: {created.palm_ids.length} palms to {created.gang}.{' '}
          <a href={`/field/${created.id}`}>Open the field check page</a>
        </p>
      )}
      {error && <p role="alert" style={{ color: STATUS_COLOURS.confirmed }}>{error}</p>}

      {waiting.length > 0 && (
        <>
          <h3>2. Waiting for the field check ({waiting.length})</h3>
          <ul style={{ listStyle: 'none', padding: 0 }}>
            {waiting.map((p) => {
              const o = lastOrder(p)
              return (
                <li key={p.id} style={row}>
                  <Dot p={p} />
                  <strong>{p.id}</strong>
                  <span>
                    on <a href={`/field/${o?.wo}`}>{o?.wo}</a> · {o?.gang}
                  </span>
                  <span>{reason(p)}</span>
                </li>
              )
            })}
          </ul>
        </>
      )}

      <h3>3. Field result → action ({results.length})</h3>
      {results.length === 0 ? (
        <p>Results appear after a mandor's field check.</p>
      ) : (
        <ul style={{ listStyle: 'none', padding: 0 }}>
          {results.map((p) => (
            <li key={p.id} style={row}>
              <Dot p={p} />
              <strong>{p.id}</strong>
              <span>{reason(p)}</span>
              <span>→ {p.action ?? '—'}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
