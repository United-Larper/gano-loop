import { DataTexture, LinearFilter, LinearMipmapLinearFilter, MathUtils, RGBAFormat } from 'three'
import { SimplexNoise } from 'three/addons/math/SimplexNoise.js'
import { ESTATE_SIZE } from './estate'
import type { PalmPosition, TerrainHeight } from './estate'

const SIZE = 768
const STEP = ESTATE_SIZE / SIZE
const HALF = ESTATE_SIZE / 2

export function groundBlendMap(heightAt: TerrainHeight, palms: PalmPosition[], seed: number) {
  let state = seed
  const noise = new SimplexNoise({ random() {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0
    return state / 4294967296
  } })
  const stride = SIZE + 4
  const heights = new Float32Array(stride * stride)
  for (let row = 0; row < stride; row++) {
    const z = HALF - (row - 1.5) * STEP
    for (let col = 0; col < stride; col++) {
      heights[row * stride + col] = heightAt((col - 1.5) * STEP - HALF, z)
    }
  }
  const litterCover = new Float32Array(SIZE * SIZE)
  for (const palm of palms) {
    const x = (palm.x + HALF) / STEP - 0.5
    const y = (HALF - palm.z) / STEP - 0.5
    const sin = Math.sin(palm.rotation)
    const cos = Math.cos(palm.rotation)
    const width = 1.8 + 0.7 * (0.5 + 0.5 * cos)
    const length = 3.2 + 1.2 * (0.5 + 0.5 * sin)
    const radius = (length * 1.22 + 0.45) / STEP
    for (let row = Math.max(0, Math.ceil(y - radius)); row <= Math.min(SIZE - 1, Math.floor(y + radius)); row++) {
      for (let col = Math.max(0, Math.ceil(x - radius)); col <= Math.min(SIZE - 1, Math.floor(x + radius)); col++) {
        const dx = (col - x) * STEP
        const dz = (y - row) * STEP
        const along = dx * cos + dz * sin
        const across = dz * cos - dx * sin
        const distance = Math.hypot((along - 0.45) / length, across / width)
        const edge = 0.22 * noise.noise((palm.x + dx) / 1.8 + 43, (palm.z + dz) / 1.8)
        const cover = 1 - MathUtils.smoothstep(distance + edge, 0.15, 1)
        const index = row * SIZE + col
        litterCover[index] += (1 - litterCover[index]) * cover
      }
    }
  }

  const weights = new Uint8Array(SIZE * SIZE * 4)
  for (let row = 0; row < SIZE; row++) {
    const z = HALF - (row + 0.5) * STEP
    for (let col = 0; col < SIZE; col++) {
      const x = (col + 0.5) * STEP - HALF
      const index = row * SIZE + col
      const sample = (row + 2) * stride + col + 2
      const height = heights[sample]
      const slope = Math.hypot(
        heights[sample + 2] - heights[sample - 2],
        heights[sample + 2 * stride] - heights[sample - 2 * stride],
      ) / (4 * STEP)
      const steep = MathUtils.smoothstep(slope, 0.06, 0.32)
      const low = MathUtils.smoothstep(-height, 0.15, 3)
      const patch = 0.55 * noise.noise(x / 100, z / 100)
        + 0.25 * noise.noise(x / 30 + 13, z / 30)
        + 0.14 * noise.noise(x / 8, z / 8 + 17)
        + 0.06 * noise.noise(x / 2 + 31, z / 2)
      const grass = MathUtils.smoothstep(patch + 0.22 * low - 0.43 * steep, -0.25, 0.28)
      const litter = MathUtils.clamp(litterCover[index] * (0.72 + patch * 0.25 - steep * 0.15), 0, 1)
      const offset = index * 4
      weights[offset + 2] = Math.round(255 * litter)
      weights[offset + 1] = Math.round((255 - weights[offset + 2]) * grass)
      weights[offset] = 255 - weights[offset + 1] - weights[offset + 2]
      weights[offset + 3] = 255
    }
  }
  const texture = new DataTexture(weights, SIZE, SIZE, RGBAFormat)
  texture.magFilter = LinearFilter
  texture.minFilter = LinearMipmapLinearFilter
  texture.generateMipmaps = true
  texture.needsUpdate = true
  return texture
}
