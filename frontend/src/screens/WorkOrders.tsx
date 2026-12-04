import { useCallback, useEffect, useState } from 'react'
import { createWorkOrder, getPalms } from '../api'
import { STATUS_COLOURS } from '../status'
import type { Palm, WorkOrder } from '../types'

const GANGS = ['Gang A (Mandor Ali)', 'Gang B'] // mock gangs (build plan §2)

// The work order a palm was last sent on, read from its "WO-001 -> Gang A" event.
const lastOrder = (p: Palm) => p.events.findLast((e) => e.type === 'work_order')?.detail.split(' ')[0]

export default function WorkOrders({ blockId }: { blockId: string }) {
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

  const flagged = palms.filter((p) => p.status === 'suspected' || p.status === 'at_risk')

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
    <section style={{ maxWidth: 640 }}>
      <h2>Work orders · block {blockId}</h2>
      <p>Flagged palms go to a gang for a field check. No treatment until the field result is in.</p>
      {flagged.length === 0 && <p>No suspected or at-risk palms.</p>}
      <ul style={{ listStyle: 'none', padding: 0 }}>
        {flagged.map((p) => (
          <li key={p.id}>
            <label style={{ display: 'flex', gap: 8, alignItems: 'center', padding: '4px 0' }}>
              <input type="checkbox" checked={picked.has(p.id)} onChange={() => toggle(p.id)} />
              <span aria-hidden style={{ width: 12, height: 12, borderRadius: 6, background: STATUS_COLOURS[p.status] }} />
              <strong>{p.id}</strong>
              <span>{p.status === 'at_risk' ? 'at risk (rule: near an infected palm)' : `suspected (AI ${p.ai_conf.toFixed(2)})`}</span>
              {lastOrder(p) && <em>on {lastOrder(p)}</em>}
            </label>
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
        Send {picked.size} palm{picked.size === 1 ? '' : 's'} to {gang}
      </button>
      {created && (
        <p role="status">
          {created.id} created: {created.palm_ids.length} palms to {created.gang}.
        </p>
      )}
      {error && <p role="alert" style={{ color: STATUS_COLOURS.confirmed }}>{error}</p>}
    </section>
  )
}
