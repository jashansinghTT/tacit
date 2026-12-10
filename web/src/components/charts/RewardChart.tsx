// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useLayoutEffect, useRef, useState } from 'react'
import { Typography } from '@tenstorrent/vesper/typography'
import type { MetricRow } from '@/lib/train'
import { fmtTick, linear } from './scale'

const H = 200
const M = { top: 12, right: 16, bottom: 28, left: 56 }
const axisText = { fontFamily: 'var(--vesper-font-mono)', fontSize: 11, fill: 'var(--vesper-color-text-tertiary)' }

/** A training run's mean episode reward by iteration (one line), with the value under the pointer or arrow keys. */
export function RewardChart({ rows, title }: { rows: MetricRow[]; title: string }) {
  const ref = useRef<HTMLDivElement>(null)
  const [width, setWidth] = useState(640)
  const [hover, setHover] = useState<number | null>(null)
  useLayoutEffect(() => {
    const el = ref.current
    if (!el) return
    setWidth(el.clientWidth || 640)
    const ro = new ResizeObserver(() => setWidth(el.clientWidth || 640))
    ro.observe(el)
    return () => ro.disconnect()
  }, [])
  if (rows.length === 0) return null
  const its = rows.map((r) => r.iteration)
  const rewards = rows.map((r) => r.reward)
  const lo = Math.min(...rewards)
  const hi = Math.max(...rewards)
  const pad = (hi - lo) * 0.08 || 1
  const x = linear([Math.min(...its), Math.max(Math.max(...its), 1)], [M.left, width - M.right], 5)
  const y = linear([lo - pad, hi + pad], [H - M.bottom, M.top], 4)
  const path = rows.map((r, i) => `${i ? 'L' : 'M'}${x(r.iteration).toFixed(1)},${y(r.reward).toFixed(1)}`).join('')
  const at = hover != null ? rows[hover] : null
  const first = rows[0]
  const last = rows[rows.length - 1]
  return (
    <figure className="flex flex-col gap-vesper-2" data-testid="reward-chart">
      <Typography as="figcaption" variant="label-sm" className="text-vesper-text-primary">
        {title} <span className="text-vesper-text-tertiary">(mean episode reward by iteration)</span>
      </Typography>
      <div ref={ref} className="relative">
        <svg
          width={width}
          height={H}
          role="img"
          tabIndex={0}
          aria-label={`Reward from ${fmtTick(first.reward)} at iteration ${first.iteration} to ${fmtTick(last.reward)} at iteration ${last.iteration}. Arrow keys read each point.`}
          className="overflow-visible rounded-vesper-1 outline-none focus-visible:shadow-vesper-focus-ring"
          onPointerMove={(e) => {
            const px = e.clientX - e.currentTarget.getBoundingClientRect().left
            let best = 0
            rows.forEach((r, i) => {
              if (Math.abs(x(r.iteration) - px) < Math.abs(x(rows[best].iteration) - px)) best = i
            })
            setHover(best)
          }}
          onPointerLeave={() => setHover(null)}
          onBlur={() => setHover(null)}
          onKeyDown={(e) => {
            if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return
            e.preventDefault()
            const i = hover == null ? rows.length - 1 : hover + (e.key === 'ArrowRight' ? 1 : -1)
            setHover(Math.max(0, Math.min(rows.length - 1, i)))
          }}
        >
          {y.ticks.map((t) => (
            <g key={t}>
              <line x1={M.left} x2={width - M.right} y1={y(t)} y2={y(t)} stroke="var(--vesper-color-border-tertiary)" strokeWidth={1} />
              <text x={M.left - 8} y={y(t)} dy="0.32em" textAnchor="end" style={axisText}>
                {fmtTick(t)}
              </text>
            </g>
          ))}
          {x.ticks.map((t) => (
            <text key={t} x={x(t)} y={H - 8} textAnchor="middle" style={axisText}>
              {fmtTick(t)}
            </text>
          ))}
          <path d={path} fill="none" stroke="var(--tt-robotics-chart-1)" strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
          {at && (
            <g>
              <line x1={x(at.iteration)} x2={x(at.iteration)} y1={M.top} y2={H - M.bottom} stroke="var(--vesper-color-border-strong)" strokeWidth={1} opacity={0.5} />
              <circle cx={x(at.iteration)} cy={y(at.reward)} r={3.5} fill="var(--tt-robotics-chart-1)" />
            </g>
          )}
        </svg>
        {at && (
          <div
            role="presentation"
            className="pointer-events-none absolute top-0 z-10 rounded-vesper-1 border border-vesper-border-tertiary bg-vesper-background-primary px-vesper-3 py-vesper-2 shadow-vesper-200"
            style={{ left: Math.min(Math.max(x(at.iteration) + 12, 0), width - 180) }}
          >
            <Typography as="div" variant="label-xs-mono" className="text-vesper-text-tertiary">
              iteration {at.iteration} · {at.wall_s.toFixed(1)} s
            </Typography>
            <Typography as="div" variant="label-sm-mono" className="text-vesper-text-primary tabular-nums">
              reward {fmtTick(at.reward)}
            </Typography>
          </div>
        )}
      </div>
    </figure>
  )
}
