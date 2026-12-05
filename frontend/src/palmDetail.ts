import { Frustum, Matrix4, Sphere, Vector3 } from 'three'
import type { PerspectiveCamera } from 'three'
import type { TerrainHeight } from './estate'

export const PALM_HEIGHT = 7
const MAX_DETAILED_PALMS = 40
const ENTER_PIXELS = 42
const EXIT_PIXELS = 32
const CROWN_OFFSET = 2.15
const CROWN_RADIUS = 2.3
const VERTICAL_STRETCH = 3

function crownVisible(
  origin: Vector3,
  right: Vector3,
  index: number,
  centers: readonly Vector3[],
  heightAt: TerrainHeight,
): boolean {
  const palm = centers[index]
  for (const offset of [0, -1.7, 1.7]) {
    const dx = palm.x + right.x * offset - origin.x
    const dy = palm.y + CROWN_OFFSET + right.y * offset - origin.y
    const dz = palm.z + right.z * offset - origin.z
    const steps = Math.ceil(Math.hypot(dx, dz) / 3)
    let terrainBlocks = false
    for (let step = 1; step < steps; step++) {
      const t = step / steps
      if (heightAt(origin.x + dx * t, origin.z + dz * t) > origin.y + dy * t) {
        terrainBlocks = true
        break
      }
    }
    if (terrainBlocks) continue

    // Stretch the vertical axis so a ray-to-sphere test represents a flattened crown.
    const stretchedY = dy * VERTICAL_STRETCH
    const lengthSquared = dx * dx + stretchedY * stretchedY + dz * dz
    const crownBlocks = centers.some((other, otherIndex) => {
      if (otherIndex === index) return false
      const x = other.x - origin.x
      const y = (other.y + CROWN_OFFSET - origin.y) * VERTICAL_STRETCH
      const z = other.z - origin.z
      const t = (x * dx + y * stretchedY + z * dz) / lengthSquared
      if (t <= 0 || t >= 1) return false
      return (x - dx * t) ** 2 + (y - stretchedY * t) ** 2 + (z - dz * t) ** 2 < CROWN_RADIUS ** 2
    })
    if (!crownBlocks) return true
  }
  return false
}

export function selectDetailedPalms(
  camera: PerspectiveCamera,
  viewportHeight: number,
  centers: readonly Vector3[],
  previous: readonly number[],
  heightAt: TerrainHeight,
): number[] {
  camera.updateMatrixWorld()
  const frustum = new Frustum().setFromProjectionMatrix(
    new Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse),
  )
  const sphere = new Sphere(new Vector3(), PALM_HEIGHT * 0.65)
  const viewPosition = new Vector3()
  const focalPixels = camera.projectionMatrix.elements[5] * viewportHeight * 0.5
  const candidates: { index: number; priority: number }[] = []

  centers.forEach((center, index) => {
    viewPosition.copy(center).applyMatrix4(camera.matrixWorldInverse)
    const depth = -viewPosition.z
    if (depth <= camera.near) return
    const retained = previous.includes(index)
    const pixels = PALM_HEIGHT * focalPixels / depth
    if (pixels < (retained ? EXIT_PIXELS : ENTER_PIXELS)) return
    sphere.center.copy(center)
    if (!frustum.intersectsSphere(sphere)) return
    // Prefer visible palms near the center, and keep borderline models stable as the camera moves.
    const screenX = viewPosition.x * camera.projectionMatrix.elements[0] / depth
    const screenY = viewPosition.y * camera.projectionMatrix.elements[5] / depth
    const centerWeight = 1 - 0.25 * Math.min(1, Math.hypot(screenX, screenY))
    candidates.push({ index, priority: pixels * centerWeight * (retained ? 1.12 : 1) })
  })

  candidates.sort((a, b) => b.priority - a.priority)
  const origin = new Vector3().setFromMatrixPosition(camera.matrixWorld)
  const right = new Vector3().setFromMatrixColumn(camera.matrixWorld, 0).normalize()
  const selected: number[] = []
  // Only test the strongest candidates so orbiting does not ray-check the entire estate.
  for (const { index } of candidates.slice(0, MAX_DETAILED_PALMS * 3)) {
    if (crownVisible(origin, right, index, centers, heightAt)) selected.push(index)
    if (selected.length === MAX_DETAILED_PALMS) break
  }
  return selected.sort((a, b) => a - b)
}
