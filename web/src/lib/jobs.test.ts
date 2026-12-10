// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { describe, expect, it } from 'vitest'
import { reportFinish } from './jobs'

describe('when a job view reports a job as finished', () => {
  it('not while it runs; once when it ends', () => {
    expect(reportFinish(null, { id: 'j1', status: 'running', result: null })).toBeNull()
    const first = reportFinish(null, { id: 'j1', status: 'done', result: { ok: true } })
    expect(first).toEqual({ id: 'j1', empty: false })
    expect(reportFinish(first, { id: 'j1', status: 'done', result: { ok: true } })).toBeNull()
  })

  it("again when a failed job's result arrives after the failure event (the report of a dataset that does not fit)", () => {
    // the socket's error event marks the held snapshot failed, result still {}; the next snapshot has the result
    const first = reportFinish(null, { id: 'j2', status: 'failed', result: {} })
    expect(first).toEqual({ id: 'j2', empty: true })
    const second = reportFinish(first, { id: 'j2', status: 'failed', result: { ok: false, fields: [] } })
    expect(second).toEqual({ id: 'j2', empty: false })
    expect(reportFinish(second, { id: 'j2', status: 'failed', result: { ok: false, fields: [] } })).toBeNull()
  })

  it('for a new job, even if the last one was reported', () => {
    expect(reportFinish({ id: 'j1', empty: false }, { id: 'j3', status: 'failed', result: null })).toEqual({ id: 'j3', empty: true })
  })
})
