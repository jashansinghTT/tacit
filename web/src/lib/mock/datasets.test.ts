// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { JobV2 } from '../api/types'
import type { ConvertResult, ValidationReport } from '../datasets'
import { snapshot2 } from './jobs2'
import { dataRoutes, resetData } from './datasets'
import { resetRobotics } from './robotics'

let now = 0
const at = (secs: number) => (now = secs * 1000)
const routes = dataRoutes()

function post(path: string, body: unknown): JobV2 {
  const url = new URL(path, 'http://mock')
  for (const [m, re, handler] of routes) if (m === 'POST' && url.pathname.match(re)) return (handler({ m: url.pathname.match(re)!, url, body }) as { job: JobV2 }).job
  throw new Error(`no route ${path}`)
}
const report = (job: JobV2) => {
  at(30)
  return snapshot2(job.id)!
}

beforeEach(() => {
  now = 0
  vi.spyOn(performance, 'now').mockImplementation(() => now)
  localStorage.clear()
  resetRobotics()
  resetData()
})
afterEach(() => vi.restoreAllMocks())

describe('mock /api/robotics/dataset', () => {
  it('a LeRobot dataset recorded for the reference policy fits it, field by field', () => {
    const job = post('/api/robotics/dataset/validate', { path: '~/datasets/example-pick-bracket-lerobot', model: 'reference-policy' })
    expect(job.cli).toBe("tt robotics dataset validate '~/datasets/example-pick-bracket-lerobot' --model reference-policy --json")
    const done = report(job)
    expect(done.status).toBe('done')
    const r = done.result as unknown as ValidationReport
    expect(r).toMatchObject({ ok: true, format: 'lerobot', episodes: 50, errors: [] })
    expect(r.mapping.map((m) => [m.spec, m.dataset, m.ok])).toEqual([
      ['state.obs', 'observation.state', true],
      ['actions.tcp_delta', 'action[0:3]', true],
      ['actions.yaw_delta', 'action[3]', true],
      ['actions.gripper', 'action[4]', true],
    ])
  })

  it('a ROS 2 bag that does not fit names each field, and the job fails with the report', () => {
    const done = report(post('/api/robotics/dataset/validate', { path: '~/datasets/example-droid-rosbag', model: 'reference-policy' }))
    expect(done.status).toBe('failed')
    const r = done.result as unknown as ValidationReport
    expect(r.ok).toBe(false)
    expect(r.errors.map((e) => [e.field, e.problem])).toEqual([
      ['state.obs', 'missing state group'],
      ['actions.tcp_delta', 'missing action group'],
      ['actions.yaw_delta', 'missing action group'],
      ['actions.gripper', 'missing action group'],
    ])
    // what the bag records that this policy does not read is listed, not counted as a fit or a failure
    expect(r.mapping.filter((m) => m.used === false).map((m) => m.dataset)).toContain('/camera/wrist/image_raw')
  })

  it('the same bag against GR00T N1.7: its cameras, joints and gripper fit, its end-effector pose is missing', () => {
    localStorage.setItem('tt-robotics.mock.robotics', 'ready')
    resetRobotics()
    at(1)
    const r = report(post('/api/robotics/dataset/validate', { path: '~/datasets/example-droid-rosbag', model: 'gr00t' })).result as unknown as ValidationReport
    expect(r.errors.map((e) => e.field)).toEqual(['state.eef_9d', 'actions.eef_9d'])
    expect(r.mapping.find((m) => m.spec === 'images.exterior_image_1_left')).toMatchObject({ ok: true, note: '1280×720' })
  })

  it('refuses before a job: a policy still starting (as GET /spec), and no path', () => {
    expect(() => post('/api/robotics/dataset/validate', { path: '~/x', model: 'gr00t' })).toThrow(expect.objectContaining({ status: 503 }))
    expect(() => post('/api/robotics/dataset/validate', { path: ' ', model: 'reference-policy' })).toThrow(expect.objectContaining({ status: 400 }))
  })

  it('a path with no dataset fails at reading it', () => {
    const done = report(post('/api/robotics/dataset/validate', { path: '~/nothing-here', model: 'reference-policy' }))
    expect(done.status).toBe('failed')
    expect((done.error as { cause: string }).cause).toBe('No dataset at ~/nothing-here')
  })

  it('converts the bag to LeRobot next to it, and the copy validates like the bag', () => {
    const job = post('/api/robotics/dataset/convert', { src: '~/datasets/example-droid-rosbag', to: 'lerobot' })
    expect(job.cli).toBe("tt robotics dataset convert '~/datasets/example-droid-rosbag' --to lerobot --json")
    const done = report(job)
    expect(done.result as unknown as ConvertResult).toMatchObject({ ok: true, from: 'rosbag2', to: 'lerobot', dst: '~/datasets/example-droid-rosbag-lerobot', episodes: 12 })
    now = 0
    const r = report(post('/api/robotics/dataset/validate', { path: '~/datasets/example-droid-rosbag-lerobot', model: 'reference-policy' })).result as unknown as ValidationReport
    expect(r).toMatchObject({ ok: false, format: 'lerobot' })
  })
})
