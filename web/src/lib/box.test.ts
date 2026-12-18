// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { describe, expect, it } from 'vitest'
import type { BoxChip, BoxStatus, PipelineStep } from './api/types'
import { groupState, serveFor, summarizeBox } from './box'

// The default recipe's four groups, one per chip; GR00T on chip 3 is optional.
const GROUPS: [string, string, number][] = [
  ['vision', 'tt-robotics-vision', 4],
  ['speech', 'cohost-speech', 3],
  ['llm', 'gpt-oss-20b-fast', 1],
  ['gr00t', 'gr00t', 1],
]

function chip(id: number, healthy: boolean, extra: Partial<BoxChip> = {}): BoxChip {
  const [, group, n] = GROUPS[id]
  const models = Array.from({ length: n }, (_, i) => ({ name: `${group}-${i}`, role: '', port: 21000 + id * 10 + i, healthy, p50_ms: healthy ? 5 : null, calls: 0, backend: 'tt' as const }))
  return { id, board: id < 2 ? 'p300c #1' : 'p300c #2', group, status: healthy ? 'ok' : 'down', models, ...extra }
}

function box(chips: BoxChip[]): BoxStatus {
  const models = chips.flatMap((c) => c.models)
  return { host: 'qb2', updated_at: '', chips, totals: { models: models.length, healthy: models.filter((m) => m.healthy).length, chips: 4 } }
}

function serve(id: number, state: string, extra: Partial<PipelineStep> = {}): PipelineStep {
  const [name] = GROUPS[id]
  return {
    key: 'serve', title: `Serve ${name}`, description: '', command: 'tt serve x', argv: ['tt'], runs_on: `chip:${id}`, status: 'idle', job_id: null,
    summary: '', run: null, logs_command: null, cancel_command: null, group: name, optional: id === 3, state, ...extra,
  }
}

describe("the reference app's models, nobody started (tacit#9)", () => {
  // only X-VLA serves, on chip 0 (`tt robotics serve`); `demo up` never ran
  const chips = [0, 1, 2, 3].map((i) => chip(i, false, { requested: false }))
  const serves = [serve(0, 'blocked', { requested: false, held_by: 'changh95/xvla-base-p150' }), ...[1, 2, 3].map((i) => serve(i, 'absent', { requested: false }))]

  it('calls every group not started, not down or blocked', () => {
    expect(chips.map((c) => groupState(c, serveFor(c, serves)))).toEqual(['not_started', 'not_started', 'not_started', 'not_started'])
  })

  it('is idle, not partial: no model is down, nothing is counted, no alarm', () => {
    const s = summarizeBox(box(chips), false, serves)
    expect(s).toMatchObject({ health: 'idle', requiredDown: false, healthy: 0, total: 0, label: 'Not started', note: "Reference app's models not started", hardwareTone: 'success' })
  })

  it('says the same before the pipeline answers, from the box alone', () => {
    expect(summarizeBox(box(chips), false, undefined)).toMatchObject({ health: 'idle', requiredDown: false, label: 'Not started' })
  })

  it('counts only the groups that were asked for, when some were', () => {
    // the vision co-host serves (another stack started it), the rest of the reference app was never started
    const mixed = [chip(0, true, { requested: false }), ...[1, 2, 3].map((i) => chip(i, false, { requested: false }))]
    const s = summarizeBox(box(mixed), false, [serve(0, 'ready', { requested: false }), ...serves.slice(1)])
    expect(s).toMatchObject({ health: 'idle', requiredDown: false, healthy: 4, total: 4, label: '4/4 models', note: 'Speech, LLM, GR00T not started' })
  })

  it('is down for the one group that was asked for and stopped, and names the rest not started', () => {
    // `serve --stack reference` started speech alone and it stopped; X-VLA holds chip 0
    const mixed = [chip(0, false, { requested: false }), chip(1, false, { requested: true }), ...[2, 3].map((i) => chip(i, false, { requested: false }))]
    const s = summarizeBox(box(mixed), false, [serves[0], serve(1, 'absent', { requested: true }), ...serves.slice(2)])
    expect(s).toMatchObject({ health: 'partial', requiredDown: true, healthy: 0, total: 3, label: '0/3 models', note: 'Speech down, Vision, LLM, GR00T not started', hardwareTone: 'warning' })
  })
})

describe("the reference app's models, asked for", () => {
  it('is down when demo up ran and a required group does not serve', () => {
    const chips = [chip(0, false, { requested: true }), chip(1, true, { requested: true }), chip(2, true, { requested: true }), chip(3, true, { requested: true })]
    const serves = [serve(0, 'blocked', { requested: true, held_by: 'changh95/xvla-base-p150' }), serve(1, 'ready'), serve(2, 'ready'), serve(3, 'ready')]
    expect(groupState(chips[0], serves[0])).toBe('blocked')
    expect(summarizeBox(box(chips), false, serves)).toMatchObject({ health: 'partial', requiredDown: true, label: '5/9 models', note: 'Vision blocked' })
  })

  it('is down as before with a backend that does not say who asked (no `requested`)', () => {
    const chips = [chip(0, true), chip(1, false), chip(2, true), chip(3, true)]
    const serves = [serve(0, 'ready'), serve(1, 'absent'), serve(2, 'ready'), serve(3, 'ready')]
    expect(groupState(chips[1], serves[1])).toBe('down')
    expect(summarizeBox(box(chips), false, serves)).toMatchObject({ health: 'partial', requiredDown: true, label: '6/9 models', hardwareTone: 'warning' })
  })

  it('is ok when every group serves', () => {
    const chips = [0, 1, 2, 3].map((i) => chip(i, true, { requested: true }))
    const s = summarizeBox(box(chips), false, [0, 1, 2, 3].map((i) => serve(i, 'ready', { requested: true })))
    expect(s).toMatchObject({ health: 'ok', requiredDown: false, label: '9/9 models', note: null, hardwareTone: 'success' })
  })
})
