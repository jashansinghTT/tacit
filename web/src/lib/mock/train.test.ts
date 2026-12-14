// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { JobV2 } from '../api/types'
import type { Preflight, SimResult, StatusResponse } from '../robotics'
import type { Chip, MetricRow, Task, Tool, TrainRun } from '../train'
import { snapshot2 } from './jobs2'
import { resetRobotics, roboticsRoutes } from './robotics'
import { playCheckpoint, resetTrain, trainRoutes } from './train'

let now = 0
const at = (secs: number) => (now = secs * 1000)
const routes = [...trainRoutes(), ...roboticsRoutes()]

function call<T>(method: string, path: string, body?: unknown): T {
  const url = new URL(path, 'http://mock')
  for (const [m, re, handler] of routes) {
    const match = url.pathname.match(re)
    if (m === method && match) return handler({ m: match, url, body }) as T
  }
  throw new Error(`no route ${method} ${path}`)
}
const runs = () => call<{ runs: TrainRun[] }>('GET', '/api/robotics/train/runs').runs
const chips = () => call<{ chips: Chip[] }>('GET', '/api/robotics/chips').chips

beforeEach(() => {
  now = 0
  vi.spyOn(performance, 'now').mockImplementation(() => now)
  localStorage.clear()
  resetRobotics()
  resetTrain()
})
afterEach(() => vi.restoreAllMocks())

describe('mock /api/robotics train', () => {
  it("lists train's tasks and what of tt_rsl_rl is installed", () => {
    const { tasks, tool } = call<{ tasks: Task[]; tool: Tool }>('GET', '/api/robotics/train/tasks')
    expect(tasks.map((t) => t.name)).toEqual(['cartpole', 'pendulum', 'tracking12', 'g1-walk', 'remote'])
    expect(tasks.find((t) => t.name === 'g1-walk')!.needs).toEqual(['base', 'sim', 'g1'])
    expect(tool).toMatchObject({ framework: 'tt_rsl_rl', components: { base: true, tt: true, sim: true, g1: true } })
  })

  it('holds each chip by what the Models mock runs, and frees it when that stops', () => {
    expect(chips().map((c) => [c.id, c.free, c.holder?.model])).toEqual([
      [0, false, 'cohost-vision'],
      [1, false, 'cohost-speech-blackhole'],
      [2, false, 'gpt-oss-20b-blackhole-fast'],
      [3, false, 'changh95/GR00T-N1.7-3B-p150'],
    ])
    const { job } = call<{ job: JobV2 }>('POST', '/api/robotics/stop', { name: 'gr00t' })
    at(10)
    expect(snapshot2(job.id)!.status).toBe('done')
    expect(chips()[3]).toMatchObject({ free: true, holder: null })
  })

  it('seeds the two runs train made on this box, with their real reward curves', () => {
    expect(runs().map((r) => [r.id, r.state, r.iteration, r.reward])).toEqual([
      ['tr_20261210-181702-pendulum', 'stopped', 178, -147],
      ['tr_20261210-181611-cartpole', 'done', 100, 500],
    ])
    const { rows } = call<{ rows: MetricRow[] }>('GET', '/api/robotics/train/runs/tr_20261210-181611-cartpole/metrics')
    expect(rows).toHaveLength(100)
    // counted from 1, as the command and train's API count them
    expect(rows[0]).toEqual({ iteration: 1, wall_s: 2.17, reward: 22.1, episode_length: 22.1 })
    expect(rows[99]).toMatchObject({ iteration: 100, reward: 500 })
  })

  it('refuses a chip run when no chip is free, naming the holders and what frees one', () => {
    expect(() => call('POST', '/api/robotics/train', { task: 'tracking12', backend: 'tt' })).toThrow(
      expect.objectContaining({ status: 409, code: 'chips_busy', detail: expect.objectContaining({ actions: [expect.objectContaining({ command: 'tt robotics stop gr00t' })] }) }),
    )
    expect(() => call('POST', '/api/robotics/train', { task: 'nope' })).toThrow(expect.objectContaining({ status: 400 }))
  })

  it('trains cartpole on the CPU: the command, a live run with its real curve, then done with a checkpoint', () => {
    // train answers {job} only: job.cli is the command
    const res = call<{ job: JobV2 }>('POST', '/api/robotics/train', { task: 'cartpole', backend: 'cpu' })
    expect(Object.keys(res)).toEqual(['job'])
    const { job } = res
    expect(job.cli).toBe('tt robotics train cartpole --backend cpu')
    at(2)
    const live = runs()[0]
    expect(live).toMatchObject({ task: 'cartpole', state: 'running', backend: 'cpu', chips: [] })
    expect(live.iteration).toBeGreaterThan(1)
    expect(live.iteration).toBeLessThan(100)
    at(30)
    const done = snapshot2(job.id)!
    expect(done.status).toBe('done')
    expect(done.result).toMatchObject({ task: 'cartpole', state: 'done', iteration: 100, reward: 500 })
    expect(runs()[0].state).toBe('done')
  })

  it('a chip run takes the free chip and writes it into the command', () => {
    const stop = call<{ job: JobV2 }>('POST', '/api/robotics/stop', { name: 'gr00t' }).job
    at(10)
    expect(snapshot2(stop.id)!.status).toBe('done')
    const { job } = call<{ job: JobV2 }>('POST', '/api/robotics/train', { task: 'tracking12', backend: 'tt' })
    expect(job.cli).toBe('tt robotics train tracking12 --backend tt --chips 3')
    at(12)
    expect(chips()[3]).toMatchObject({ free: false, holder: { kind: 'claim', ours: true } })
    // the run's claim holds the chip for serve's preflight and status too: named, with nothing for the page to stop
    const pf = call<Preflight>('GET', '/api/robotics/serve/preflight?model=' + encodeURIComponent('changh95/GR00T-N1.6-3B-p150'))
    expect(pf).toMatchObject({ ok: false, reason: 'no_free_chip' })
    expect(pf.holders[3]).toMatchObject({ chip: 3, kind: 'claim', stop: null, name: expect.stringMatching(/^tr_.*-tracking12$/) })
    expect(pf.holders[3].pid).toBe(41003)
    expect(pf.error?.actions?.map((a) => (typeof a === 'string' ? a : a.kind))).toEqual(['command', 'command', 'command', 'note', 'command'])
    expect(call<StatusResponse>('GET', '/api/robotics/status').free_chips).toEqual([])
  })

  it('a process tt did not start on a freed chip (the foreign switch, v3 D42) holds it for /chips, status and the preflight', () => {
    localStorage.setItem('tt-robotics.mock.foreign', '3')
    // gr00t holds chip 3 first: the process takes it only once gr00t stops
    expect(chips()[3].holder).toMatchObject({ kind: 'model' })
    const stop = call<{ job: JobV2 }>('POST', '/api/robotics/stop', { name: 'gr00t' }).job
    at(10)
    expect(snapshot2(stop.id)!.status).toBe('done')
    expect(chips()[3]).toMatchObject({ free: false, holder: { kind: 'process', name: 'tt-lab', ours: false } })
    expect(call<StatusResponse>('GET', '/api/robotics/status').free_chips).toEqual([])
    const pf = call<Preflight>('GET', '/api/robotics/serve/preflight?model=' + encodeURIComponent('changh95/GR00T-N1.6-3B-p150') + '&chips=3')
    expect(pf).toMatchObject({ ok: false, reason: 'chip_taken', holders: [{ chip: 3, name: 'tt-lab', kind: 'process', stop: null, pid: 52310 }], error: { cause: 'Chip 3 is held by tt-lab', detail: 'chip 3: tt-lab (pid 52310). tt serve was not started.' } })
    expect(pf.error?.actions?.[0]).toEqual({ label: "chip 3: tt-lab (pid 52310) is not TT-Robotics' to stop; free it where it was started", kind: 'note', command: null })
    expect(() => call('POST', '/api/robotics/serve', { model: 'changh95/GR00T-N1.6-3B-p150' })).toThrow(expect.objectContaining({ status: 409, code: 'preflight', detail: expect.objectContaining({ reason: 'no_free_chip' }) }))
  })

  it('plays a checkpoint: the command, a task check for cartpole, the video on the box and its URL', () => {
    const res = playCheckpoint({ checkpoint: 'tr_20261210-181611-cartpole' })
    expect(Object.keys(res)).toEqual(['job'])
    const { job } = res
    expect(job.cli).toBe('tt robotics sim --checkpoint tr_20261210-181611-cartpole')
    at(30)
    const r = snapshot2(job.id)!.result as unknown as SimResult
    expect(r).toMatchObject({ kind: 'checkpoint', task: 'cartpole', check: { passed: 64, of: 64 }, video_url: '/mock/sim/cartpole.mp4' })
    expect(r.id).toMatch(/^sim_\d{8}-\d{6}-cartpole$/)
    expect(r.video).toBe(`/home/tt-robotics/.tt-robotics/data/sim/${r.id}/cartpole.mp4`)
  })

  it('a playback the mock has no film of gives its path on the box and no URL', () => {
    const { job } = playCheckpoint({ checkpoint: 'tr_20261210-181702-pendulum' })
    at(30)
    const r = snapshot2(job.id)!.result as unknown as SimResult
    expect(r).toMatchObject({ kind: 'checkpoint', task: 'pendulum', check: null, video_url: null })
    expect(r.video).toMatch(/pendulum\.mp4$/)
  })
})
