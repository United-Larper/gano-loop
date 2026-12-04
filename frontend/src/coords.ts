// Pixel to scene metres (spine AD-5). Image-y maps to +z; the camera looks down from +y.
export function toScene(cx: number, cy: number, gsd_m: number): { x: number; z: number } {
  return { x: cx * gsd_m, z: cy * gsd_m }
}
