// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { JobV2 } from '../api/types'
import type { BenchResult, CheckResult, SimResult, Spec } from '../robotics'
import { snapshot2 } from './jobs2'
import { integrateRoutes } from './integrate'
import { resetRobotics } from './robotics'

let now = 0
const at = (secs: number) => (now = secs * 1000)
const routes = integrateRoutes()

function call<T>(method: string, path: string, body?: unknown): T {
  const url = new URL(path, 'http://mock')
  for (const [m, re, handler] of routes) {
    const match = url.pathname.match(re)
    if (m === method && match) return handler({ m: match, url, body }) as T
  }
  throw new Error(`no route ${method} ${path}`)
}
const job = (path: string, body: unknown) => call<{ job: JobV2 }>('POST', path, body).job

beforeEach(() => {
  now = 0
  vi.spyOn(performance, 'now').mockImplementation(() => now)
  localStorage.clear()
  resetRobotics()
})
afterEach(() => vi.restoreAllMocks())

describe('mock /api/robotics integrate', () => {
  it('describes the CPU reference server from its /info, with the command', () => {
    const s = call<Spec>('GET', '/api/robotics/spec?model=reference-policy')
    expect(s).toMatchObject({ contract: 'full', cameras: [], horizon: 10, fps: 30, command: 'tt robotics spec reference-policy' })
    expect(s.state).toEqual([expect.objectContaining({ name: 'obs', width: 25 })])
    expect(s.actions.map((a) => [a.name, a.width])).toEqual([
      ['tcp_delta', 3],
      ['yaw_delta', 1],
      ['gripper', 1],
    ])
  })

  it('answers /spec as policy built it: 503 while starting, 404 for nothing, 502 off the contract', () => {
    expect(() => call('GET', '/api/robotics/spec?model=gr00t')).toThrow(expect.objectContaining({ status: 503, code: 'starting' }))
    expect(() => call('GET', '/api/robotics/spec?model=nope')).toThrow(expect.objectContaining({ status: 404, code: 'no_policy' }))
    expect(() => call('GET', '/api/robotics/spec?model=hamer')).toThrow(expect.objectContaining({ status: 502, code: 'not_on_contract' }))
  })

  it('checks the demo request and passes, with a curl and the CPU timing', () => {
    const j = job('/api/robotics/check', { model: 'reference-policy' })
    expect(j.cli).toBe('tt robotics check reference-policy --json')
    at(30)
    const done = snapshot2(j.id)!
    expect(done.status).toBe('done')
    const r = done.result as unknown as CheckResult
    expect(r).toMatchObject({ ok: true, request: 'demo', matches_expected: true, actions: { tcp_delta: [10, 3], yaw_delta: [10], gripper: [10] } })
    expect(r.curl).toMatch(/^curl -sS -X POST http:\/\/127\.0\.0\.1:21040\/predict /)
  })

  it('names the wrong field of an observation and sends nothing; the job fails with the result', () => {
    const j = job('/api/robotics/check', { model: 'reference-policy', observation: { images: { cam: 'x' }, state: { obs: [1, 2, 3] } } })
    expect(j.cli).toMatch(/^tt robotics check reference-policy --observation \S+\.json --json$/)
    at(30)
    const done = snapshot2(j.id)!
    expect(done.status).toBe('failed')
    const r = done.result as unknown as CheckResult
    expect(r.ok).toBe(false)
    expect(r.sent).toBe(false)
    expect(r.errors).toEqual([
      expect.objectContaining({ field: 'images.cam', problem: 'unexpected camera' }),
      expect.objectContaining({ field: 'state.obs', problem: 'wrong state width', expected: '25 values', got: '3 values' }),
    ])
  })

  it('benches quiet and under load side by side, with the control rate at the robot rate', () => {
    const j = job('/api/robotics/bench', { model: 'reference-policy', n: 20, control_hz: 30, load: true })
    expect(j.cli).toBe('tt robotics bench reference-policy --requests 20 --control-hz 30 --load --json')
    at(60)
    const r = snapshot2(j.id)!.result as unknown as BenchResult
    expect(r.n).toBe(20)
    expect(r.loaded).not.toBeNull()
    expect(r.loaded!.latency_ms.client.p95).toBeGreaterThan(r.latency_ms.client.p95)
    expect(r.control.at_hz).toMatchObject({ control_hz: 30, keeps_up: true })
    expect(r.notes.join(' ')).toMatch(/CPU numbers, not a Blackhole result/)
  })

  it('runs the closed loop as a smoke test: no task check, a video', () => {
    const j = job('/api/robotics/sim', { model: 'reference-policy', episodes: 2 })
    expect(j.cli).toBe('tt robotics sim reference-policy --episodes 2 --json')
    at(30)
    const r = snapshot2(j.id)!.result as unknown as SimResult
    expect(r).toMatchObject({ kind: 'policy', episodes: 2, check: null, video_url: '/mock/sim/policy-loop.mp4' })
    expect(r.video).toMatch(/^\/home\/.*policy-loop\.mp4$/)
  })

  it('a build with only the catalog has none of these routes', () => {
    localStorage.setItem('tt-robotics.mock.endpoints', 'models')
    expect(() => call('GET', '/api/robotics/spec?model=reference-policy')).toThrow(expect.objectContaining({ status: 404, message: '/api/robotics/spec' }))
    expect(() => call('POST', '/api/robotics/check', { model: 'reference-policy' })).toThrow(expect.objectContaining({ status: 405 }))
  })
})
