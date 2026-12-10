// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { JobFailure, JobV2 } from '../api/types'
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
const get = <T,>(path: string) => call<T>('GET', path)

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
    expect(j.cli).toBe('tt robotics check reference-policy')
    at(30)
    const done = snapshot2(j.id)!
    expect(done.status).toBe('done')
    const r = done.result as unknown as CheckResult
    expect(r).toMatchObject({ ok: true, request: 'demo', matches_expected: true, actions: { tcp_delta: [10, 3], yaw_delta: [10], gripper: [10] } })
    expect(r.curl).toMatch(/^curl -sS -X POST http:\/\/127\.0\.0\.1:21040\/predict /)
  })

  it('names the wrong fields of an observation and sends nothing: a failed job with its card and its CheckResult (core 23e769f)', () => {
    const j = job('/api/robotics/check', { model: 'reference-policy', observation: { images: { cam: 'x' }, state: { obs: [1, 2, 3] } } })
    expect(j.cli).toMatch(/^tt robotics check reference-policy --observation \S+\.json$/)
    at(30)
    const done = snapshot2(j.id)!
    expect(done.status).toBe('failed')
    // core's runner keeps the failed command's own --json document as the result (23e769f)
    expect(done.result).toMatchObject({ ok: false, sent: false, errors: [expect.objectContaining({ field: 'images.cam' }), expect.objectContaining({ field: 'state.obs', expected: '25', got: '3' })] })
    const card = done.error as JobFailure
    expect(card.cause).toBe('Check failed: 2 problem(s) with reference-policy')
    expect(card.detail).toBe('images.cam: unexpected camera; expected no cameras; got cam\nstate.obs: wrong state width; expected 25; got 3')
    expect(card.consequence).toBe('The observation was not sent.')
  })

  it('a build without core 23e769f keeps a failed check result empty (the card still names the fields)', () => {
    localStorage.setItem('tt-robotics.mock.failed-result', 'empty')
    const j = job('/api/robotics/check', { model: 'reference-policy', observation: { images: {}, state: { obs: [1, 2, 3] } } })
    at(30)
    const done = snapshot2(j.id)!
    expect(done.status).toBe('failed')
    expect(done.result).toEqual({})
    expect((done.error as JobFailure).detail).toBe('state.obs: wrong state width; expected 25; got 3')
  })

  it('benches quiet and under load side by side, with the control rate at the robot rate', () => {
    const j = job('/api/robotics/bench', { model: 'reference-policy', n: 20, control_hz: 30, load: true })
    expect(j.cli).toBe('tt robotics bench reference-policy --requests 20 --control-hz 30 --load')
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
    expect(j.cli).toBe('tt robotics sim reference-policy --episodes 2')
    at(30)
    const r = snapshot2(j.id)!.result as unknown as SimResult
    expect(r).toMatchObject({ kind: 'policy', episodes: 2, check: null, smoke_test: true, video_url: '/mock/sim/policy-loop.mp4' })
    expect(r.video).toMatch(/^\/home\/.*policy-loop\.mp4$/)
    // as train's served loop (7f0e3cc): metrics are numbers only, each episode is in runs
    expect(Object.values(r.metrics).every((v) => typeof v === 'number')).toBe(true)
    expect(r.metrics).toMatchObject({ episodes: 2, steps: 1200, failed_queries: 0 })
    expect(r.runs!.map((x) => [x.seed, x.steps, x.of, x.success])).toEqual([[0, 600, 600, null], [1, 600, 600, null]])
    expect(r.notes![0]).toMatch(/^A smoke test: /)
  })

  it('a policy server by its URL: the CPU reference server train starts, not in status; an unknown URL does not answer', () => {
    const spec = get<Spec>('/api/robotics/spec?model=' + encodeURIComponent('http://127.0.0.1:21053'))
    expect(spec).toMatchObject({ name: 'reference-policy', contract: 'full', url: 'http://127.0.0.1:21053', command: 'tt robotics spec http://127.0.0.1:21053' })
    const j = job('/api/robotics/sim', { model: 'http://127.0.0.1:21053', episodes: 1 })
    expect(j.cli).toBe('tt robotics sim http://127.0.0.1:21053 --episodes 1')
    at(30)
    expect((snapshot2(j.id)!.result as unknown as SimResult).runs).toHaveLength(1)
    expect(() => get('/api/robotics/spec?model=' + encodeURIComponent('http://127.0.0.1:9'))).toThrow(expect.objectContaining({ status: 502, code: 'unreachable' }))
  })

  it('with a task check and seconds per episode: the check and each episode say whether the tasks were done', () => {
    const j = job('/api/robotics/sim', { model: 'reference-policy', episodes: 3, seconds: 10, task_check: true })
    expect(j.cli).toBe('tt robotics sim reference-policy --episodes 3 --seconds 10 --task-check')
    at(30)
    const r = snapshot2(j.id)!.result as unknown as SimResult
    expect(r).toMatchObject({ smoke_test: false, notes: [], check: { passed: 2, of: 3 } })
    expect(r.runs!.map((x) => [x.of, x.success])).toEqual([[300, true], [300, true], [300, false]])
  })

  it('a build with only the catalog has none of these routes', () => {
    localStorage.setItem('tt-robotics.mock.endpoints', 'models')
    expect(() => call('GET', '/api/robotics/spec?model=reference-policy')).toThrow(expect.objectContaining({ status: 404, message: '/api/robotics/spec' }))
    expect(() => call('POST', '/api/robotics/check', { model: 'reference-policy' })).toThrow(expect.objectContaining({ status: 405 }))
  })
})
