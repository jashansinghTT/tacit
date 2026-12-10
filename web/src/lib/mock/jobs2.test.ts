// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { JobFailure } from '../api/types'
import { cancel2, jobEvents, log2, snapshot2, startJob2, type StagePlan } from './jobs2'

let now = 0
const at = (secs: number) => (now = secs * 1000)

const PLAN: StagePlan[] = [
  { name: 'load', label: 'Load the dataset', secs: 1, detail: '869 episodes' },
  { name: 'fit', label: 'Train 3 seeds', secs: 4, detail: 'loss 0.029', count: { total: 20000, unit: 'steps' } },
  { name: 'save', label: 'Save checkpoints', secs: 1, detail: '3 checkpoints' },
]
const CLI = { command: 'tt robotics demo train ds_8k2m --steps 20000 --seeds 3', argv: ['tt', 'robotics', 'demo', 'train', 'ds_8k2m', '--steps', '20000', '--seeds', '3'] }

beforeEach(() => {
  now = 0
  vi.spyOn(performance, 'now').mockImplementation(() => now)
  localStorage.clear()
})
afterEach(() => vi.restoreAllMocks())

describe('mock v2 jobs', () => {
  it('queue, run and finish on a timeline, with tt-cli log lines', () => {
    const id = startJob2({ kind: 'train_v2', skillId: 'sk_sort', plan: PLAN, cli: CLI, queuedSecs: 0.5 })
    expect(snapshot2(id)!.status).toBe('queued')
    at(2)
    const run = snapshot2(id)!
    expect(run.status).toBe('running')
    expect(run.stage).toBe('fit')
    expect(run.stages.map((s) => s.status)).toEqual(['done', 'running', 'pending'])
    expect(run.cli).toBe(CLI.command)
    at(7)
    const done = snapshot2(id)!
    expect(done.status).toBe('done')
    expect(done.finished_at).toBeTruthy()
    const { lines } = log2(id)!
    expect(lines.map((l) => l.n)).toEqual(lines.map((_, i) => i + 1))
    expect(lines[0].text).toBe('▸ Load the dataset')
    expect(lines.some((l) => l.text === '✓ Train 3 seeds 4.0s: loss 0.029')).toBe(true)
    expect(lines[lines.length - 1].text).toBe('Done')
    // the log pages by line number
    expect(log2(id, 3)!.lines[0].n).toBe(4)
  })

  it('fails with a failure card shaped like the backend’s', () => {
    const id = startJob2({
      kind: 'eval',
      skillId: 'sk_sort',
      plan: PLAN,
      cli: CLI,
      fail: { stage: 'fit', atFrac: 0.5, card: { cause: 'GR00T N1.7 on chip 3 is not answering', evidence: 'ModelUnavailable: connection refused' }, lines: [{ level: 'error', text: 'httpx.ConnectError' }] },
    })
    at(4)
    const j = snapshot2(id)!
    expect(j.status).toBe('failed')
    expect(j.stages.map((s) => s.status)).toEqual(['done', 'failed', 'pending'])
    const card = j.error as JobFailure
    expect(card.cause).toBe('GR00T N1.7 on chip 3 is not answering')
    expect(card.consequence).toBe('The job stopped at “Train 3 seeds”; the 1 stage after it did not run.')
    expect(card.actions!.map((a) => (typeof a === 'string' ? a : a.kind))).toEqual(['retry', 'log'])
    const lines = log2(id)!.lines
    expect(lines[card.log_line! - 1].text).toBe('httpx.ConnectError')
    // time moves on, the job stays failed
    at(20)
    expect(snapshot2(id)!.status).toBe('failed')
  })

  it('the fault switch fails new jobs of a kind at their first stage, like TT_ROBOTICS_FAULT', () => {
    localStorage.setItem('tt-robotics.mock.fault', 'dataset')
    const id = startJob2({ kind: 'dataset', skillId: 'sk_sort', plan: PLAN, cli: CLI })
    at(1)
    const j = snapshot2(id)!
    expect(j.status).toBe('failed')
    expect((j.error as JobFailure).cause).toBe('injected fault (TT_ROBOTICS_FAULT)')
    const other = startJob2({ kind: 'train_v2', skillId: 'sk_sort', plan: PLAN, cli: CLI })
    at(9)
    expect(snapshot2(other)!.status).toBe('done')
  })

  it('cancels through cancelling, and refuses a finished job', () => {
    const id = startJob2({ kind: 'train_v2', skillId: 'sk_sort', plan: PLAN, cli: CLI })
    at(2)
    expect(cancel2(id)).toMatchObject({ status: 'cancelling' })
    at(3)
    const j = snapshot2(id)!
    expect(j.status).toBe('cancelled')
    expect(j.stages.map((s) => s.status)).toEqual(['done', 'cancelled', 'pending'])
    expect(log2(id)!.lines.at(-1)!.text).toBe('✗ Cancelled during “Train 3 seeds”')
    expect(cancel2(id)).toBe('not_running')
  })

  it('a queued job is cancelled at once', () => {
    const id = startJob2({ kind: 'train_v2', skillId: 'sk_sort', plan: PLAN, cli: CLI, queuedSecs: 5 })
    at(1)
    expect(cancel2(id)).toMatchObject({ status: 'cancelled' })
  })

  it('the socket sends typed events between snapshots', () => {
    const id = startJob2({ kind: 'train_v2', skillId: 'sk_sort', plan: PLAN, cli: CLI })
    at(0.5)
    const first = jobEvents(id, null)!
    expect(first.snapshot).not.toBeNull()
    at(3)
    const next = jobEvents(id, first.state)!
    const types = next.events.map((e) => e.type)
    expect(types).toContain('log')
    expect(next.events).toContainEqual({ type: 'step', key: 'load', state: 'done', label: 'Load the dataset', detail: '869 episodes' })
    expect(next.events).toContainEqual(expect.objectContaining({ type: 'progress', key: 'fit', total: 20000, unit: 'steps' }))
    at(9)
    const last = jobEvents(id, next.state)!
    expect(last.final).toBe(true)
    expect(last.snapshot!.status).toBe('done')
  })

  it('replays a captured log by its timestamps', () => {
    const id = startJob2({
      kind: 'process',
      skillId: 'sk_x',
      plan: [{ name: 'decode', label: 'Decode the video', secs: 1 }],
      cli: null,
      replay: [
        { at: 0, level: 'info', text: '▸ Decode the video: transcode' },
        { at: 1, level: 'info', text: '✓ Decode the video 3.3s: 1280x720' },
      ],
    })
    at(0.5)
    expect(log2(id)!.lines.map((l) => l.text)).toEqual(['▸ Decode the video: transcode'])
    at(2)
    expect(log2(id)!.lines.map((l) => l.text)).toEqual(['▸ Decode the video: transcode', '✓ Decode the video 3.3s: 1280x720'])
  })
})
