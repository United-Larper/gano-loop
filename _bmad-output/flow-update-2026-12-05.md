---
title: "GanoLoop flow update (5 Dec)"
status: note (not yet folded into the brief, spine or tickets)
created: "2026-12-05"
---

# GanoLoop flow update (5 Dec)

The product flow is changing. This note is the single place that records the change until the team
syncs (next `git pull`), after which it gets folded into the brief, the architecture spine and the tickets.

## The new flow (as decided by the team)

1. **Satellite view.** The flow starts from a satellite view of the estate, as in the original idea.
   From it we identify which palm trees are potentially damaged.
   - **The satellite part is demo only.** The page shows an animation of a satellite taking photos of
     the estate. Detection itself still runs on the block image the detector already handles, so the
     detector doesn't change.
2. **Drone moves to the flagged palms.** The drone visits only the trees the AI flagged. For each one it
   takes pictures from four sides: front, back, left and right.
   - **In the demo, the drone is simulated in the web app.** The page animates the drone flying to the
     flagged tree, then plays a photo-taking animation.
   - **In the pitch,** we say that in a real deployment a physical drone flies the same route, following
     the 3D model.
   - **The four photos per tree** will be provided by the team later.
3. **3D imagery pipeline.** The drone's pictures are sent to the Hi3D API/MCP, which produces a 3D model
   of the palm. The website shows that model.
   - **The Hi3D call happens live in the demo.**
   - **Fallback:** if the live call fails, the site shows the model from the first run that worked
     (kept from an earlier successful call).

**Where it sits in the loop:** the drone visit and its 3D model check what the AI flagged. They come
right after detection and before the work order. The rest of the loop (action plan, work orders, field
check, re-survey, retrain) stays as it is.

```
satellite animation -> AI detects + flags palms -> drone animation to each flagged palm
  -> 4 photos -> Hi3D 3D model (live, cached fallback) -> manager checks the flag
  -> action plan -> work order -> field check -> re-survey -> retrain
```

## What this changes in the current docs (Claude's notes, to check at sync)

- **AD-11 is reversed.** The spine says Hi3D assets are made ahead of time and the app never calls Hi3D
  at runtime (`arch-spine-ganoloop.md` AD-11, and "Spend: no metered runtime APIs"). Step 3 is a live
  Hi3D call, with the cached first successful model as the fallback. The spine had already listed
  "generating a palm's 3D model from a field photo through the Hi3D API" as deferred until after
  Saturday's Hi3D workshop; this update promotes it.
- **The 3D view's meaning shifts.** Today (brief step 3, G-04, G-15) the 3D block is built from three
  generic pre-made palm models tinted by status. In the new flow, each flagged palm also gets its own
  model generated from its drone photos.
- **A new step between detection and work orders.** The drone visit and 3D model are a check on the AI
  flag, so the action plan and work order screens come after it.
- **INV-1 still holds.** Severity and confirmed status still come only from the field check. The drone
  check is a look at the flag, not a field truth.
- **New frontend work:** a satellite-capture animation, a drone fly-to-tree and photo animation, and a
  view for the generated 3D model.

## Answered (5 Dec)

- **Satellite:** demo only, shown as an animation. The detector doesn't change.
- **Drone:** simulated in the web app, with a fly-to-tree animation and a photo-taking animation. A real
  drone is the real-world version, told in the pitch.
- **Angles:** front, back, left and right (four photos per flagged palm).
- **Photos:** provided by the team later.
- **Hi3D:** called live in the demo. On error, show the model from the first run that worked.
- **Scope of the drone:** it photographs only the flagged trees.
- **Place in the loop:** checks what the AI flagged, before the work order.

## Still open for the sync

None from this round.
