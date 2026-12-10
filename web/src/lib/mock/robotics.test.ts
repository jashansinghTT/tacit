// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { JobFailure, JobV2 } from '../api/types'
import type { CatalogResponse, StackInfo, StatusResponse } from '../robotics'
import { snapshot2 } from './jobs2'
import { MockHttpError } from './errors'
import { resetRobotics, roboticsRoutes } from './robotics'

let now = 0
const at = (secs: number) => (now = secs * 1000)
const routes = roboticsRoutes()

function call<T>(method: string, path: string, body?: unknown): T {
  const url = new URL(path, 'http://mock')
  for (const [m, re, handler] of routes) {
    const match = url.pathname.match(re)
    if (m === method && match) return handler({ m: match, url, body }) as T
  }
  throw new Error(`no route ${method} ${path}`)
}
const status = () => call<StatusResponse>('GET', '/api/robotics/status')
const names = () => status().models.map((m) => m.name)

beforeEach(() => {
  now = 0
  vi.spyOn(performance, 'now').mockImplementation(() => now)
  localStorage.clear()
  resetRobotics()
})
afterEach(() => vi.restoreAllMocks())

describe('mock /api/robotics', () => {
  it('lists the catalog with a serve command per row, and the list command', () => {
    const all = call<CatalogResponse>('GET', '/api/robotics/models')
    expect(all.command).toBe('tt robotics list')
    expect(all.models.every((r) => r.command === `tt robotics serve ${r.id}`)).toBe(true)
    expect(all.models.some((r) => !r.runs_here)).toBe(false)
    const wide = call<CatalogResponse>('GET', '/api/robotics/models?all=1&cached=1')
    expect(wide.command).toBe('tt robotics list --all --cached')
    expect(wide.models.every((r) => r.cached)).toBe(true)
  })

  it('reports one row per co-host member, with the chip, endpoint and commands', () => {
    const s = status()
    const hamer = s.models.find((m) => m.name === 'hamer')!
    expect(hamer).toMatchObject({ group: 'vision', chips: [0], endpoint: 'http://127.0.0.1:21000', stack: 'reference' })
    expect(hamer.commands).toEqual({ logs: 'tt robotics logs hamer', stop: 'tt robotics stop hamer' })
    expect(s.models.filter((m) => m.group === 'vision')).toHaveLength(4)
    expect(s.models.find((m) => m.name === 'gr00t')!.health).toBe('starting')
    expect(s.models.find((m) => m.name === 'reference-policy')!.chips).toEqual([])
  })

  it('refuses an unverified bundle without confirmation, and one that already runs', () => {
    expect(() => call('POST', '/api/robotics/serve', { model: 'changh95/GR00T-N1.6-3B-p150' })).toThrow(MockHttpError)
    try {
      call('POST', '/api/robotics/serve', { model: 'changh95/GR00T-N1.6-3B-p150' })
    } catch (e) {
      expect((e as MockHttpError).code).toBe('confirm_required')
    }
    expect(() => call('POST', '/api/robotics/serve', { model: 'changh95/hamer-p150', yes: true })).toThrow(/already serves/)
  })

  it('fails a serve with no free chip, naming what holds the chips and how to free one', () => {
    const { job } = call<{ job: JobV2 }>('POST', '/api/robotics/serve', { model: 'changh95/GR00T-N1.6-3B-p150', yes: true })
    expect(job.cli).toBe('tt robotics serve changh95/GR00T-N1.6-3B-p150 --yes')
    at(30)
    const done = snapshot2(job.id)!
    expect(done.status).toBe('failed')
    const card = done.error as JobFailure
    expect(card.cause).toBe('No free chip')
    expect(card.detail).toContain('chip 3 (gr00t)')
    expect(card.actions).toContainEqual(expect.objectContaining({ command: 'tt robotics stop gr00t' }))
    // nothing was pulled before the chip check
    expect(done.stages.find((s) => s.name === 'pull')!.status).toBe('pending')
  })

  it('stops a model, frees its chip, and then serves there', () => {
    const stop = call<{ job: JobV2 }>('POST', '/api/robotics/stop', { name: 'gr00t' }).job
    expect(stop.cli).toBe('tt robotics stop gr00t')
    at(10)
    expect(snapshot2(stop.id)!.status).toBe('done')
    expect(names()).not.toContain('gr00t')
    const serve = call<{ job: JobV2 }>('POST', '/api/robotics/serve', { model: 'changh95/GR00T-N1.6-3B-p150', yes: true }).job
    at(60)
    const done = snapshot2(serve.id)!
    expect(done.status).toBe('done')
    expect(done.result).toMatchObject({ model: 'changh95/GR00T-N1.6-3B-p150', chips: [3] })
    expect(status().models.find((m) => m.model === 'changh95/GR00T-N1.6-3B-p150')).toMatchObject({ chips: [3], health: 'ready', stack: null })
  })

  it('stopping a co-host member stops its whole container', () => {
    const { job } = call<{ job: JobV2 }>('POST', '/api/robotics/stop', { name: 'gaze' })
    at(10)
    expect(snapshot2(job.id)!.status).toBe('done')
    expect(names().filter((n) => ['hamer', 'gaze', 'rfdetr', 'vggt'].includes(n))).toEqual([])
    expect(names()).toContain('whisper')
  })

  it('derives each stack state from what runs, and stops a stack and nothing else', () => {
    const stacks = () => call<{ stacks: StackInfo[] }>('GET', '/api/robotics/stacks').stacks
    expect(stacks().map((s) => [s.name, s.state])).toEqual([
      ['reference', 'partial'],
      ['gr00t-perception', 'down'],
    ])
    expect(stacks()[0].commands.stop).toBe('tt robotics stop --stack stacks/reference.yaml')
    const { job } = call<{ job: JobV2 }>('POST', '/api/robotics/stop', { stack: 'stacks/reference.yaml' })
    at(10)
    expect(snapshot2(job.id)!.status).toBe('done')
    expect(names()).toEqual(['reference-policy'])
    expect(stacks()[0].state).toBe('down')
  })

  it('serving a stack whose chips are held fails without touching them', () => {
    const { job } = call<{ job: JobV2 }>('POST', '/api/robotics/serve', { stack: 'stacks/gr00t-perception.yaml' })
    at(30)
    const done = snapshot2(job.id)!
    expect(done.status).toBe('failed')
    expect((done.error as JobFailure).detail).toMatch(/held by .*vision/)
    expect(names()).toContain('hamer')
  })

  it('an empty box: nothing runs and the reference app is down', () => {
    localStorage.setItem('tt-robotics.mock.robotics', 'empty')
    resetRobotics()
    expect(status().models).toEqual([])
    expect(status().app?.running).toBe(false)
  })
})
