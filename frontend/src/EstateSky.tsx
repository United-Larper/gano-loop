import { useEffect, useMemo, useRef } from 'react'
import { useThree } from '@react-three/fiber'
import { CanvasTexture, SRGBColorSpace, Vector3 } from 'three'
import type { Group } from 'three'

const SKY_COLOR = '#75bbf3'

const clouds = [
  [-960, 117, 360, 280],
  [-490, 164, -470, 350],
  [-210, 145, 610, 245],
  [300, 118, -620, 310],
  [480, 185, 570, 380],
  [810, 150, -300, 290],
  [1050, 136, 325, 330],
] as const

function skyTexture(draw: (context: CanvasRenderingContext2D) => void) {
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = 256
  const context = canvas.getContext('2d')
  if (context) draw(context)
  const texture = new CanvasTexture(canvas)
  texture.colorSpace = SRGBColorSpace
  return texture
}

export default function EstateSky() {
  const driftingClouds = useRef<Group>(null)
  const { camera, invalidate } = useThree()
  const textures = useMemo(() => ({
    cloud: skyTexture(context => {
      const puffs = [[45, 151, 40], [88, 136, 54], [130, 118, 66], [171, 140, 47], [210, 151, 40]]
      for (const [x, y, radius] of puffs) {
        const shading = context.createRadialGradient(x, y - 8, radius * 0.4, x, y, radius)
        shading.addColorStop(0, '#ffffff')
        shading.addColorStop(0.58, 'rgba(246, 251, 255, .95)')
        shading.addColorStop(1, 'rgba(217, 234, 250, 0)')
        context.fillStyle = shading
        context.fillRect(x - radius, y - radius, radius * 2, radius * 2)
      }
    }),
    sun: skyTexture(context => {
      const glow = context.createRadialGradient(128, 128, 0, 128, 128, 126)
      glow.addColorStop(0, '#ffffff')
      glow.addColorStop(0.23, '#fff9d6')
      glow.addColorStop(0.25, 'rgba(255, 233, 158, .72)')
      glow.addColorStop(0.57, 'rgba(255, 230, 147, .24)')
      glow.addColorStop(1, 'rgba(255, 230, 147, 0)')
      context.fillStyle = glow
      context.fillRect(0, 0, 256, 256)
    }),
  }), [])

  useEffect(() => () => {
    textures.cloud.dispose()
    textures.sun.dispose()
  }, [textures])

  useEffect(() => {
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)')
    const look = new Vector3()
    let lastTick = performance.now()
    let drift = 0
    const id = window.setInterval(() => {
      const now = performance.now()
      const seconds = (now - lastTick) / 1000
      lastTick = now
      const group = driftingClouds.current
      if (!group || reducedMotion.matches || document.hidden) return
      drift += seconds * 8
      if (camera.getWorldDirection(look).y < -0.62) return
      group.children.forEach((cloud, index) => {
        cloud.position.x = (clouds[index][0] + 1200 + drift) % 2400 - 1200
      })
      invalidate()
    }, 84)
    return () => window.clearInterval(id)
  }, [camera, invalidate])

  return (
    <>
      <color attach="background" args={[SKY_COLOR]} />
      <sprite position={[-870, 250, 580]} scale={[220, 220, 1]}>
        <spriteMaterial map={textures.sun} transparent depthWrite={false} toneMapped={false} />
      </sprite>
      <group ref={driftingClouds}>
        {clouds.map(([x, y, z, width]) => (
          <sprite key={x} position={[x, y, z]} scale={[width, width * 0.58, 1]}>
            <spriteMaterial map={textures.cloud} transparent depthWrite={false} toneMapped={false} />
          </sprite>
        ))}
      </group>
    </>
  )
}
