// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

/** Small scale helpers for the SVG charts (no chart library: a few marks, Vesper tokens). */

export interface Scale {
  (v: number): number
  ticks: number[]
}

/** Clean tick values: 1, 2 or 5 times a power of ten. */
export function niceTicks(lo: number, hi: number, count = 5): number[] {
  if (!(hi > lo)) return [lo]
  const raw = (hi - lo) / count
  const pow = 10 ** Math.floor(Math.log10(raw))
  const step = [1, 2, 5, 10].map((m) => m * pow).find((s) => s >= raw) ?? raw
  const digits = Math.max(0, -Math.floor(Math.log10(step)))
  const out: number[] = []
  for (let i = Math.ceil(lo / step); i * step <= hi + step * 1e-9; i++) out.push(Number((i * step).toFixed(digits)))
  return out
}

export function linear(domain: [number, number], range: [number, number], count = 5): Scale {
  const [d0, d1] = domain
  const [r0, r1] = range
  const f = ((v: number) => (d1 === d0 ? r0 : r0 + ((v - d0) / (d1 - d0)) * (r1 - r0))) as Scale
  f.ticks = niceTicks(d0, d1, count)
  return f
}

/** A log scale with ticks at powers of ten (and 2 and 5 between them when the range is short). */
export function log10(domain: [number, number], range: [number, number]): Scale {
  const l0 = Math.log10(Math.max(domain[0], 1e-9))
  const l1 = Math.log10(Math.max(domain[1], domain[0] * 1.0001))
  const [r0, r1] = range
  const f = ((v: number) => r0 + ((Math.log10(Math.max(v, 1e-9)) - l0) / (l1 - l0)) * (r1 - r0)) as Scale
  const ticks: number[] = []
  const decades = Math.ceil(l1) - Math.floor(l0)
  for (let e = Math.floor(l0); e <= Math.ceil(l1); e++) {
    for (const m of decades <= 2 ? [1, 2, 5] : [1]) {
      const v = m * 10 ** e
      if (v >= domain[0] * 0.999 && v <= domain[1] * 1.001) ticks.push(v)
    }
  }
  f.ticks = ticks
  return f
}

/** 20,000 → "20k"; 0.0284 → "0.028"; 1e-3 → "0.001". */
export function fmtTick(v: number): string {
  if (Math.abs(v) >= 10_000) return `${+(v / 1000).toFixed(1)}k`
  if (Math.abs(v) >= 100) return v.toLocaleString('en-US', { maximumFractionDigits: 0 })
  if (Math.abs(v) >= 1) return `${+v.toFixed(2)}`
  return `${+v.toPrecision(2)}`
}

export const pct = (v: number, digits = 0) => `${(v * 100).toFixed(digits)}%`
