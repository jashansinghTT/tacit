// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { describe, expect, it } from 'vitest'
import { formatDuration } from './duration'

describe('formatDuration (tt-cli)', () => {
  it('hides anything under 0.8 s by default', () => {
    expect(formatDuration(420)).toBeNull()
    expect(formatDuration(799)).toBeNull()
    expect(formatDuration(null)).toBeNull()
  })
  it('formats like tt-cli', () => {
    expect(formatDuration(420, { min: 0 })).toBe('420ms')
    expect(formatDuration(850)).toBe('850ms')
    expect(formatDuration(5000)).toBe('5.0s')
    expect(formatDuration(12_400)).toBe('12.4s')
    expect(formatDuration(214_000)).toBe('3m 34s')
    expect(formatDuration(669_000)).toBe('11m 09s')
    expect(formatDuration(3_720_000)).toBe('1h 02m')
  })
})
