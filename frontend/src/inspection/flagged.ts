import type { PalmPosition } from '../estate'

// Stand-in for scene 4's risk assessment (Adam) until it lands: a few palms near the estate centre,
// picked the same way for every seed so the demo is repeatable. Adam's output replaces this list.
export type FlaggedPalm = { id: string; index: number; risk: number }

const ANCHORS: { x: number; z: number; risk: number }[] = [
  { x: -14, z: 10, risk: 0.91 },
  { x: 22, z: -6, risk: 0.78 },
  { x: 6, z: 28, risk: 0.64 },
]

export function flaggedPalms(palms: readonly PalmPosition[]): FlaggedPalm[] {
  const taken = new Set<number>()
  return ANCHORS.flatMap(anchor => {
    let best = -1
    let bestDistance = Infinity
    palms.forEach((palm, index) => {
      const distance = (palm.x - anchor.x) ** 2 + (palm.z - anchor.z) ** 2
      if (distance < bestDistance && !taken.has(index)) {
        best = index
        bestDistance = distance
      }
    })
    if (best < 0) return []
    taken.add(best)
    return [{ id: `A01-P${String(best + 1).padStart(4, '0')}`, index: best, risk: anchor.risk }]
  })
}
