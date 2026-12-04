// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { describe, expect, it } from 'vitest'
import { wilson } from './stats'

describe('wilson', () => {
  it('matches tt_robotics_sim.stats.wilson (93/100 -> 0.8625, 0.9657; 20/20 -> 0.8389, 1)', () => {
    const [lo, hi] = wilson(93, 100)
    expect(lo).toBeCloseTo(0.8625, 4)
    expect(hi).toBeCloseTo(0.9657, 4)
    const [l2, h2] = wilson(20, 20)
    expect(l2).toBeCloseTo(0.8389, 3)
    expect(h2).toBe(1)
    expect(wilson(0, 50)[0]).toBe(0)
  })
})
