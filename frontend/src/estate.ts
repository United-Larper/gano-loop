import { SimplexNoise } from 'three/addons/math/SimplexNoise.js'

export const ESTATE_SIZE = 600
export const PALM_SPACING = 5.5
export const NOISE_DEFAULTS = { terrainScale: 84, hillHeight: 13, dipDepth: 11 }
export type PalmPosition = { x: number; z: number; rotation: number; radius: number }
export type TerrainHeight = (x: number, z: number) => number

function warpedNoise(seed: number, scale: number, fineWeight: number) {
  let state = seed
  const simplex = new SimplexNoise({
    random() {
      state = (Math.imul(state, 1664525) + 1013904223) >>> 0
      return state / 4294967296
    },
  })

  return (x: number, z: number) => {
    const u = x / (scale * 2)
    const v = z / (scale * 2)
    // Bend the broad features before blending in finer detail.
    const warpedU = u + 0.25 * simplex.noise(u * 0.7 + 17, v * 0.7)
    const warpedV = v + 0.25 * simplex.noise(u * 0.7, v * 0.7 + 17)
    return (1 - fineWeight) * simplex.noise(warpedU, warpedV)
      + fineWeight * simplex.noise(warpedU * 2 + 31, warpedV * 2)
  }
}

export function terrainHeight(hillHeight: number, dipDepth: number, seed: number, scale = NOISE_DEFAULTS.terrainScale): TerrainHeight {
  if (hillHeight === 0 && dipDepth === 0) return () => 0
  const noise = warpedNoise(seed ^ 0x48ce34ab, scale, 0.12)
  return (x, z) => {
    const terrain = noise(x, z)
    const strength = Math.min(1, (Math.abs(terrain) - 0.22) / 0.78)
    const limit = terrain > 0 ? hillHeight : -dipDepth
    return strength <= 0 || limit === 0 ? 0 : limit * strength ** 2
  }
}

export function palmPositions(seed: number): PalmPosition[] {
  let state = seed >>> 0
  const random = () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0
    return state / 4294967296
  }
  const palms: PalmPosition[] = []
  // No pair can overlap when the cells are more than one cell apart.
  const cellSize = PALM_SPACING
  const cols = Math.ceil(ESTATE_SIZE / cellSize)
  const cells = Array.from({ length: cols * cols }, () => [] as PalmPosition[])
  const radius = PALM_SPACING / 2
  const plantingWidth = ESTATE_SIZE - PALM_SPACING
  for (let i = 0; i < 180000; i++) {
    const x = (random() - 0.5) * plantingWidth
    const z = (random() - 0.5) * plantingWidth
    const col = Math.floor((x + ESTATE_SIZE / 2) / cellSize)
    const row = Math.floor((z + ESTATE_SIZE / 2) / cellSize)
    let overlaps = false
    for (let r = Math.max(0, row - 1); r <= Math.min(cols - 1, row + 1) && !overlaps; r++) {
      for (let c = Math.max(0, col - 1); c <= Math.min(cols - 1, col + 1) && !overlaps; c++) {
        overlaps = cells[r * cols + c].some(p => (p.x - x) ** 2 + (p.z - z) ** 2 < PALM_SPACING ** 2)
      }
    }
    if (overlaps) continue
    const palm = { x, z, rotation: random() * Math.PI * 2, radius }
    cells[row * cols + col].push(palm)
    palms.push(palm)
  }
  return palms
}
