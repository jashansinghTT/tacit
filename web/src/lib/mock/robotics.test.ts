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
  it("lists the catalog as core's Listing: a serve command per row, and where the rows were read", () => {
    const all = call<CatalogResponse>('GET', '/api/robotics/models')
    expect(all.catalog).toMatchObject({ device: 'p300x2', command: 'tt model list --include-unverified --json --hw p300x2', stale: false, error: null, filter: 'known ids' })
    expect(all.models.every((r) => r.command === `tt robotics serve ${r.id}`)).toBe(true)
    expect(all.models.some((r) => !r.runs_here)).toBe(false)
    const wide = call<CatalogResponse>('GET', '/api/robotics/models?all=1&cached=1')
    // on disk only is TT-Robotics' filter: tt's command changes only with --all
    expect(wide.catalog.command).toBe('tt model list --include-unverified --json --all')
    expect(wide.models.every((r) => r.cached)).toBe(true)
  })

  it('a catalog tt could not read: an older copy marked stale until a re-read, or a 502 with the next step', () => {
    localStorage.setItem('tt-robotics.mock.catalog', 'stale')
    const old = call<CatalogResponse>('GET', '/api/robotics/models')
    expect(old.catalog.stale).toBe(true)
    expect(old.catalog.error).toMatch(/timed out/)
    expect(old.catalog.age_s).toBeGreaterThan(3600)
    expect(call<CatalogResponse>('GET', '/api/robotics/models?refresh=1').catalog.stale).toBe(false)
    localStorage.setItem('tt-robotics.mock.catalog', 'down')
    try {
      call('GET', '/api/robotics/models')
      expect.unreachable()
    } catch (e) {
      expect(e).toMatchObject({ status: 502, code: 'catalog_unavailable', detail: { next_step: 'tt model list --include-unverified --json --hw p300x2' } })
    }
  })

  it('reports one row per co-host member, with the chip, endpoint and commands', () => {
    const s = status()
    const hamer = s.models.find((m) => m.name === 'hamer')!
    // as core reads this box: a member's model is its model's name, and its commands name its co-host
    expect(hamer).toMatchObject({ model: 'HaMeR', group: 'vision', chips: [0], endpoint: 'http://127.0.0.1:21000', stack: 'reference', health: 'ready', why: 'answers' })
    expect(hamer.commands).toEqual({ logs: 'tt robotics logs vision', stop: 'tt robotics stop vision' })
    expect(s.free_chips).toEqual([])
    expect(s.models.find((m) => m.name === 's2pro')!.role).toBeNull()
    expect(s.models.filter((m) => m.group === 'vision')).toHaveLength(4)
    expect(s.models.find((m) => m.name === 'gr00t')!.health).toBe('starting')
    expect(s.models.find((m) => m.name === 'reference-policy')!.chips).toEqual([])
  })

  it('refuses an unverified bundle without confirmation, and one that already runs', () => {
    const invented = 'mock-only/unverified-example-p150'
    expect(() => call('POST', '/api/robotics/serve', { model: invented })).toThrow(MockHttpError)
    try {
      call('POST', '/api/robotics/serve', { model: invented })
    } catch (e) {
      expect((e as MockHttpError).code).toBe('confirm_required')
    }
    expect(() => call('POST', '/api/robotics/serve', { model: 'changh95/GR00T-N1.7-3B-p150' })).toThrow(/is already serving \(tt-model-gr00t-n1.7-3b-p150-default, chip 3\)/)
  })

  it('fails a serve with no free chip, naming what holds the chips and how to free one', () => {
    const { job } = call<{ job: JobV2 }>('POST', '/api/robotics/serve', { model: 'mock-only/unverified-example-p150', yes: true })
    expect(job.cli).toBe('tt robotics serve mock-only/unverified-example-p150 --yes')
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
    // verified in tt's catalog: no confirmation, and no --yes in the command
    const serve = call<{ job: JobV2 }>('POST', '/api/robotics/serve', { model: 'changh95/GR00T-N1.6-3B-p150' }).job
    expect(serve.cli).toBe('tt robotics serve changh95/GR00T-N1.6-3B-p150')
    at(60)
    const done = snapshot2(serve.id)!
    expect(done.status).toBe('done')
    expect(done.result).toMatchObject({ model: 'changh95/GR00T-N1.6-3B-p150', chips: [3] })
    expect(status().models.find((m) => m.model === 'changh95/GR00T-N1.6-3B-p150')).toMatchObject({ chips: [3], health: 'ready', stack: null })
  })

  it('a co-host stops by its name with all its members; a member alone is refused, as core does', () => {
    expect(() => call('POST', '/api/robotics/stop', { name: 'gaze' })).toThrow(expect.objectContaining({ status: 400, code: 'cohost_member', detail: expect.objectContaining({ next_step: 'tt robotics stop vision' }) }))
    const { job } = call<{ job: JobV2 }>('POST', '/api/robotics/stop', { name: 'vision' })
    expect(job.cli).toBe('tt robotics stop vision')
    at(10)
    expect(snapshot2(job.id)!.status).toBe('done')
    expect(names().filter((n) => ['hamer', 'gaze', 'rfdetr', 'vggt'].includes(n))).toEqual([])
    expect(names()).toContain('whisper')
  })

  it("derives each instance's state as core's plan does: running (reused), blocked (and by what), absent", () => {
    const stacks = () => call<{ stacks: StackInfo[] }>('GET', '/api/robotics/stacks').stacks
    expect(stacks().map((x) => [x.name, x.state])).toEqual([
      ['policy-perception', 'partial'],
      ['reference', 'up'],
    ])
    const [pp, ref] = stacks()
    expect(pp.instances).toEqual([
      expect.objectContaining({ name: 'vision', state: 'running', container: 'tt-model-cohost-vision-p150', why: 'already running', started_by_stack: false }),
      // GR00T, served on its own, holds chip 3
      expect.objectContaining({ name: 'policy', state: 'blocked', container: 'tt-model-gr00t-n1.7-3b-p150-default', why: 'chip 3 is held by tt-model-gr00t-n1.7-3b-p150-default (changh95/GR00T-N1.7-3B-p150)' }),
    ])
    expect(ref.commands).toEqual({ serve: 'tt robotics serve --stack reference', stop: 'tt robotics stop --stack reference', status: 'tt robotics status --stack reference' })
    // the reference stack started none of what runs (tt did): stopping it stops nothing
    const { job } = call<{ job: JobV2 }>('POST', '/api/robotics/stop', { stack: 'reference' })
    at(10)
    expect(snapshot2(job.id)!.status).toBe('done')
    expect(names()).toEqual(expect.arrayContaining(['hamer', 'whisper', 'llm']))
    expect(stacks()[1].state).toBe('up')
  })

  it('serving a stack with a blocked instance refuses before starting anything', () => {
    const { job } = call<{ job: JobV2 }>('POST', '/api/robotics/serve', { stack: 'policy-perception' })
    expect(job.cli).toBe('tt robotics serve --stack policy-perception')
    at(30)
    const done = snapshot2(job.id)!
    expect(done.status).toBe('failed')
    const card = done.error as JobFailure
    expect(card.cause).toMatch(/^policy: chip 3 is held by tt-model-gr00t/)
    expect(card.actions?.[0]).toMatchObject({ kind: 'command', command: 'tt robotics stop gr00t' })
    expect(names()).toContain('gr00t')
    expect(names()).not.toContain('policy')
  })

  it('a stack starts what is absent, reuses the rest, and stops only what it started', () => {
    const stacks = () => call<{ stacks: StackInfo[] }>('GET', '/api/robotics/stacks').stacks
    const stop = call<{ job: JobV2 }>('POST', '/api/robotics/stop', { name: 'gr00t' }).job
    at(10)
    expect(snapshot2(stop.id)!.status).toBe('done')
    expect(stacks()[0].instances.map((i) => [i.name, i.state])).toEqual([['vision', 'running'], ['policy', 'absent']])
    const serve = call<{ job: JobV2 }>('POST', '/api/robotics/serve', { stack: 'policy-perception' }).job
    at(30)
    expect(snapshot2(serve.id)!.status).toBe('done')
    expect(status().models.find((m) => m.name === 'policy')).toMatchObject({ bundle: 'changh95/xvla-base-p150', chips: [3], stack: 'policy-perception' })
    expect(stacks()[0]).toMatchObject({ state: 'up', instances: [expect.objectContaining({ name: 'vision', started_by_stack: false }), expect.objectContaining({ name: 'policy', started_by_stack: true })] })
    const down = call<{ job: JobV2 }>('POST', '/api/robotics/stop', { stack: 'policy-perception' }).job
    at(45)
    expect(snapshot2(down.id)!.status).toBe('done')
    expect(names()).not.toContain('policy')
    expect(names()).toContain('hamer')
    expect(stacks()[0].state).toBe('partial')
  })

  it('a build with only the catalog answers the rest as the backend catch-all does', () => {
    localStorage.setItem('tt-robotics.mock.endpoints', 'models')
    expect(call<CatalogResponse>('GET', '/api/robotics/models').models.length).toBe(12)
    expect(() => call('GET', '/api/robotics/status')).toThrow(expect.objectContaining({ status: 404, message: '/api/robotics/status' }))
    expect(() => call('GET', '/api/robotics/stacks')).toThrow(expect.objectContaining({ status: 404 }))
    expect(() => call('POST', '/api/robotics/serve', { model: 'changh95/GR00T-N1.6-3B-p150' })).toThrow(expect.objectContaining({ status: 405 }))
  })

  it('an empty box: nothing runs and the reference app is down', () => {
    localStorage.setItem('tt-robotics.mock.robotics', 'empty')
    resetRobotics()
    expect(status().models).toEqual([])
    expect(status().app?.running).toBe(false)
  })
})
