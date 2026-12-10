// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { JobFailure, JobV2 } from '../api/types'
import type { ConvertResult, Family, ValidationReport } from '../datasets'
import { snapshot2 } from './jobs2'
import { dataRoutes, resetData } from './datasets'
import { resetRobotics } from './robotics'

let now = 0
const at = (secs: number) => (now = secs * 1000)
const routes = dataRoutes()

function call<T>(method: string, path: string, body?: unknown): T {
  const url = new URL(path, 'http://mock')
  for (const [m, re, handler] of routes) if (m === method && url.pathname.match(re)) return handler({ m: url.pathname.match(re)!, url, body }) as T
  throw new Error(`no route ${method} ${path}`)
}
const post = (path: string, body: unknown) => call<{ job: JobV2; command: string }>('POST', path, body).job
const finish = (job: JobV2) => {
  at(30)
  return snapshot2(job.id)!
}

const HOME = '/home/tt-robotics'
const BRACKET = '~/datasets/example-pick-bracket-lerobot'
const BAG = '~/datasets/example-droid-rosbag'

beforeEach(() => {
  now = 0
  vi.spyOn(performance, 'now').mockImplementation(() => now)
  localStorage.clear()
  resetRobotics()
  resetData()
})
afterEach(() => vi.restoreAllMocks())

describe("mock /api/robotics/dataset, on data's shapes", () => {
  it('a LeRobot dataset recorded for the reference policy fits it: a ValidationReport, field by field', () => {
    const job = post('/api/robotics/dataset/validate', { path: BRACKET, model: 'reference-policy' })
    // the API expands ~, so the command names the path on the box
    expect(job.cli).toBe(`tt robotics dataset validate ${HOME}/datasets/example-pick-bracket-lerobot --model reference-policy`)
    const done = finish(job)
    expect(done.status).toBe('done')
    const r = done.result as unknown as ValidationReport
    expect(r).toMatchObject({ ok: true, errors: [], unused: [], dataset: { format: 'lerobot', version: 'v3.0', episodes: 50, layout: 'feature names' }, policy: { name: 'reference-policy', contract: 'full' } })
    expect(r.dataset.summary).toBe('LeRobot v3.0: 50 episodes, 15,000 frames, 30 fps')
    expect(r.fields.map((f) => [f.field, f.source, f.ok, f.paired])).toEqual([
      ['state.obs', 'observation.state.obs', true, 'name'],
      // as data's report orders them: cameras, state, the instruction, then actions
      ['instruction', null, true, null],
      ['actions.tcp_delta', 'action.tcp_delta', true, 'name'],
      ['actions.yaw_delta', 'action.yaw_delta', true, 'name'],
      ['actions.gripper', 'action.gripper', true, 'name'],
    ])
  })

  it('a bag that does not fit fails the job with the card listing every field, and keeps its report (core 23e769f)', () => {
    const done = finish(post('/api/robotics/dataset/validate', { path: BAG, model: 'reference-policy' }))
    expect(done.status).toBe('failed')
    const r = done.result as unknown as ValidationReport
    expect(r).toMatchObject({ ok: false, policy: { name: 'reference-policy' } })
    expect(r.errors.map((e) => [e.field, e.problem])).toEqual([
      ['state.obs', 'missing state group'],
      ['actions.tcp_delta', 'missing action group'],
      ['actions.yaw_delta', 'missing action group'],
      ['actions.gripper', 'missing action group'],
    ])
    expect(r.unused).toContain('/exterior_image_1_left/image_raw/compressed')
    const card = done.error as JobFailure
    expect(card.cause).toBe('4 fields of the dataset do not fit reference-policy')
    expect(card.detail!.split('\n')).toEqual([
      "state.obs: missing state group; expected 25 values; got nothing named obs (the dataset's state vectors: /observation/state/joint_position (7), /observation/state/gripper_position (1))",
      "actions.tcp_delta: missing action group; expected 3 values; got nothing named tcp_delta (the dataset's action vectors: /action/joint_position (7), /action/gripper_position (1))",
      "actions.yaw_delta: missing action group; expected 1 values; got nothing named yaw_delta (the dataset's action vectors: /action/joint_position (7), /action/gripper_position (1))",
      "actions.gripper: missing action group; expected 1 values; got nothing named gripper (the dataset's action vectors: /action/joint_position (7), /action/gripper_position (1))",
    ])
    expect(card.actions?.[0]).toMatchObject({ label: expect.stringMatching(/--map state\.obs=KEY$/) })
  })

  it('a build without core 23e769f keeps the failed validate result empty', () => {
    localStorage.setItem('tt-robotics.mock.failed-result', 'empty')
    const done = finish(post('/api/robotics/dataset/validate', { path: BAG, model: 'reference-policy' }))
    expect(done.status).toBe('failed')
    expect(done.result).toEqual({})
  })

  it('the same bag against GR00T N1.7: cameras, joints, gripper and the instruction fit; the end-effector pose does not', () => {
    localStorage.setItem('tt-robotics.mock.robotics', 'ready')
    resetRobotics()
    at(1)
    const done = finish(post('/api/robotics/dataset/validate', { path: BAG, model: 'gr00t' }))
    expect(done.status).toBe('failed')
    expect((done.error as JobFailure).detail!.split('\n').map((l) => l.split(':')[0])).toEqual(['state.eef_9d', 'actions.eef_9d'])
  })

  it('validates against a spec recorded on disk, with no served model (GR00T N1.7 cannot run here)', () => {
    const job = post('/api/robotics/dataset/validate', { path: BAG, spec: '~/specs/GR00T-N1.7-3B-p150' })
    expect(job.cli).toBe(`tt robotics dataset validate ${HOME}/datasets/example-droid-rosbag --spec ${HOME}/specs/GR00T-N1.7-3B-p150`)
    const done = finish(job)
    expect(done.status).toBe('failed')
    const card = done.error as JobFailure
    expect(card.detail!.split('\n').map((l) => l.split(':')[0])).toEqual(['state.eef_9d', 'actions.eef_9d'])
    expect(card.actions?.[1]).toMatchObject({ label: `What the policy takes: tt robotics spec --recorded ${HOME}/specs/GR00T-N1.7-3B-p150` })
    expect(() => post('/api/robotics/dataset/validate', { path: BAG, model: 'reference-policy', spec: '~/specs/GR00T-N1.7-3B-p150' })).toThrow(expect.objectContaining({ status: 400, message: 'Give model or spec, not both.' }))
  })

  it('refuses before a job, as the API does: no path, a relative path, nothing there, a policy still starting', () => {
    expect(() => post('/api/robotics/dataset/validate', { path: ' ', model: 'reference-policy' })).toThrow(expect.objectContaining({ status: 400, message: "Give the dataset's path." }))
    expect(() => post('/api/robotics/dataset/validate', { path: 'datasets/x', model: 'reference-policy' })).toThrow(expect.objectContaining({ status: 400, message: "The dataset's path must be absolute or start with ~ (got 'datasets/x')." }))
    expect(() => post('/api/robotics/dataset/validate', { path: '~/nothing-here', model: 'reference-policy' })).toThrow(expect.objectContaining({ status: 404, message: `No dataset at ${HOME}/nothing-here.` }))
    expect(() => post('/api/robotics/dataset/validate', { path: BAG, model: 'gr00t' })).toThrow(expect.objectContaining({ status: 503 }))
  })

  it('converts the bag to LeRobot next to it, names each stream, and the copy validates; converting again is a 409', () => {
    const job = post('/api/robotics/dataset/convert', { src: BAG, to: 'lerobot' })
    const dst = `${HOME}/datasets/example-droid-rosbag-lerobot`
    expect(job.cli).toBe(`tt robotics dataset convert ${HOME}/datasets/example-droid-rosbag ${dst} --to lerobot`)
    const r = finish(job).result as unknown as ConvertResult
    expect(r).toMatchObject({ ok: true, to: 'lerobot', episodes: 12, frames: 4320, dst: { path: dst, format: 'lerobot', summary: 'LeRobot v3.0: 12 episodes, 4,320 frames, 15 fps' } })
    expect(r.names['/exterior_image_1_left/image_raw/compressed']).toBe('observation.images.exterior_image_1_left')
    expect(r.names['/action/joint_position']).toBe('action.joint_position')
    expect(r.next).toBe(`tt robotics dataset validate ${dst} --model MODEL`)
    now = 0
    const again = finish(post('/api/robotics/dataset/validate', { path: dst, model: 'reference-policy' }))
    expect(again.status).toBe('failed')
    expect(() => post('/api/robotics/dataset/convert', { src: BAG, to: 'lerobot' })).toThrow(expect.objectContaining({ status: 409, code: 'exists' }))
    expect(() => post('/api/robotics/dataset/convert', { src: BAG, to: 'rosbag2' })).toThrow(expect.objectContaining({ status: 400, message: "to is one of lerobot, lerobot-v21, mcap (got 'rosbag2')." }))
  })

  it("fine-tuning: every family not available here, with what a job would need (finetune --list --json)", () => {
    const r = call<{ families: Family[]; why_not: string; command: string }>('GET', '/api/robotics/finetune')
    expect(r.command).toBe('tt robotics finetune --list')
    expect(r.families.map((f) => [f.name, f.available])).toEqual([
      ['GR00T N1.x', false],
      ['X-VLA', false],
      ['RLDX-1', false],
    ])
    expect(r.families[0].needs).toMatch(/at least 2 Blackhole chips/)
  })
})
