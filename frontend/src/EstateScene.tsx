import { Suspense, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import type { ComponentRef, ReactNode } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import EstateSky from './EstateSky'
import { OrbitControls, useGLTF, useTexture } from '@react-three/drei'
import * as THREE from 'three'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'
import { ESTATE_SIZE, NOISE_DEFAULTS, palmPositions, terrainHeight } from './estate'
import type { PalmPosition, TerrainHeight } from './estate'
import { PALM_HEIGHT, selectDetailedPalms } from './palmDetail'
import { groundBlendMap } from './groundBlend'
import InspectionLayer from './inspection/InspectionLayer'
import InspectionOverlay from './inspection/InspectionOverlay'
import { flaggedPalms } from './inspection/flagged'
import { useInspection } from './inspection/state'
import { useTwinJob } from './inspection/useTwinJob'

const palmMaterial = new THREE.MeshLambertMaterial({ color: '#284438' })
const trunkMaterial = new THREE.MeshLambertMaterial({ color: '#66513d' })
const shadowCasterMaterial = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false })
const GROUND_TILE_SIZE = 4
const DEFAULT_CAMERA_POSITION: [number, number, number] = [-16.36422, 18.70582, 40.66482]
const ESTATE_ORBIT_ANCHOR: [number, number, number] = [0, 2, 0]
const ORBIT_IDLE_MS = 35_000
const groundSurfaces = {
  blended: 'Blended',
  '/textures/laterite-soil.png': 'Laterite soil',
  '/textures/low-grass.png': 'Low grass',
  '/textures/leaf-litter.png': 'Leaf litter',
} as const
type GroundSurface = keyof typeof groundSurfaces
const hillColor = new THREE.Color('#e25b53')
const valleyColor = new THREE.Color('#f4c631')
const flatColor = new THREE.Color('white')
const trunkGeometry = new THREE.CylinderGeometry(.2, .32, 5.5, 5).translate(0, 2.75, 0)
const fronds = Array.from({ length: 8 }, (_, index) =>
  new THREE.SphereGeometry(1, 5, 3)
    .scale(1.8, .23, .64)
    .rotateZ(-.24)
    .translate(1.3, 5.7, 0)
    .rotateY(index * Math.PI / 4),
)
const crownGeometry = mergeGeometries(fronds)
fronds.forEach(geometry => geometry.dispose())

function configureGroundTexture(texture: THREE.Texture) {
  texture.colorSpace = THREE.SRGBColorSpace
  texture.wrapS = texture.wrapT = THREE.MirroredRepeatWrapping
  texture.repeat.setScalar(ESTATE_SIZE / GROUND_TILE_SIZE)
  texture.anisotropy = 8
  texture.needsUpdate = true
}

function GroundSurfaceMaterial({ surface }: { surface: Exclude<GroundSurface, 'blended'> }) {
  const texture = useTexture(surface, configureGroundTexture)
  return <meshLambertMaterial map={texture} />
}

function BlendedGroundMaterial({ heightAt, palms, seed }: {
  heightAt: TerrainHeight
  palms: PalmPosition[]
  seed: number
}) {
  const [soil, grass, litter] = useTexture(
    ['/textures/laterite-soil.png', '/textures/low-grass.png', '/textures/leaf-litter.png'],
    textures => textures.forEach(configureGroundTexture),
  )
  const weights = useMemo(() => groundBlendMap(heightAt, palms, seed), [heightAt, palms, seed])
  useEffect(() => () => weights.dispose(), [weights])
  return <meshLambertMaterial key={weights.uuid} map={soil} onBeforeCompile={shader => {
    shader.uniforms.groundWeights = { value: weights }
    shader.uniforms.grassMap = { value: grass }
    shader.uniforms.litterMap = { value: litter }
    shader.fragmentShader = `uniform sampler2D groundWeights, grassMap, litterMap;\n${shader.fragmentShader}`
      .replace('#include <map_fragment>', `
        vec3 weights = texture2D(groundWeights, vMapUv / ${(ESTATE_SIZE / GROUND_TILE_SIZE).toFixed(1)}).rgb;
        vec3 soil = texture2D(map, vMapUv).rgb;
        vec3 grass = texture2D(grassMap, vMapUv).rgb;
        vec3 litter = texture2D(litterMap, vMapUv).rgb;
        diffuseColor.rgb *= soil * weights.r + grass * weights.g + litter * weights.b;
      `)
  }} />
}

function Ground({ heightAt, showElevation, surface, palms, seed }: {
  heightAt: TerrainHeight
  showElevation: boolean
  surface: GroundSurface
  palms: PalmPosition[]
  seed: number
}) {
  const geometry = useMemo(() => {
    const ground = new THREE.PlaneGeometry(ESTATE_SIZE, ESTATE_SIZE, 300, 300)
    ground.rotateX(-Math.PI / 2)
    const positions = ground.attributes.position
    const colors = new Float32Array(positions.count * 3)
    const color = new THREE.Color()
    for (let i = 0; i < positions.count; i++) {
      const height = heightAt(positions.getX(i), positions.getZ(i))
      positions.setY(i, height)
      const strength = THREE.MathUtils.smoothstep(Math.abs(height), 0.15, 3)
      color.copy(flatColor).lerp(height < 0 ? valleyColor : hillColor, strength)
      color.toArray(colors, i * 3)
    }
    ground.computeVertexNormals()
    ground.setAttribute('color', new THREE.BufferAttribute(colors, 3))
    return ground
  }, [heightAt])
  useEffect(() => () => geometry.dispose(), [geometry])
  return (
    <mesh geometry={geometry} receiveShadow>
      {showElevation
        ? <meshBasicMaterial vertexColors toneMapped={false} />
        : <Suspense fallback={<meshLambertMaterial color="#8a5339" />}>
            {surface === 'blended'
              ? <BlendedGroundMaterial heightAt={heightAt} palms={palms} seed={seed} />
              : <GroundSurfaceMaterial surface={surface} />}
          </Suspense>}
    </mesh>
  )
}

function SpacingRings({ heightAt, palms }: { heightAt: TerrainHeight; palms: PalmPosition[] }) {
  const positions = useMemo(() => {
    const segments = 24
    const vertices = new Float32Array(palms.length * segments * 6)
    let offset = 0
    for (const palm of palms) {
      const points = Array.from({ length: segments }, (_, index) => {
        const angle = index * Math.PI * 2 / segments
        const x = palm.x + palm.radius * Math.cos(angle)
        const z = palm.z + palm.radius * Math.sin(angle)
        return [x, heightAt(x, z) + 0.04, z]
      })
      for (let i = 0; i < segments; i++) {
        vertices.set(points[i], offset)
        vertices.set(points[(i + 1) % segments], offset + 3)
        offset += 6
      }
    }
    return vertices
  }, [heightAt, palms])
  return (
    <lineSegments>
      <bufferGeometry>
        <bufferAttribute attach="attributes-position" args={[positions, 3]} />
      </bufferGeometry>
      <lineBasicMaterial color="#1763cf" />
    </lineSegments>
  )
}

function PalmProxies({ heightAt, palms, shadowOnly = false }: {
  heightAt: TerrainHeight
  palms: PalmPosition[]
  shadowOnly?: boolean
}) {
  const meshes = useMemo(() => {
    const trunk = new THREE.InstancedMesh(trunkGeometry, shadowOnly ? shadowCasterMaterial : trunkMaterial, palms.length)
    const crown = new THREE.InstancedMesh(crownGeometry, shadowOnly ? shadowCasterMaterial : palmMaterial, palms.length)
    trunk.castShadow = crown.castShadow = shadowOnly
    const matrix = new THREE.Matrix4()
    palms.forEach((palm, index) => {
      matrix.makeRotationY(palm.rotation)
      matrix.setPosition(palm.x, heightAt(palm.x, palm.z), palm.z)
      trunk.setMatrixAt(index, matrix)
      crown.setMatrixAt(index, matrix)
    })
    return [trunk, crown]
  }, [heightAt, palms, shadowOnly])
  useEffect(() => () => meshes.forEach(mesh => mesh.dispose()), [meshes])
  return <>{meshes.map((mesh, index) => <primitive key={index} object={mesh} />)}</>
}

function EstateLighting({ heightAt, palms }: { heightAt: TerrainHeight; palms: PalmPosition[] }) {
  const sun = useRef<THREE.DirectionalLight>(null)
  const invalidate = useThree(state => state.invalidate)
  useLayoutEffect(() => {
    if (sun.current) sun.current.shadow.needsUpdate = true
    invalidate()
  }, [heightAt, palms, invalidate])

  return (
    <>
      <hemisphereLight intensity={0.72} />
      <directionalLight
        ref={sun}
        position={[-180, 260, 120]}
        intensity={3.1}
        castShadow
        shadow-autoUpdate={false}
        shadow-mapSize={[4096, 4096]}
        shadow-camera-left={-430}
        shadow-camera-right={430}
        shadow-camera-top={430}
        shadow-camera-bottom={-430}
        shadow-camera-near={1}
        shadow-camera-far={1000}
        shadow-normalBias={0.15}
      />
      {/* The same low-poly silhouettes cast shadows at every camera distance. */}
      <PalmProxies heightAt={heightAt} palms={palms} shadowOnly />
    </>
  )
}

function DetailedPalms({ heightAt, palms }: { heightAt: TerrainHeight; palms: PalmPosition[] }) {
  const { scene } = useGLTF('/models/healthy-single.glb')
  const materials = useMemo(() => {
    const copies = new Map<THREE.Material, THREE.Material>()
    scene.traverse(object => {
      if (!(object instanceof THREE.Mesh)) return
      for (const material of [object.material].flat() as THREE.Material[]) {
        if (copies.has(material)) continue
        const copy = material.clone()
        // The baked palm colors should respond to light like foliage.
        if (copy instanceof THREE.MeshStandardMaterial) copy.metalness = 0
        copies.set(material, copy)
      }
    })
    return copies
  }, [scene])
  useEffect(() => () => materials.forEach(material => material.dispose()), [materials])
  const meshes = useMemo(() => {
    scene.updateMatrixWorld(true)
    const bounds = new THREE.Box3().setFromObject(scene)
    const center = bounds.getCenter(new THREE.Vector3())
    const height = bounds.max.y - bounds.min.y
    const scale = PALM_HEIGHT / height
    const normalize = new THREE.Matrix4().makeScale(scale, scale, scale)
      .multiply(new THREE.Matrix4().makeTranslation(-center.x, -bounds.min.y, -center.z))
    const result: THREE.InstancedMesh[] = []
    scene.traverse(object => {
      if (!(object instanceof THREE.Mesh)) return
      const original: THREE.Material | THREE.Material[] = object.material
      const material = Array.isArray(original)
        ? original.map(source => materials.get(source) ?? source)
        : materials.get(original) ?? original
      const instances = new THREE.InstancedMesh(object.geometry, material, palms.length)
      palms.forEach((palm, index) => {
        const matrix = new THREE.Matrix4().compose(
          new THREE.Vector3(palm.x, heightAt(palm.x, palm.z), palm.z),
          new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), palm.rotation),
          new THREE.Vector3(1, 1, 1),
        ).multiply(normalize).multiply(object.matrixWorld)
        instances.setMatrixAt(index, matrix)
      })
      instances.instanceMatrix.needsUpdate = true
      result.push(instances)
    })
    return result
  }, [scene, materials, heightAt, palms])
  useEffect(() => () => meshes.forEach(mesh => mesh.dispose()), [meshes])
  return <>{meshes.map((mesh, index) => <primitive key={index} object={mesh} />)}</>
}

function EstatePalms({ heightAt, palms }: { heightAt: TerrainHeight; palms: PalmPosition[] }) {
  const [nearby, setNearby] = useState<number[]>([])
  const previous = useRef<number[]>([])
  const centers = useMemo(() => palms.map(palm =>
    new THREE.Vector3(palm.x, heightAt(palm.x, palm.z) + PALM_HEIGHT / 2, palm.z),
  ), [heightAt, palms])
  const lastView = useRef({
    position: new THREE.Vector3(),
    rotation: new THREE.Quaternion(),
    viewport: new THREE.Vector2(),
    centers,
  })
  useFrame(({ camera, size }) => {
    if (!(camera instanceof THREE.PerspectiveCamera)) return
    const view = lastView.current
    if (view.centers === centers && view.position.equals(camera.position) && view.rotation.equals(camera.quaternion)
      && view.viewport.x === size.width && view.viewport.y === size.height) return
    view.centers = centers
    view.position.copy(camera.position)
    view.rotation.copy(camera.quaternion)
    view.viewport.set(size.width, size.height)
    const next = selectDetailedPalms(camera, size.height, centers, previous.current, heightAt)
    if (next.length === previous.current.length && next.every((index, i) => index === previous.current[i])) return
    previous.current = next
    setNearby(next)
  })
  const detail = useMemo(() => palms.filter((_, index) => nearby.includes(index)), [palms, nearby])
  const distant = useMemo(() => palms.filter((_, index) => !nearby.includes(index)), [palms, nearby])
  return (
    <Suspense fallback={<PalmProxies heightAt={heightAt} palms={palms} />}>
      <PalmProxies heightAt={heightAt} palms={distant} />
      {detail.length > 0 && <DetailedPalms heightAt={heightAt} palms={detail} />}
    </Suspense>
  )
}

function EstateOrbit({ paused }: { paused: boolean }) {
  const controls = useRef<ComponentRef<typeof OrbitControls>>(null)
  const resumeAt = useRef(0)
  // An inspection (scenes 5-7) drives the camera; the idle orbit waits until it ends.
  const isPaused = useRef(paused)
  useEffect(() => {
    isPaused.current = paused
    if (!paused) resumeAt.current = performance.now() + ORBIT_IDLE_MS
  }, [paused])

  useEffect(() => {
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)')
    const anchor = new THREE.Vector3(...ESTATE_ORBIT_ANCHOR)
    const vertical = new THREE.Vector3(0, 1, 0)
    const offset = new THREE.Vector3()
    let lastTick = performance.now()
    const timer = window.setInterval(() => {
      const now = performance.now()
      const seconds = Math.min((now - lastTick) / 1000, 0.1)
      lastTick = now
      const orbit = controls.current
      if (!orbit || isPaused.current || now < resumeAt.current || reducedMotion.matches || document.hidden) return

      offset.copy(orbit.object.position).sub(orbit.target).applyAxisAngle(vertical, seconds * 0.065)
      orbit.target.lerp(anchor, 1 - Math.exp(-seconds * 2))
      orbit.object.position.copy(orbit.target).add(offset)
      orbit.update()
    }, 1000 / 30)
    return () => window.clearInterval(timer)
  }, [])

  return (
    <OrbitControls
      ref={controls}
      makeDefault
      target={ESTATE_ORBIT_ANCHOR}
      maxPolarAngle={Math.PI / 2.05}
      minDistance={8}
      maxDistance={2400}
      onStart={() => { resumeAt.current = Infinity }}
      onEnd={() => { resumeAt.current = performance.now() + ORBIT_IDLE_MS }}
    />
  )
}

export default function EstateScene({ children }: { children: ReactNode }) {
  const [surface, setSurface] = useState<GroundSurface>('blended')
  const [showElevation, setShowElevation] = useState(false)
  const [hillHeight, setHillHeight] = useState(NOISE_DEFAULTS.hillHeight)
  const [dipDepth, setDipDepth] = useState(NOISE_DEFAULTS.dipDepth)
  const [terrainScale, setTerrainScale] = useState(NOISE_DEFAULTS.terrainScale)
  const [seed, setSeed] = useState(42)
  const palms = useMemo(() => palmPositions(seed), [seed])
  const heightAt = useMemo(() => terrainHeight(hillHeight, dipDepth, seed, terrainScale), [hillHeight, dipDepth, seed, terrainScale])
  const [inspection, dispatch] = useInspection()
  useTwinJob(inspection, dispatch)
  const flagged = useMemo(() => flaggedPalms(palms), [palms])
  useEffect(() => dispatch({ type: 'reset' }), [palms, dispatch])
  // The twin stands where its palm was, so that palm's generic model steps aside.
  const twinIndex = inspection.twin?.index
  const standingPalms = useMemo(() => twinIndex === undefined ? palms : palms.filter((_, index) => index !== twinIndex), [palms, twinIndex])
  const tools = useRef<HTMLDetailsElement>(null)
  return (
    <section className="estate" aria-label="Estate view">
      <div className="estate-canvas">
        <Suspense fallback={<p className="estate-loading" role="status">Loading estate and palm models…</p>}>
          <Canvas shadows="percentage" camera={{ position: DEFAULT_CAMERA_POSITION, fov: 45, far: 4000 }} frameloop={inspection.phase === 'idle' ? 'demand' : 'always'}>
            <EstateSky />
            <EstateLighting heightAt={heightAt} palms={palms} />
            <Ground heightAt={heightAt} showElevation={showElevation} surface={surface} palms={palms} seed={seed} />
            <SpacingRings heightAt={heightAt} palms={palms} />
            <EstatePalms key={seed} heightAt={heightAt} palms={standingPalms} />
            <InspectionLayer state={inspection} dispatch={dispatch} flagged={flagged} palms={palms} heightAt={heightAt} />
            <EstateOrbit paused={inspection.phase !== 'idle'} />
          </Canvas>
        </Suspense>
      </div>
      <InspectionOverlay state={inspection} dispatch={dispatch} flagged={flagged} onWorkOrder={() => {
        if (tools.current) tools.current.open = true
      }} />
      <details ref={tools} className="estate-tools">
        <summary className="estate-tools-trigger" aria-label="Estate controls and work orders" title="Estate controls and work orders">
          <span aria-hidden="true">⚙</span>
        </summary>
        <div className="estate-tools-panel">
          <header className="estate-heading">
            <h1>GanoLoop</h1>
            <h2 id="estate-title">Estate view</h2>
            <p>{palms.length} palms · {ESTATE_SIZE} × {ESTATE_SIZE} m · Blue rings show spacing</p>
            {showElevation && <p className="estate-legend">
              <span><i style={{ background: '#e25b53' }} aria-hidden="true" /> Hill</span>
              <span><i style={{ background: 'white' }} aria-hidden="true" /> Flat</span>
              <span><i style={{ background: '#f4c631' }} aria-hidden="true" /> Dip</span>
            </p>}
          </header>
          <details className="estate-settings">
            <summary>Estate settings</summary>
            <div className="estate-controls estate-noise">
              <fieldset>
                <legend>Terrain elevation</legend>
                <label>Terrain feature size <span>{terrainScale} m</span>
                  <input type="range" min="15" max="300" value={terrainScale} onChange={event => setTerrainScale(event.target.valueAsNumber)} />
                </label>
                <label>Hill height <span>{hillHeight} m</span>
                  <input type="range" min="0" max="100" value={hillHeight} onChange={event => setHillHeight(event.target.valueAsNumber)} />
                </label>
                <label>Dip depth <span>{dipDepth} m</span>
                  <input type="range" min="0" max="100" value={dipDepth} onChange={event => setDipDepth(event.target.valueAsNumber)} />
                </label>
              </fieldset>
            </div>
          </details>
          <div className="estate-controls estate-actions">
            <label>
              Ground surface{' '}
              <select value={surface} onChange={event => {
                setSurface(event.target.value as GroundSurface)
                setShowElevation(false)
              }}>
                {Object.entries(groundSurfaces).map(([value, label]) =>
                  <option key={value} value={value}>{label}</option>
                )}
              </select>
            </label>
            <button type="button" aria-pressed={showElevation} onClick={() => setShowElevation(value => !value)}>
              Show elevation colors
            </button>
            <button type="button" onClick={() => setSeed(value => value + 1)}>Regenerate estate</button>
          </div>
          {children}
        </div>
      </details>
    </section>
  )
}
