// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

/**
 * Wilson score interval, 95% (as the robot part computes it). Used only to draw intervals for rows
 * the API sends as counts (training's sim-val checkpoints); every summary rate comes from the API.
 */
export function wilson(k: number, n: number): [number, number] {
  if (n <= 0) return [0, 1]
  const z = 1.959963984540054
  const p = k / n
  const d = 1 + (z * z) / n
  const c = (p + (z * z) / (2 * n)) / d
  const h = (z * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n))) / d
  // exact ends, as tt_robotics_sim.stats.wilson: k = 0 has lower bound 0, k = n upper bound 1
  return [k === 0 ? 0 : Math.max(0, c - h), k === n ? 1 : Math.min(1, c + h)]
}
