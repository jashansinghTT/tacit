// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { describe, expect, it } from 'vitest'
import { fmtTick, linear, log10, niceTicks } from './scale'

describe('chart scales', () => {
  it('ticks land on clean numbers', () => {
    expect(niceTicks(0, 20000, 4)).toEqual([0, 5000, 10000, 15000, 20000])
    expect(niceTicks(0, 1, 5)).toEqual([0, 0.2, 0.4, 0.6, 0.8, 1])
  })
  it('maps a linear domain onto a range', () => {
    const x = linear([0, 100], [0, 400])
    expect(x(25)).toBe(100)
  })
  it('maps a log domain and ticks at powers of ten', () => {
    const y = log10([0.01, 1], [200, 0])
    expect(y(0.1)).toBeCloseTo(100)
    expect(y.ticks).toEqual([0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1])
  })
  it('formats ticks compactly', () => {
    expect(fmtTick(20000)).toBe('20k')
    expect(fmtTick(500)).toBe('500')
    expect(fmtTick(0.0284)).toBe('0.028')
  })
})
