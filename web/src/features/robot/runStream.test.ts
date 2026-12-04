// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { beforeEach, describe, expect, it, vi } from 'vitest'

// The backend calls, held by the test: `run` answers when the test resolves it, `socket` records opens.
const pending: ((v: { run_id: string }) => void)[] = []
const opened: string[] = []
vi.mock('@/lib/api/robot', () => ({
  robotApi: {
    run: () => new Promise<{ run_id: string }>((resolve) => pending.push(resolve)),
    socket: (runId: string) => {
      opened.push(runId)
      return { onMessage: () => undefined, onState: () => undefined, close: () => undefined }
    },
  },
}))

const { clearRun, startRun, stopRun, useRunUi } = await import('./runStream')

describe('a run stopped while it is starting', () => {
  beforeEach(() => {
    clearRun()
    pending.length = 0
    opened.length = 0
  })

  it('is stopped, not idle, and never opens its stream', async () => {
    const run = startRun('sk_sort', 'scripted', 7)
    expect(useRunUi.getState().status).toBe('starting')
    stopRun()
    expect(useRunUi.getState().status).toBe('stopped')
    // the backend answers after the Stop
    pending[0]({ run_id: 'rr_late' })
    await run
    expect(opened).toEqual([])
    expect(useRunUi.getState().status).toBe('stopped')
  })

  it('a newer start wins over an older one that answers late', async () => {
    const first = startRun('sk_sort', 'replay', 0)
    const second = startRun('sk_sort', 'scripted', 3)
    pending[1]({ run_id: 'rr_second' })
    await second
    pending[0]({ run_id: 'rr_first' })
    await first
    expect(opened).toEqual(['rr_second'])
    expect(useRunUi.getState()).toMatchObject({ runId: 'rr_second', mode: 'scripted', seed: 3, status: 'starting' })
  })

  it('closing the view while starting leaves nothing running', async () => {
    const run = startRun('sk_sort', 'replay', 0)
    clearRun()
    pending[0]({ run_id: 'rr_closed' })
    await run
    expect(opened).toEqual([])
    expect(useRunUi.getState().status).toBe('idle')
  })
})
