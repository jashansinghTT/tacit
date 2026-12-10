// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { JobV2 } from '../api/types'
import type { SimResult } from '../robotics'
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
    expect(rows[0]).toEqual({ iteration: 0, wall_s: 2.17, reward: 22.1, episode_length: 22.1 })
    expect(rows[99].reward).toBe(500)
  })

  it('refuses a chip run when no chip is free, naming the holders and what frees one', () => {
    expect(() => call('POST', '/api/robotics/train', { task: 'tracking12', backend: 'tt' })).toThrow(
      expect.objectContaining({ status: 409, code: 'chips_busy', detail: expect.objectContaining({ actions: [expect.objectContaining({ command: 'tt robotics stop gr00t' })] }) }),
    )
    expect(() => call('POST', '/api/robotics/train', { task: 'nope' })).toThrow(expect.objectContaining({ status: 400 }))
  })

  it('trains cartpole on the CPU: the command, a live run with its real curve, then done with a checkpoint', () => {
    const { job, command } = call<{ job: JobV2; command: string }>('POST', '/api/robotics/train', { task: 'cartpole', backend: 'cpu' })
    expect(command).toBe('tt robotics train cartpole --backend cpu --json')
    expect(job.cli).toBe(command)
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
    const { command } = call<{ command: string }>('POST', '/api/robotics/train', { task: 'tracking12', backend: 'tt' })
    expect(command).toBe('tt robotics train tracking12 --backend tt --chips 3 --json')
    at(12)
    expect(chips()[3]).toMatchObject({ free: false, holder: { kind: 'claim', ours: true } })
  })

  it('plays a checkpoint: the command, a task check for cartpole, and a video path on the box', () => {
    const { job } = playCheckpoint({ checkpoint: 'tr_20261210-181611-cartpole' })
    expect(job.cli).toBe('tt robotics sim --checkpoint tr_20261210-181611-cartpole --json')
    at(30)
    const r = snapshot2(job.id)!.result as unknown as SimResult
    expect(r).toMatchObject({ kind: 'checkpoint', task: 'cartpole', check: { passed: 64, of: 64 } })
    expect(r.video).toMatch(/^\/home\/.*cartpole\.mp4$/)
  })
})
