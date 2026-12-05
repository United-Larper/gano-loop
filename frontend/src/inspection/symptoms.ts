// Symptom labels and the per-palm photo manifest for the inspection overlay (scenes 5-7).
// INV-1: these labels are visual hints only — they never set severity or confirm infection;
// that happens in a field check.

export type View = 'front' | 'right' | 'back' | 'left'

/** Capture order around the palm. */
export const VIEWS: View[] = ['front', 'right', 'back', 'left']

/** A symptom pin on a photo; x, y in 0..1 on the photo. */
export type SymptomLabel = { text: string; x: number; y: number }

export type Shot = { view: View; imageUrl: string | null; labels: SymptomLabel[] }

export type ManifestView = { imageUrl: string | null; labels: SymptomLabel[] }

// Ganoderma visual signs (design doc, scenes 5-7): yellowing fronds, skirt of collapsed
// fronds, several unopened spear leaves, bracket fungus at the trunk base.
export const DEFAULT_LABELS: Record<View, SymptomLabel[]> = {
  front: [
    { text: 'Yellowing fronds', x: 0.34, y: 0.26 },
    { text: 'Bracket fungus at the trunk base', x: 0.52, y: 0.84 },
  ],
  right: [
    { text: 'Skirt of collapsed fronds', x: 0.46, y: 0.54 },
  ],
  back: [
    { text: 'Yellowing fronds', x: 0.58, y: 0.3 },
  ],
  left: [
    { text: 'Several unopened spear leaves', x: 0.5, y: 0.34 },
  ],
}

const isLabel = (value: unknown): value is SymptomLabel =>
  typeof value === 'object' && value !== null &&
  typeof (value as SymptomLabel).text === 'string' &&
  typeof (value as SymptomLabel).x === 'number' &&
  typeof (value as SymptomLabel).y === 'number'

/**
 * Reads /inspection/manifest.json ({ default: {...}, "<palmId>": {...} }).
 * Missing file or entry -> DEFAULT_LABELS with imageUrl null.
 */
export async function loadManifest(palmId: string): Promise<Record<View, ManifestView>> {
  let entry: Partial<Record<View, ManifestView>> | null = null
  try {
    const res = await fetch('/inspection/manifest.json')
    if (res.ok) {
      const manifest = (await res.json()) as Record<string, Partial<Record<View, ManifestView>>>
      entry = manifest[palmId] ?? manifest.default ?? null
    }
  } catch {
    // Missing or unreadable manifest: fall through to the defaults.
  }

  const result = {} as Record<View, ManifestView>
  for (const view of VIEWS) {
    const found = entry?.[view]
    result[view] = {
      imageUrl: typeof found?.imageUrl === 'string' ? found.imageUrl : null,
      labels: Array.isArray(found?.labels) && found.labels.every(isLabel) ? found.labels : DEFAULT_LABELS[view],
    }
  }
  return result
}
