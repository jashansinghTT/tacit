// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { JobFailure, JobV2 } from '../api/types'
import type { CatalogResponse, FirstScreen, Preflight, StackInfo, StatusResponse } from '../robotics'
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

  it("the preflight (D39): with no free chip it names every chip's holder and its stop command; serve refuses before a job", () => {
    const pf = call<Preflight>('GET', '/api/robotics/serve/preflight?model=' + encodeURIComponent('changh95/GR00T-N1.6-3B-p150'))
    expect(pf).toMatchObject({ ok: false, reason: 'no_free_chip', chips: null, need: { chips: 1, ports: 1 }, adds: [], command: 'tt robotics serve changh95/GR00T-N1.6-3B-p150' })
    expect(pf.holders.map((h) => [h.chip, h.name, h.stop])).toEqual([
      [0, 'vision', 'tt robotics stop vision'],
      [1, 'speech', 'tt robotics stop speech'],
      [2, 'llm', 'tt robotics stop llm'],
      [3, 'gr00t', 'tt robotics stop gr00t'],
    ])
    // core's card: the cause, each holder in the detail, a Free action per holder and "See what runs"
    expect(pf.error).toMatchObject({ cause: 'No free chip for changh95/GR00T-N1.6-3B-p150', consequence: 'Nothing was started.' })
    expect(pf.error?.detail).toBe('It needs 1 chip; chip 0: vision (tt-robotics/cohost-vision); chip 1: speech (jashansinghTT/cohost-speech-blackhole); chip 2: llm (jashansinghTT/gpt-oss-20b-blackhole-fast); chip 3: gr00t (changh95/GR00T-N1.7-3B-p150).')
    expect(pf.error?.actions?.map((a) => (typeof a === 'string' ? a : [a.label, a.command]))).toEqual([
      ['Free chip 0', 'tt robotics stop vision'],
      ['Free chip 1', 'tt robotics stop speech'],
      ['Free chip 2', 'tt robotics stop llm'],
      ['Free chip 3', 'tt robotics stop gr00t'],
      ['See what runs', 'tt robotics status'],
    ])
    // POST /serve answers the same before anything starts: core's 409, the document itself as the detail
    expect(() => call('POST', '/api/robotics/serve', { model: 'mock-only/unverified-example-p150', yes: true })).toThrow(
      expect.objectContaining({ status: 409, code: 'preflight', message: 'No free chip for mock-only/unverified-example-p150', detail: expect.objectContaining({ ok: false, reason: 'no_free_chip', model: 'mock-only/unverified-example-p150' }) }),
    )
  })

  it('the preflight: a requested chip that is taken is refused by name; with one free it picks the chip and a port and says so', () => {
    const q = (extra = '') => call<Preflight>('GET', `/api/robotics/serve/preflight?model=${encodeURIComponent('changh95/GR00T-N1.6-3B-p150')}${extra}`)
    expect(q('&chips=3')).toMatchObject({ ok: false, reason: 'chip_taken', holders: [expect.objectContaining({ chip: 3, name: 'gr00t', stop: 'tt robotics stop gr00t' })], error: { cause: 'Chip 3 is held by gr00t' } })
    expect(q('&chips=7')).toMatchObject({ ok: false, reason: 'no_such_chip', holders: [], error: { cause: 'There is no chip 7 on this box', detail: 'This box has chips 0, 1, 2, 3.' } })
    const stop = call<{ job: JobV2 }>('POST', '/api/robotics/stop', { name: 'gr00t' }).job
    at(10)
    expect(snapshot2(stop.id)!.status).toBe('done')
    // tt-model's picks: the lowest free chip, the first free port from 20000
    expect(q()).toMatchObject({ ok: true, picked: true, chips: [3], port: 20000, reason: null, error: null, adds: [], summary: 'tt serves it on chip 3, port 20000 (picked: the first free chip and port)', holders: [] })
    // a port something listens on is refused, naming it, with a free one to try
    const taken = q('&port=21040')
    expect(taken).toMatchObject({ ok: false, reason: 'port_taken', holders: [expect.objectContaining({ name: 'reference-policy', port: 21040, kind: 'process' })], error: { cause: 'Port 21040 is in use by reference-policy' } })
    expect(taken.error?.actions?.map((a) => (typeof a === 'string' ? a : a.command))).toContain('tt robotics serve changh95/GR00T-N1.6-3B-p150 --port 21041')
  })

  it("the first screen's data (D40, D45): groups by chip, three commands in stage order, newcomer while only the reference stack runs", () => {
    const f = call<FirstScreen>('GET', '/api/robotics/first')
    expect(f.running.map((r) => [r.name, r.chips, r.role, r.stack])).toEqual([
      ['vision', [0], 'perception', 'reference'],
      ['speech', [1], 'perception', 'reference'],
      ['llm', [2], null, 'reference'],
      ['gr00t', [3], 'policy', null],
      ['reference-policy', [], 'policy', null],
    ])
    expect(f.running[0].models).toEqual(['HaMeR', 'Gaze-LLE', 'RF-DETR', 'VGGT-1B'])
    // a policy serves: spec, check, bench of the first one (onboard's first_steps)
    expect(f.try.map((t) => t.command)).toEqual(['tt robotics spec gr00t', 'tt robotics check gr00t', 'tt robotics bench gr00t'])
    expect(f.try[0].argv).toEqual(['tt', 'robotics', 'spec', 'gr00t'])
    expect(f).toMatchObject({ newcomer: false, free_chips: [], error: null, commands: { status: 'tt robotics status' } })
    // only the reference stack (what demo up leaves): a newcomer; serve one on the free chip, then teach the app a skill
    localStorage.setItem('tt-robotics.mock.robotics', 'reference')
    resetRobotics()
    const r = call<FirstScreen>('GET', '/api/robotics/first')
    expect(r).toMatchObject({ newcomer: true, free_chips: [3] })
    expect(r.try.map((t) => [t.command, t.why])).toEqual([
      ['tt robotics list', 'the robot policies this box can serve'],
      ['tt robotics serve MODEL', 'serve one on a free chip'],
      ['tt robotics demo ingest VIDEO', 'teach the reference app a skill from a video'],
    ])
    // nothing runs and the app is down: start the reference app
    localStorage.setItem('tt-robotics.mock.robotics', 'empty')
    resetRobotics()
    const e = call<FirstScreen>('GET', '/api/robotics/first')
    expect(e).toMatchObject({ running: [], newcomer: true, app: { running: false, command: 'tt robotics ui' } })
    expect(e.try.map((t) => t.command)).toEqual(['tt robotics list', 'tt robotics serve MODEL', 'tt robotics demo up'])
  })

  it("lists round 2's reads in the backend's OpenAPI document only when the build has them", () => {
    const paths = () => Object.keys(call<{ paths: Record<string, unknown> }>('GET', '/openapi.json').paths)
    expect(paths()).toEqual(expect.arrayContaining(['/api/robotics/serve/preflight', '/api/robotics/first']))
    localStorage.setItem('tt-robotics.mock.round2', 'absent')
    expect(paths()).not.toContain('/api/robotics/serve/preflight')
    expect(paths()).not.toContain('/api/robotics/first')
    expect(() => call('GET', '/api/robotics/first')).toThrow(expect.objectContaining({ status: 404 }))
    expect(() => call('GET', '/api/robotics/serve/preflight?model=' + encodeURIComponent('changh95/GR00T-N1.6-3B-p150'))).toThrow(expect.objectContaining({ status: 404 }))
    localStorage.setItem('tt-robotics.mock.endpoints', 'models')
    expect(paths()).toEqual(['/api/robotics/models'])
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
