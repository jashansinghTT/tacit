// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import type { Rate } from '@/lib/api/types'
import { cn } from '@/lib/cn'

const p1 = (v: number) => (v * 100).toFixed(1)

/** "97/100 = 97% (95% CI 91.5-99.4)", the robot part's wording. */
export function rateText(r: Rate) {
  return `${r.k}/${r.n} = ${Math.round(r.rate * 100)}% (95% CI ${p1(r.ci[0])}-${p1(r.ci[1])})`
}

export function rateLabel(r: Rate, what = 'success') {
  return `${what} ${r.k} of ${r.n}, ${Math.round(r.rate * 100)}%, 95% interval ${p1(r.ci[0])} to ${p1(r.ci[1])}%`
}

/**
 * A success rate on a 0–100% track: the Wilson 95% interval as a band and the rate as a dot
 * (robot.md e). An optional baseline sits on the same track as a neutral tick, and an optional
 * threshold (robot-ready: the lower bound at 80%) as a hairline.
 */
export function RateBar({ rate, baseline, threshold, label, className, tone = 1 }: { rate: Rate; baseline?: Rate | null; threshold?: number; label: string; className?: string; tone?: 1 | 2 }) {
  const color = tone === 1 ? 'var(--tt-robotics-chart-1)' : 'var(--tt-robotics-chart-2)'
  const x = (v: number) => `${Math.max(0, Math.min(100, v * 100))}%`
  return (
    <div
      role="img"
      aria-label={`${label}: ${rateLabel(rate)}${baseline ? `; baseline ${rateLabel(baseline, '')}` : ''}`}
      className={cn('relative h-4 min-w-32', className)}
      data-testid="rate-bar"
    >
      <div className="absolute inset-x-0 top-1/2 h-1 -translate-y-1/2 rounded-full bg-vesper-tint-neutral-300" />
      {threshold != null && <div className="absolute top-0 bottom-0 w-px bg-vesper-border-primary" style={{ left: x(threshold) }} />}
      {baseline && (
        <div
          className="absolute top-1/2 h-3 w-0.5 -translate-x-1/2 -translate-y-1/2 rounded-full"
          style={{ left: x(baseline.rate), background: 'var(--tt-robotics-chart-neutral)' }}
          data-testid="rate-bar-baseline"
        />
      )}
      <div
        className="absolute top-1/2 h-1.5 -translate-y-1/2 rounded-full opacity-40"
        style={{ left: x(rate.ci[0]), width: `${Math.max(0.5, (rate.ci[1] - rate.ci[0]) * 100)}%`, background: color }}
      />
      <div
        className="absolute top-1/2 size-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full ring-2 ring-vesper-background-secondary"
        style={{ left: x(rate.rate), background: color }}
      />
    </div>
  )
}

/**
 * A paired difference (policy minus baseline, in points) with its 95% interval, on a track centred
 * on zero: left of the line is worse than the baseline, right is better.
 */
export function DiffBar({ diff, ci, label, className }: { diff: number; ci: [number, number]; label: string; className?: string }) {
  const span = Math.max(0.1, Math.abs(ci[0]), Math.abs(ci[1]), Math.abs(diff)) * 1.1
  const x = (v: number) => `${50 + (v / span) * 50}%`
  const pts = (v: number) => `${v >= 0 ? '+' : '−'}${Math.abs(v * 100).toFixed(1)}`
  return (
    <div role="img" aria-label={`${label}: ${pts(diff)} points, 95% interval ${pts(ci[0])} to ${pts(ci[1])}`} className={cn('relative h-4 min-w-28', className)} data-testid="diff-bar">
      <div className="absolute inset-x-0 top-1/2 h-px -translate-y-1/2 bg-vesper-border-tertiary" />
      <div className="absolute top-0 bottom-0 w-px bg-vesper-border-strong opacity-50" style={{ left: '50%' }} />
      <div className="absolute top-1/2 h-1.5 -translate-y-1/2 rounded-full opacity-40" style={{ left: x(ci[0]), width: `${((ci[1] - ci[0]) / span) * 50}%`, background: 'var(--tt-robotics-chart-1)' }} />
      <div className="absolute top-1/2 size-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full ring-2 ring-vesper-background-secondary" style={{ left: x(diff), background: 'var(--tt-robotics-chart-1)' }} />
    </div>
  )
}
