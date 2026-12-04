// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { describe, expect, it } from 'vitest'
import type { LogLine } from '@/lib/api/types'
import { failureActions, formatLogLine, isNearBottom, mergeLines } from './log'

const line = (n: number, text = `line ${n}`, level = 'info'): LogLine => ({ n, t: 0, level, text })

describe('isNearBottom (log follow)', () => {
  it('follows within 32px of the bottom', () => {
    expect(isNearBottom({ scrollTop: 700, scrollHeight: 1000, clientHeight: 300 })).toBe(true)
    expect(isNearBottom({ scrollTop: 668, scrollHeight: 1000, clientHeight: 300 })).toBe(true)
  })
  it('stops following once the reader scrolls up', () => {
    expect(isNearBottom({ scrollTop: 667, scrollHeight: 1000, clientHeight: 300 })).toBe(false)
    expect(isNearBottom({ scrollTop: 0, scrollHeight: 1000, clientHeight: 300 })).toBe(false)
  })
  it('follows a log shorter than its box', () => {
    expect(isNearBottom({ scrollTop: 0, scrollHeight: 200, clientHeight: 300 })).toBe(true)
  })
})

describe('mergeLines', () => {
  it('appends new lines in order', () => {
    expect(mergeLines([line(1), line(2)], [line(3), line(4)]).map((l) => l.n)).toEqual([1, 2, 3, 4])
  })
  it('drops lines a reconnecting socket replays, and sorts', () => {
    expect(mergeLines([line(1), line(2), line(3)], [line(2), line(5), line(4)]).map((l) => l.n)).toEqual([1, 2, 3, 4, 5])
  })
  it('keeps only the newest lines past the limit', () => {
    const out = mergeLines([line(1), line(2), line(3)], [line(4)], 2)
    expect(out.map((l) => l.n)).toEqual([3, 4])
  })
})

describe('formatLogLine', () => {
  it('reads like TT Studio job logs', () => {
    const t = new Date(2026, 10, 30, 14, 3, 7).getTime() / 1000
    expect(formatLogLine({ n: 1, t, level: 'warn', text: 'slow' })).toBe('[14:03:07] WARNING slow')
  })
})

describe('failureActions', () => {
  it('pulls the command out of a tt-cli sentence', () => {
    const [a] = failureActions({ cause: 'x', actions: ['Free it with `tt model stop gr00t`, then re-run.'] })
    expect(a).toEqual({ label: 'Free it with tt model stop gr00t, then re-run.', kind: 'command', command: 'tt model stop gr00t' })
  })
  it('keeps structured actions', () => {
    const act = { label: 'View log', kind: 'log' as const }
    expect(failureActions({ cause: 'x', actions: [act] })).toEqual([act])
  })
})
