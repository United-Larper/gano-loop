---
title: 'Overlay UI for scenes 5-7 drone inspection'
type: feature
ticket: ''
created: '2026-12-05'
status: built
baseline_revision: '194f361ed9a532ff3e77e972c2c1d85274bb3ff5'
route: oneshot
route_source: pinned
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
followup_review_recommended: false
context:
  - _bmad-output/design-scenes-5-7-inspection.md
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Problem:** Scenes 5-7 of the demo (drone inspection of a flagged palm -> photo strip with symptom labels -> Hi3D 3D twin) have no overlay UI; Claude's integration branch needs the DOM components now, to exact prop types, so they can be wired into `EstateScene` later.

**Approach:** Build pure React DOM components driven entirely by props in `frontend/src/inspection/` (`symptoms.ts`, `CaptureStrip.tsx`, `TwinPanel.tsx`, `inspection.css`) plus `frontend/public/inspection/manifest.json`, matching the spec's prop types verbatim and the look of `src/index.css`. No fetches except the manifest, no three.js, no new dependencies, no edits to existing files.

## Boundaries & Constraints

**Always:** INV-1 — symptom labels are visual hints only; they never set severity or confirm infection; each strip carries "Visual sign · confirm in field check" once. `prefers-reduced-motion` gets a quick fade instead of the shutter flash.

**Never:** No edits to existing files. No three.js or canvas work (Claude's scenes branch owns that). No fetches except `loadManifest` reading `/inspection/manifest.json`. No new dependencies. No GitHub issues, no push.

</intent-contract>

## Implementation Notes

Oneshot route: intent is fully specified in the approved design doc's "Overlay UI (owner: OpenCode)" section, including exact prop types, file list, and copy; a task breakdown would restate it.

## Plan Change Log

<!-- Append-only. Populated by step-04 during review loops. Do not modify or delete existing entries.
     Each entry records: what finding triggered the change, what was amended, what known-bad state
     the amendment avoids, and any KEEP instructions (what worked well and must survive re-derivation).
     Empty until the first bad_plan loopback. -->

## Review Triage Log

### 2026-12-05 — Review pass
- verdicts: 3 findings — high 0, medium 1, low 1, false 1, maybe-false 0
- findings:
  - `[medium]` `[patch]` Capture pins positioned relative to the whole slot, so `y` percentages measured against image + caption, not the photo — verified: `.inspection-slot { position: relative }` is the containing block and the figure is taller than the 6.5rem image whenever captions render, e.g. front `y: 0.84` lands on the caption. Fix applied: wrapped `<img>` + pins in a new `.inspection-slot-photo` wrapper with `position: relative` (CaptureStrip.tsx, inspection.css); build and lint re-run clean.
  - `[low]` `[patch]` React keys derived from label text collide when a view lists two labels with the same text — verified: `loadManifest` accepts any shape-valid labels with no uniqueness rule, and manifest data is author-supplied. Fix applied: keys switched to array index for both pins and caption spans (CaptureStrip.tsx); build and lint re-run clean.
  - `[false]` `[reject]` INV-1 note omitted when shots have images but empty label lists — refuted: the design doc says "Each label carries a small 'Visual sign · confirm in field check' line once per strip"; the note is tied to the presence of labels, so a strip with no labels has nothing to disclaim and INV-1 (labels never set severity) is not implicated.

## Verification

**Commands:**
- `npm run build` in `frontend/` -- expected: tsc and vite build succeed
- `npm run lint` in `frontend/` -- expected: oxlint reports no issues

## Auto Run Result

Status: built
- Summary: overlay UI for scenes 5-7 built to the design doc's prop contract — `symptoms.ts` (View/VIEWS, SymptomLabel, Shot, DEFAULT_LABELS, loadManifest reading /inspection/manifest.json with graceful fallback to defaults), `CaptureStrip.tsx` (four-slot strip in VIEWS order, empty slots show the view name, filled slots show the photo with pins + label texts, active slot highlighted, shutter flash overlay, one "Visual sign · confirm in field check" line per strip), `TwinPanel.tsx` (generating "Building 3D twin with Hi3D… m:ss", ready "3D twin ready (Hi3D, live)", calm fallback with detail, "Create work order" / "Back to estate" buttons), `inspection.css` (matches index.css look, prefers-reduced-motion fade instead of flash), `manifest.json` (default entry, labels only, imageUrl null).
- Files changed:
  - `frontend/src/inspection/symptoms.ts` — views, label types, defaults, manifest loader
  - `frontend/src/inspection/CaptureStrip.tsx` — scene 6 capture strip + flash
  - `frontend/src/inspection/TwinPanel.tsx` — scene 7 twin status panel
  - `frontend/src/inspection/inspection.css` — overlay styles
  - `frontend/public/inspection/manifest.json` — default manifest entry
  - `_bmad-output/plan-overlay-ui-inspection.md` — this plan/run record
- Review findings breakdown: 1 medium + 1 low patched (pin positioning vs photo, label keys by index); 1 finding rejected as false (INV-1 note tied to presence of labels per design doc wording).
- Follow-up review recommendation: false (one medium entry patched; below the first-pass threshold).
- Verification performed: `npm run build` passed (tsc + vite, pre-existing chunk-size warning only); `npm run lint` (oxlint) clean, before and after the review patches.
- Residual risks: components are unwired (by design — Claude's scenes branch integrates them); flash re-trigger behaviour depends on the parent toggling `flash`; manifest entries are shape-checked only lightly (string imageUrl, label objects).
