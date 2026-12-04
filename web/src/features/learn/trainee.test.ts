// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { ProgressEntry } from '@/lib/api/learn'
import { progressByLesson, progressLines, sameName, tidy, useTrainee, useTraineeAsk, withTrainee } from './trainee'

const row = (name: string, skill: string, p: Partial<ProgressEntry> = {}): ProgressEntry => ({
  trainee: { id: `x_${name.toLowerCase().replace(/\W/g, '')}`, name },
  skill_id: skill,
  skill_title: `Lesson ${skill}`,
  steps_done: 0,
  steps_total: 6,
  best_score: null,
  quiz_score: null,
  passed: false,
  certificate: null,
  updated_at: '2026-11-30T10:00:00Z',
  ...p,
})

describe('names', () => {
  it('compare like the backend files them: case and spacing do not matter', () => {
    expect(sameName('Sam Okafor', '  sam   okafor ')).toBe(true)
    expect(sameName('Sam Okafor', 'Sam Okafo')).toBe(false)
    expect(tidy('  Ana   Souza ')).toBe('Ana Souza')
  })
})

describe('progressByLesson', () => {
  it('is empty without a trainee', () => {
    expect(progressByLesson([row('Sam Okafor', 'sk_a')], null).size).toBe(0)
  })

  it("keeps only the trainee's records", () => {
    const m = progressByLesson([row('Sam Okafor', 'sk_a', { steps_done: 2 }), row('Ana Souza', 'sk_a', { steps_done: 6 })], 'sam okafor')
    expect([...m.keys()]).toEqual(['sk_a'])
    expect(m.get('sk_a')?.steps_done).toBe(2)
  })

  it('merges two records of one person for one lesson (old id and name-based id)', () => {
    const m = progressByLesson(
      [
        { ...row('Sam Okafor', 'sk_a', { steps_done: 4, best_score: 0.81, updated_at: '2026-11-29T08:00:00Z' }), trainee: { id: 'u_sam', name: 'Sam Okafor' } },
        row('Sam Okafor', 'sk_a', { steps_done: 1, best_score: 0.6, quiz_score: 1, passed: true, certificate: '/c.svg', updated_at: '2026-11-30T09:00:00Z' }),
      ],
      'Sam Okafor',
    )
    expect(m.get('sk_a')).toEqual({ steps_done: 4, steps_total: 6, best_score: 0.81, quiz_score: 1, passed: true, certificate: '/c.svg', updated_at: '2026-11-30T09:00:00Z' })
  })
})

describe('progressLines', () => {
  it('gives one line per person and lesson, newest first', () => {
    const lines = progressLines([
      row('Ana Souza', 'sk_a', { updated_at: '2026-11-20T10:00:00Z' }),
      row('Sam Okafor', 'sk_a', { steps_done: 3, updated_at: '2026-11-29T10:00:00Z' }),
      row('sam okafor', 'sk_a', { steps_done: 5, updated_at: '2026-11-28T10:00:00Z' }),
      row('Sam Okafor', 'sk_b', { updated_at: '2026-11-30T10:00:00Z' }),
    ])
    expect(lines.map((l) => [l.name, l.skill_id, l.steps_done])).toEqual([
      ['Sam Okafor', 'sk_b', 0],
      ['Sam Okafor', 'sk_a', 5],
      ['Ana Souza', 'sk_a', 0],
    ])
  })
})

describe('withTrainee', () => {
  beforeEach(() => {
    useTrainee.getState().setName(null)
    useTraineeAsk.setState({ open: false, then: null })
  })

  it('runs at once when a trainee is chosen', () => {
    useTrainee.getState().setName('Sam Okafor')
    const fn = vi.fn()
    withTrainee(fn)
    expect(fn).toHaveBeenCalledOnce()
    expect(useTraineeAsk.getState().open).toBe(false)
  })

  it('asks for a name first, then carries on with what the trainee was doing', () => {
    const fn = vi.fn()
    withTrainee(fn)
    expect(fn).not.toHaveBeenCalled()
    expect(useTraineeAsk.getState().open).toBe(true)
    useTrainee.getState().setName(' Ravi  Iyer ')
    useTraineeAsk.getState().picked()
    expect(fn).toHaveBeenCalledOnce()
    expect(useTrainee.getState().name).toBe('Ravi Iyer')
    expect(localStorage.getItem('tt-robotics.trainee')).toBe('Ravi Iyer')
  })

  it('drops the pending action when the dialog is closed without a name', () => {
    const fn = vi.fn()
    withTrainee(fn)
    useTraineeAsk.getState().setOpen(false)
    expect(useTraineeAsk.getState().then).toBeNull()
    expect(fn).not.toHaveBeenCalled()
  })
})
