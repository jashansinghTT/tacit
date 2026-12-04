// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useLayoutEffect, useRef, useState, type CSSProperties, type ReactNode, type Ref } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { useFrame, useThree } from '@react-three/fiber'
import * as THREE from 'three'

const world = new THREE.Vector3()
const eye = new THREE.Vector3()

interface HtmlProps {
  position?: [number, number, number]
  /** Centre the label on the point instead of hanging it from its top-left corner. */
  center?: boolean
  /** z-index for the nearest and the farthest label, like drei's `zIndexRange`. */
  zIndexRange?: [number, number]
  style?: CSSProperties
  className?: string
  children?: ReactNode
  ref?: Ref<HTMLDivElement>
}

/**
 * A screen-space HTML label pinned to a point in the scene: drei's `<Html>` without its transform,
 * occlusion and portal modes, which TT-Robotics does not use. drei unmounts its private React root
 * synchronously inside a layout effect, which React 19 reports as a console error every time a
 * canvas with labels unmounts; this one defers that unmount to the next task.
 */
export function Html({ position, center, zIndexRange = [16777271, 0], style, className, children, ref }: HtmlProps) {
  const { gl, camera, size, events } = useThree()
  const group = useRef<THREE.Group>(null)
  const [el] = useState(() => document.createElement('div'))
  const root = useRef<Root | null>(null)
  const target = (events.connected ?? gl.domElement.parentNode) as HTMLElement | null

  useLayoutEffect(() => {
    // A fresh host per mount: the previous root may still be waiting to unmount (StrictMode
    // mounts effects twice), and two roots must never share a container.
    const host = document.createElement('div')
    el.appendChild(host)
    const r = createRoot(host)
    root.current = r
    el.style.cssText = 'position:absolute;top:0;left:0;transform-origin:0 0;'
    target?.appendChild(el)
    return () => {
      // Leave the page now; let React tear the root down once it has finished rendering.
      root.current = null
      host.remove()
      el.remove()
      setTimeout(() => r.unmount(), 0)
    }
  }, [el, target])

  useLayoutEffect(() => {
    root.current?.render(
      <div ref={ref} className={className} style={{ position: 'absolute', transform: center ? 'translate3d(-50%,-50%,0)' : undefined, ...style }}>
        {children}
      </div>,
    )
  })

  useFrame(() => {
    const g = group.current
    if (!g) return
    world.setFromMatrixPosition(g.matrixWorld)
    eye.setFromMatrixPosition(camera.matrixWorld)
    const dist = world.distanceTo(eye)
    world.project(camera)
    const inView = world.z > -1 && world.z < 1
    el.style.display = inView ? '' : 'none'
    if (!inView) return
    const x = (world.x * 0.5 + 0.5) * size.width
    const y = (-world.y * 0.5 + 0.5) * size.height
    el.style.transform = `translate3d(${x}px,${y}px,0)`
    if (camera instanceof THREE.PerspectiveCamera || camera instanceof THREE.OrthographicCamera) {
      const a = (zIndexRange[1] - zIndexRange[0]) / (camera.far - camera.near)
      el.style.zIndex = String(Math.round(a * dist + zIndexRange[1] - a * camera.far))
    }
  })

  return <group ref={group} position={position} />
}
