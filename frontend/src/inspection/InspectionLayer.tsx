import { Component, Suspense, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import type { Dispatch, ReactNode, RefObject } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { useGLTF } from '@react-three/drei'
import * as THREE from 'three'
import type { PalmPosition, TerrainHeight } from '../estate'
import { PALM_HEIGHT } from '../palmDetail'
import { STATUS_COLOURS } from '../status'
import type { FlaggedPalm } from './flagged'
import type { Inspection, InspectionAction } from './state'
import { VIEWS } from './symptoms'
import { BUNDLED_TWIN_URL } from './useTwinJob'
import './scene.css'

// Seconds for each beat of scenes 5-7.
const FLY_S = 4.5
const SETTLE_S = 0.5
const MOVE_S = 1.5
const HOLD_S = 0.8
const FLASH_S = 0.15
const MIN_BUILD_S = 3.5
const ASSEMBLE_S = 1.4
const TOUR_SEGMENT_S = 2.6
// Metres.
const PHOTO_RADIUS = 9
const PHOTO_HEIGHT = 4.5
const DRONE_SIZE = 1.4
const PHOTO_SIZE = { width: 480, height: 360 }

type Controls = { enabled: boolean; target: THREE.Vector3; update(): void }

const MARKER_COLOUR = STATUS_COLOURS.suspected
const ringGeometry = new THREE.RingGeometry(2.6, 3.1, 40).rotateX(-Math.PI / 2)
const beamGeometry = new THREE.CylinderGeometry(.18, .18, 16, 8, 1, true).translate(0, 8, 0)
const hitGeometry = new THREE.CylinderGeometry(3, 3, PALM_HEIGHT + 2, 8).translate(0, (PALM_HEIGHT + 2) / 2, 0)
const scanGeometry = new THREE.TorusGeometry(3.2, .06, 6, 48).rotateX(Math.PI / 2)
const markerMaterial = new THREE.MeshBasicMaterial({ color: MARKER_COLOUR, transparent: true, opacity: .85, side: THREE.DoubleSide })
const beamMaterial = new THREE.MeshBasicMaterial({ color: MARKER_COLOUR, transparent: true, opacity: .35, depthWrite: false })
const hitMaterial = new THREE.MeshBasicMaterial({ visible: false })
const scanMaterial = new THREE.MeshBasicMaterial({ color: '#7fd6ff', transparent: true, opacity: .8 })
const photoCamera = new THREE.PerspectiveCamera(55, 4 / 3, .1, 4000)
const point = new THREE.Vector3() // scratch for projecting labels

const ease = (t: number) => {
  const x = THREE.MathUtils.clamp(t, 0, 1)
  return x < .5 ? 4 * x ** 3 : 1 - (-2 * x + 2) ** 3 / 2
}

const around = (base: THREE.Vector3, angle: number, radius: number, height: number) =>
  new THREE.Vector3(base.x + Math.cos(angle) * radius, base.y + height, base.z + Math.sin(angle) * radius)

// A drone "photo": render the scene from the drone's pose and crop the canvas to 4:3. This stands in for
// the team's real photos until they are listed in /inspection/manifest.json.
function snapshot(gl: THREE.WebGLRenderer, scene: THREE.Scene, from: THREE.Vector3, to: THREE.Vector3, hidden: THREE.Object3D[]) {
  const canvas = gl.domElement
  photoCamera.aspect = canvas.width / canvas.height
  photoCamera.updateProjectionMatrix()
  photoCamera.position.copy(from)
  photoCamera.lookAt(to)
  const visible = hidden.map(object => object.visible)
  hidden.forEach(object => { object.visible = false })
  gl.render(scene, photoCamera)
  hidden.forEach((object, index) => { object.visible = visible[index] })
  const width = Math.min(canvas.width, canvas.height * 4 / 3)
  const height = width * 3 / 4
  const photo = document.createElement('canvas')
  photo.width = PHOTO_SIZE.width
  photo.height = PHOTO_SIZE.height
  photo.getContext('2d')?.drawImage(canvas, (canvas.width - width) / 2, (canvas.height - height) / 2, width, height,
    0, 0, PHOTO_SIZE.width, PHOTO_SIZE.height)
  return photo.toDataURL('image/jpeg', .85)
}

// Scale a model to `size` along its longest side (or its height) and stand it on the origin.
function normalized(source: THREE.Object3D, size: number, byHeight: boolean) {
  const model = source.clone(true)
  model.updateMatrixWorld(true)
  const bounds = new THREE.Box3().setFromObject(model)
  const extent = bounds.getSize(new THREE.Vector3())
  const scale = size / (byHeight ? extent.y : Math.max(extent.x, extent.y, extent.z))
  const center = bounds.getCenter(new THREE.Vector3())
  const wrapper = new THREE.Group()
  model.position.sub(new THREE.Vector3(center.x, byHeight ? bounds.min.y : center.y, center.z))
  wrapper.add(model)
  wrapper.scale.setScalar(scale)
  wrapper.traverse(object => { if (object instanceof THREE.Mesh) object.castShadow = true })
  return wrapper
}

function placeLabel(element: HTMLElement, at: THREE.Vector3, camera: THREE.Camera, size: { width: number; height: number }) {
  point.copy(at).project(camera)
  const behind = point.z > 1
  element.style.visibility = behind ? 'hidden' : 'visible'
  if (!behind) element.style.transform = `translate(${(point.x + 1) / 2 * size.width}px, ${(1 - point.y) / 2 * size.height}px)`
}

type ScreenLabel = { key: string; at: THREE.Vector3; text: string; className: string; onClick?(): void }

// Labels pinned to points in the scene, as plain DOM beside the canvas. drei's <Html> mounts a React root
// per label, and React 19 errors when those roots unmount mid-render, so these are placed by hand instead.
function ScreenLabels({ labels }: { labels: ScreenLabel[] }) {
  const gl = useThree(three => three.gl)
  const placed = useRef<[ScreenLabel, HTMLElement][]>([])
  useLayoutEffect(() => {
    const host = gl.domElement.parentElement
    if (!host) return
    placed.current = labels.map(label => {
      const element = document.createElement(label.onClick ? 'button' : 'span')
      element.className = label.className
      element.textContent = label.text
      element.style.visibility = 'hidden' // until the first frame places it
      if (label.onClick && element instanceof HTMLButtonElement) {
        element.type = 'button'
        element.addEventListener('click', label.onClick)
      }
      host.appendChild(element)
      return [label, element]
    })
    return () => {
      placed.current.forEach(([, element]) => element.remove())
      placed.current = []
    }
  }, [labels, gl])
  useFrame(({ camera, size }) => {
    for (const [label, element] of placed.current) placeLabel(element, label.at, camera, size)
  })
  return null
}

function FlagMarkers({ flagged, palms, heightAt, onPick }: {
  flagged: FlaggedPalm[]
  palms: PalmPosition[]
  heightAt: TerrainHeight
  onPick(palm: FlaggedPalm): void
}) {
  const [hovered, setHovered] = useState<string | null>(null)
  useEffect(() => () => { document.body.style.cursor = '' }, [])
  const labels = useMemo(() => flagged.flatMap(flag => {
    const palm = palms[flag.index]
    return palm ? [{
      key: flag.id,
      at: new THREE.Vector3(palm.x, heightAt(palm.x, palm.z) + PALM_HEIGHT + 2.5, palm.z),
      text: `Risk ${Math.round(flag.risk * 100)}% · Inspect`,
      className: 'inspect-tag',
      onClick: () => onPick(flag),
    }] : []
  }), [flagged, palms, heightAt, onPick])
  return <><ScreenLabels labels={labels} />{flagged.map(flag => {
    const palm = palms[flag.index]
    if (!palm) return null
    return (
      <group key={flag.id} position={[palm.x, heightAt(palm.x, palm.z), palm.z]}>
        <mesh geometry={ringGeometry} material={markerMaterial} position-y={.08} scale={hovered === flag.id ? 1.15 : 1} />
        <mesh geometry={beamGeometry} material={beamMaterial} />
        <mesh
          geometry={hitGeometry}
          material={hitMaterial}
          onClick={event => {
            if (event.delta > 4) return // a drag of the orbit, not a click
            event.stopPropagation()
            onPick(flag)
          }}
          onPointerOver={event => {
            event.stopPropagation()
            setHovered(flag.id)
            document.body.style.cursor = 'pointer'
          }}
          onPointerOut={() => {
            setHovered(null)
            document.body.style.cursor = ''
          }}
        />
      </group>
    )
  })}</>
}

function DroneModel() {
  const { scene } = useGLTF('/models/drone.glb')
  const model = useMemo(() => normalized(scene, DRONE_SIZE, false), [scene])
  return <primitive object={model} />
}

function TwinModel({ url, onReady }: { url: string; onReady(): void }) {
  const { scene } = useGLTF(url)
  const model = useMemo(() => normalized(scene, PALM_HEIGHT, true), [scene])
  useLayoutEffect(() => { onReady() }, [model, onReady])
  return <primitive object={model} />
}

// A twin whose GLB fails to load falls back to the bundled palm rather than an empty stage.
class TwinBoundary extends Component<{ children: ReactNode; fallback: ReactNode }, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() { return { failed: true } }
  render() { return this.state.failed ? this.props.fallback : this.props.children }
}

function Twin({ url, groupRef, position, onReady }: {
  url: string
  groupRef: RefObject<THREE.Group | null>
  position: THREE.Vector3
  onReady(): void
}) {
  return (
    <group ref={groupRef} position={position}>
      <TwinBoundary key={url} fallback={<Suspense fallback={null}><TwinModel url={BUNDLED_TWIN_URL} onReady={onReady} /></Suspense>}>
        <Suspense fallback={null}><TwinModel url={url} onReady={onReady} /></Suspense>
      </TwinBoundary>
    </group>
  )
}

const HOTSPOTS = [
  { height: PALM_HEIGHT + .4, text: 'Crown · several unopened spear leaves?' },
  { height: 5, text: 'Fronds · yellowing or a collapsed skirt?' },
  { height: .6, text: 'Trunk base · bracket fungus?' },
]

export default function InspectionLayer({ state, dispatch, flagged, palms, heightAt }: {
  state: Inspection
  dispatch: Dispatch<InspectionAction>
  flagged: FlaggedPalm[]
  palms: PalmPosition[]
  heightAt: TerrainHeight
}) {
  const camera = useThree(three => three.camera)
  const get = useThree(three => three.get)
  const drone = useRef<THREE.Group>(null)
  const twin = useRef<THREE.Group>(null)
  const twinReady = useRef(false)
  const phaseStart = useRef<number | null>(null)
  const sent = useRef(new Set<string>())
  const shotsTaken = useRef(0)
  const flashOffAt = useRef<number | null>(null)
  const handedBack = useRef(false)
  const { phase, palm } = state

  // Where the sequence happens: the palm's base, and the side the drone arrives from ("front").
  const plan = useMemo(() => {
    const target = palm && palms[palm.index]
    if (!target) return null
    const base = new THREE.Vector3(target.x, heightAt(target.x, target.z), target.z)
    const side = new THREE.Vector3(camera.position.x - base.x, 0, camera.position.z - base.z)
    if (side.lengthSq() < 1) side.set(1, 0, 0)
    side.normalize()
    const angle0 = Math.atan2(side.z, side.x)
    const start = base.clone().addScaledVector(side, 46).setY(base.y + 24)
    const arrive = around(base, angle0, PHOTO_RADIUS, PHOTO_HEIGHT)
    const middle = start.clone().lerp(arrive, .5).setY(Math.max(start.y, arrive.y) + 6)
    const path = new THREE.CatmullRomCurve3([start, middle, arrive])
    return { base, angle0, path, focus: base.clone().setY(base.y + PALM_HEIGHT / 2) }
    // The plan is fixed when a palm is picked; later camera moves must not reshape it.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [palm, palms, heightAt])

  useEffect(() => {
    phaseStart.current = null
    sent.current.clear()
    if (phase === 'flying') {
      shotsTaken.current = 0
      handedBack.current = false
      twinReady.current = false
    }
    const controls = get().controls as unknown as Controls | null
    if (controls) controls.enabled = phase === 'idle'
  }, [phase, get])

  // While the twin builds, a new job's model may load; it stays hidden until the tour starts.
  const twinUrl = phase === 'building'
    ? (state.job && state.job.state !== 'generating' ? state.job.model_url : null)
    : state.twin?.url ?? null
  const twinIndex = phase === 'building' ? palm?.index : state.twin?.index
  const twinBase = useMemo(() => {
    const target = twinIndex === undefined ? undefined : palms[twinIndex]
    return target ? new THREE.Vector3(target.x, heightAt(target.x, target.z), target.z) : null
  }, [twinIndex, palms, heightAt])

  useLayoutEffect(() => {
    const group = twin.current
    if (!group) return
    // Hidden while building; the tour grows it from flat (useFrame), and at rest it is full size.
    group.visible = phase !== 'building'
    if (phase === 'building') group.scale.set(1, .001, 1)
    if (phase === 'idle') group.scale.setScalar(1)
  })

  const hotspots = useMemo(() => plan ? HOTSPOTS.map(spot => ({
    key: spot.text,
    at: plan.base.clone().setY(plan.base.y + spot.height),
    text: spot.text,
    className: 'inspect-hotspot',
  })) : [], [plan])
  const pick = useCallback((flag: FlaggedPalm) => dispatch({ type: 'start', palm: flag }), [dispatch])

  const once = (key: string, action: InspectionAction) => {
    if (sent.current.has(key)) return
    sent.current.add(key)
    dispatch(action)
  }

  useFrame(({ clock, gl, scene, controls: orbit }, delta) => {
    if (phase === 'idle' || !plan || !drone.current) return
    const now = clock.elapsedTime
    phaseStart.current ??= now
    const t = now - phaseStart.current
    const body = drone.current
    const follow = 1 - Math.exp(-delta * 3)
    const { base, angle0, path, focus } = plan

    if (flashOffAt.current !== null && now >= flashOffAt.current) {
      flashOffAt.current = null
      dispatch({ type: 'flash', on: false })
    }

    if (phase === 'flying') {
      const u = ease(t / FLY_S)
      const position = path.getPointAt(u)
      const heading = path.getTangentAt(Math.min(u, .999)).setY(0).normalize()
      body.position.copy(position)
      body.rotation.set(.12 * Math.sin(u * Math.PI), Math.atan2(heading.x, heading.z), 0)
      camera.position.lerp(position.clone().addScaledVector(heading, -11).setY(position.y + 4.5), follow)
      camera.lookAt(position.clone().lerp(focus, u))
      if (t >= FLY_S) once('arrived', { type: 'arrived' })
      return
    }

    if (phase === 'capturing') {
      const cycle = HOLD_S + MOVE_S
      const k = t < SETTLE_S ? 0 : Math.min(Math.floor((t - SETTLE_S) / cycle), VIEWS.length - 1)
      const local = t < SETTLE_S ? 0 : t - SETTLE_S - k * cycle
      const turn = local < HOLD_S || k === VIEWS.length - 1 ? 0 : ease((local - HOLD_S) / MOVE_S)
      const angle = angle0 + (k + turn) * Math.PI / 2
      const position = around(base, angle, PHOTO_RADIUS, PHOTO_HEIGHT)
      body.position.copy(position)
      body.rotation.set(0, Math.atan2(base.x - position.x, base.z - position.z), 0)
      camera.position.lerp(around(base, angle - .7, 21, 10), follow)
      camera.lookAt(focus)
      // One photo per stop, taken from that stop's pose even when a slow frame has carried the drone past it.
      const holdAt = SETTLE_S + shotsTaken.current * cycle
      if (shotsTaken.current < VIEWS.length && t >= holdAt) {
        const view = VIEWS[shotsTaken.current]
        const stop = around(base, angle0 + shotsTaken.current * Math.PI / 2, PHOTO_RADIUS, PHOTO_HEIGHT)
        const photo = snapshot(gl, scene, stop, base.clone().setY(base.y + 3.6), [body])
        shotsTaken.current += 1
        flashOffAt.current = now + FLASH_S
        dispatch({ type: 'shot', view, snapshot: photo })
      }
      if (shotsTaken.current === VIEWS.length && t >= SETTLE_S + (VIEWS.length - 1) * cycle + HOLD_S) {
        once('photosDone', { type: 'photosDone' })
      }
      return
    }

    if (phase === 'building') {
      const last = angle0 + (VIEWS.length - 1) * Math.PI / 2
      body.position.lerp(around(base, last, 5, PALM_HEIGHT + 5), follow)
      camera.position.lerp(around(base, last - .7 + t * .15, 18, 9), follow)
      camera.lookAt(focus)
      if (twinReady.current && t >= MIN_BUILD_S && state.job && state.job.state !== 'generating') {
        once('twinShown', { type: 'twinShown' })
      }
      return
    }

    // touring: the twin grows in, then the camera visits each hotspot and hands control back.
    if (twin.current) twin.current.scale.set(1, Math.max(ease(t / ASSEMBLE_S), .001), 1)
    if (handedBack.current) return
    const stops = [
      { at: around(base, angle0, 6, PALM_HEIGHT + 5), look: base.clone().setY(base.y + PALM_HEIGHT - .5) },
      { at: around(base, angle0 + 1.2, 7, 5.5), look: base.clone().setY(base.y + 5) },
      { at: around(base, angle0 + 2.2, 4.5, 1.2), look: base.clone().setY(base.y + .8) },
      { at: around(base, angle0 + 3, 16, 8), look: focus },
    ]
    const segment = Math.floor(t / TOUR_SEGMENT_S)
    if (segment >= stops.length) {
      handedBack.current = true
      const controls = orbit as unknown as Controls | null
      if (controls) {
        controls.target.copy(focus)
        controls.enabled = true
        controls.update()
      }
      return
    }
    const stop = stops[segment]
    const blend = 1 - Math.exp(-delta * 2.4)
    camera.position.lerp(stop.at, blend)
    const look = new THREE.Vector3()
    camera.getWorldDirection(look)
    look.multiplyScalar(stop.look.distanceTo(camera.position)).add(camera.position).lerp(stop.look, blend * 1.5)
    camera.lookAt(look)
  })

  return (
    <>
      {phase === 'idle' && <FlagMarkers flagged={flagged} palms={palms} heightAt={heightAt} onPick={pick} />}
      {phase !== 'idle' && (
        <group ref={drone}>
          <Suspense fallback={null}><DroneModel /></Suspense>
        </group>
      )}
      {phase === 'building' && plan && <Scan base={plan.base} />}
      {twinUrl && twinBase && <Twin url={twinUrl} groupRef={twin} position={twinBase} onReady={() => { twinReady.current = true }} />}
      {phase === 'touring' && <ScreenLabels labels={hotspots} />}
    </>
  )
}

// While Hi3D works: rings sweep up and down the palm.
function Scan({ base }: { base: THREE.Vector3 }) {
  const rings = useRef<THREE.Group>(null)
  useFrame(({ clock }) => {
    rings.current?.children.forEach((ring, index) => {
      ring.position.y = (Math.sin(clock.elapsedTime * 1.6 + index * 2.1) * .5 + .5) * PALM_HEIGHT
    })
  })
  return (
    <group ref={rings} position={base}>
      {[0, 1, 2].map(index => <mesh key={index} geometry={scanGeometry} material={scanMaterial} />)}
    </group>
  )
}
