// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useLayoutEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { Typography } from '@tenstorrent/vesper/typography'
import type { Rate, TrainMetricRow } from '@/lib/api/types'
import { fmtTick, linear, log10, pct } from './scale'

const H = 220
const M = { top: 12, right: 16, bottom: 28, left: 52 }

function useWidth() {
  const ref = useRef<HTMLDivElement>(null)
  const [w, setW] = useState(640)
  useLayoutEffect(() => {
    const el = ref.current
    if (!el) return
    setW(el.clientWidth || 640)
    const ro = new ResizeObserver(() => setW(el.clientWidth || 640))
    ro.observe(el)
    return () => ro.disconnect()
  }, [])
  return [ref, w] as const
}

function Legend({ items }: { items: { label: string; color: string; kind: 'line' | 'dot' | 'band' }[] }) {
  return (
    <ul className="flex flex-wrap items-center gap-x-vesper-4 gap-y-vesper-1" aria-hidden>
      {items.map((it) => (
        <li key={it.label} className="flex items-center gap-vesper-2">
          {it.kind === 'line' && <span className="h-0.5 w-4 rounded-full" style={{ background: it.color }} />}
          {it.kind === 'dot' && <span className="size-2 rounded-full" style={{ background: it.color }} />}
          {it.kind === 'band' && <span className="h-2 w-4 rounded-vesper-half opacity-25" style={{ background: it.color }} />}
          <Typography as="span" variant="label-xs" className="text-vesper-text-secondary">
            {it.label}
          </Typography>
        </li>
      ))}
    </ul>
  )
}

function Tip({ x, y, width, children }: { x: number; y: number; width: number; children: ReactNode }) {
  const left = Math.min(Math.max(x + 12, 0), width - 200)
  return (
    <div
      role="presentation"
      className="pointer-events-none absolute z-10 w-48 rounded-vesper-1 border border-vesper-border-tertiary bg-vesper-background-primary px-vesper-3 py-vesper-2 shadow-vesper-200"
      style={{ left, top: Math.max(0, y - 8) }}
    >
      {children}
    </div>
  )
}

const axisText = { fontFamily: 'var(--vesper-font-mono)', fontSize: 11, fill: 'var(--vesper-color-text-tertiary)' }

/** Per step: the median and the range across seeds. */
function bySeedBand(rows: TrainMetricRow[], key: 'loss' | 'val_loss') {
  const steps = new Map<number, number[]>()
  for (const r of rows) {
    const v = r[key]
    if (v == null || !(v > 0)) continue
    steps.set(r.step, [...(steps.get(r.step) ?? []), v])
  }
  return [...steps.entries()]
    .sort((a, b) => a[0] - b[0])
    .map(([step, vs]) => {
      const s = [...vs].sort((a, b) => a - b)
      return { step, min: s[0], max: s[s.length - 1], mid: s[Math.floor((s.length - 1) / 2)], n: s.length }
    })
}

/**
 * Training and validation loss against step on a log axis (robot.md e): one line each, the median
 * over seeds, with the range across seeds as a band. Hover (or focus and arrow keys) reads both at a
 * step; the same numbers are in the table under the chart.
 */
export function LossChart({ rows, bestStep }: { rows: TrainMetricRow[]; bestStep?: number | null }) {
  const [ref, width] = useWidth()
  const train = useMemo(() => bySeedBand(rows, 'loss'), [rows])
  const val = useMemo(() => bySeedBand(rows, 'val_loss'), [rows])
  const [hover, setHover] = useState<number | null>(null)
  if (train.length === 0) return null
  const all = [...train, ...val]
  const steps = train.map((d) => d.step)
  const x = linear([0, Math.max(...steps)], [M.left, width - M.right], 5)
  const y = log10([Math.min(...all.map((d) => d.min)) * 0.9, Math.max(...all.map((d) => d.max)) * 1.1], [H - M.bottom, M.top])
  const line = (ds: typeof train) => ds.map((d, i) => `${i ? 'L' : 'M'}${x(d.step).toFixed(1)},${y(d.mid).toFixed(1)}`).join('')
  const band = (ds: typeof train) =>
    ds.length ? `M${ds.map((d) => `${x(d.step).toFixed(1)},${y(d.max).toFixed(1)}`).join('L')}L${[...ds].reverse().map((d) => `${x(d.step).toFixed(1)},${y(d.min).toFixed(1)}`).join('L')}Z` : ''
  const nearest = (px: number) => steps.reduce((best, s) => (Math.abs(x(s) - px) < Math.abs(x(best) - px) ? s : best), steps[0])
  const at = hover != null ? { t: train.find((d) => d.step === hover), v: val.find((d) => d.step === hover) } : null
  const seeds = train[0]?.n ?? 1

  return (
    <figure className="flex flex-col gap-vesper-2" data-testid="loss-chart">
      <div className="flex flex-wrap items-baseline justify-between gap-vesper-2">
        <Typography as="figcaption" variant="label-sm" className="text-vesper-text-primary">
          Loss by step <span className="text-vesper-text-tertiary">({seeds === 1 ? 'log scale; one seed' : `log scale; median of ${seeds} seeds, band = their range`})</span>
        </Typography>
        <Legend
          items={[
            { label: 'Training loss', color: 'var(--tt-robotics-chart-1)', kind: 'line' },
            { label: 'Validation loss', color: 'var(--tt-robotics-chart-2)', kind: 'line' },
          ]}
        />
      </div>
      <div ref={ref} className="relative">
        <svg
          width={width}
          height={H}
          role="img"
          aria-label={`Loss by step: training ${fmtTick(train[0].mid)} at step ${train[0].step} to ${fmtTick(train[train.length - 1].mid)} at step ${train[train.length - 1].step}${val.length ? `; validation ends at ${fmtTick(val[val.length - 1].mid)}` : ''}. The table below has every value.`}
          tabIndex={0}
          className="overflow-visible rounded-vesper-1 outline-none focus-visible:shadow-vesper-focus-ring"
          onPointerMove={(e) => {
            const r = e.currentTarget.getBoundingClientRect()
            setHover(nearest(e.clientX - r.left))
          }}
          onPointerLeave={() => setHover(null)}
          onBlur={() => setHover(null)}
          onKeyDown={(e) => {
            if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return
            e.preventDefault()
            const i = hover == null ? steps.length - 1 : steps.indexOf(hover) + (e.key === 'ArrowRight' ? 1 : -1)
            setHover(steps[Math.max(0, Math.min(steps.length - 1, i))])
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
          <path d={band(train)} fill="var(--tt-robotics-chart-1)" opacity={0.12} />
          <path d={band(val)} fill="var(--tt-robotics-chart-2)" opacity={0.12} />
          <path d={line(train)} fill="none" stroke="var(--tt-robotics-chart-1)" strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
          <path d={line(val)} fill="none" stroke="var(--tt-robotics-chart-2)" strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
          {bestStep != null && (
            <g>
              <line x1={x(bestStep)} x2={x(bestStep)} y1={M.top} y2={H - M.bottom} stroke="var(--vesper-color-border-primary)" strokeWidth={1} />
              {/* the label sits on the side of the line with room (the kept step is often the last) */}
              <text x={x(bestStep) > width - M.right - 52 ? x(bestStep) - 4 : x(bestStep) + 4} y={M.top + 10} textAnchor={x(bestStep) > width - M.right - 52 ? 'end' : 'start'} style={axisText}>
                chosen
              </text>
            </g>
          )}
          {hover != null && <line x1={x(hover)} x2={x(hover)} y1={M.top} y2={H - M.bottom} stroke="var(--vesper-color-border-strong)" strokeWidth={1} opacity={0.5} />}
        </svg>
        {hover != null && at && (
          <Tip x={x(hover)} y={M.top} width={width}>
            <Typography as="div" variant="label-xs-mono" className="text-vesper-text-tertiary">
              step {hover.toLocaleString()}
            </Typography>
            {at.t && (
              <div className="flex items-center gap-vesper-2">
                <span className="h-0.5 w-3 rounded-full" style={{ background: 'var(--tt-robotics-chart-1)' }} />
                <Typography as="span" variant="label-sm-mono" className="text-vesper-text-primary tabular-nums">
                  {fmtTick(at.t.mid)}
                </Typography>
                <Typography as="span" variant="label-xs" className="text-vesper-text-secondary">
                  training
                </Typography>
              </div>
            )}
            {at.v && (
              <div className="flex items-center gap-vesper-2">
                <span className="h-0.5 w-3 rounded-full" style={{ background: 'var(--tt-robotics-chart-2)' }} />
                <Typography as="span" variant="label-sm-mono" className="text-vesper-text-primary tabular-nums">
                  {fmtTick(at.v.mid)}
                </Typography>
                <Typography as="span" variant="label-xs" className="text-vesper-text-secondary">
                  validation
                </Typography>
              </div>
            )}
          </Tip>
        )}
      </div>
    </figure>
  )
}

interface SimPoint {
  seed: number
  step: number
  r: Rate
}

/**
 * Simulated validation at each checkpoint (robot.md e): success on the `val` episodes as a dot with
 * its Wilson 95% interval as a whisker, one per seed (offset a little so they do not overlap), and
 * the checkpoint that was kept ringed and labelled.
 */
export function SimValChart({ rows, best, wilson }: { rows: TrainMetricRow[]; best?: { seed: number; step: number } | null; wilson: (k: number, n: number) => [number, number] }) {
  const [ref, width] = useWidth()
  const [hover, setHover] = useState<SimPoint | null>(null)
  const points: SimPoint[] = rows
    .filter((r) => r.sim_val_k != null && r.sim_val_n)
    .map((r) => ({ seed: r.seed, step: r.step, r: { k: r.sim_val_k!, n: r.sim_val_n!, rate: r.sim_val_k! / r.sim_val_n!, ci: wilson(r.sim_val_k!, r.sim_val_n!) } }))
  if (points.length === 0) return null
  const seeds = [...new Set(points.map((p) => p.seed))].sort()
  const maxStep = Math.max(...points.map((p) => p.step))
  const x = linear([0, maxStep], [M.left, width - M.right], 5)
  const y = linear([0, 1], [H - M.bottom, M.top], 5)
  const off = (seed: number) => (seeds.indexOf(seed) - (seeds.length - 1) / 2) * 7
  const isBest = (p: SimPoint) => best != null && p.seed === best.seed && p.step === best.step
  const bp = points.find(isBest)

  return (
    <figure className="flex flex-col gap-vesper-2" data-testid="simval-chart">
      <div className="flex flex-wrap items-baseline justify-between gap-vesper-2">
        <Typography as="figcaption" variant="label-sm" className="text-vesper-text-primary">
          Simulated validation by checkpoint <span className="text-vesper-text-tertiary">(success on held-out val episodes, 95% interval; {seeds.length} {seeds.length === 1 ? 'seed' : 'seeds'})</span>
        </Typography>
        <Legend items={[{ label: 'Success, each seed', color: 'var(--tt-robotics-chart-1)', kind: 'dot' }]} />
      </div>
      <div ref={ref} className="relative">
        <svg width={width} height={H} role="img" aria-label={`Simulated validation: ${points.length} checkpoints${bp ? `; the kept one is seed ${bp.seed} at step ${bp.step}, ${bp.r.k} of ${bp.r.n}` : ''}. The table below has every value.`} className="overflow-visible">
          {y.ticks.map((t) => (
            <g key={t}>
              <line x1={M.left} x2={width - M.right} y1={y(t)} y2={y(t)} stroke="var(--vesper-color-border-tertiary)" strokeWidth={1} />
              <text x={M.left - 8} y={y(t)} dy="0.32em" textAnchor="end" style={axisText}>
                {pct(t)}
              </text>
            </g>
          ))}
          {x.ticks.map((t) => (
            <text key={t} x={x(t)} y={H - 8} textAnchor="middle" style={axisText}>
              {fmtTick(t)}
            </text>
          ))}
          {points.map((p) => {
            const cx = x(p.step) + off(p.seed)
            return (
              <g key={`${p.seed}-${p.step}`}>
                <line x1={cx} x2={cx} y1={y(p.r.ci[0])} y2={y(p.r.ci[1])} stroke="var(--tt-robotics-chart-1)" strokeWidth={2} strokeLinecap="round" opacity={0.45} />
                <circle cx={cx} cy={y(p.r.rate)} r={isBest(p) ? 6 : 4} fill="var(--tt-robotics-chart-1)" stroke="var(--vesper-color-background-secondary)" strokeWidth={2} />
                {isBest(p) && <circle cx={cx} cy={y(p.r.rate)} r={9} fill="none" stroke="var(--vesper-color-border-strong)" strokeWidth={1.5} />}
                {/* the hit area is larger than the mark */}
                <circle
                  cx={cx}
                  cy={y(p.r.rate)}
                  r={12}
                  fill="transparent"
                  tabIndex={0}
                  role="img"
                  aria-label={`seed ${p.seed}, step ${p.step.toLocaleString()}: ${p.r.k} of ${p.r.n}`}
                  onPointerEnter={() => setHover(p)}
                  onPointerLeave={() => setHover(null)}
                  onFocus={() => setHover(p)}
                  onBlur={() => setHover(null)}
                  className="outline-none"
                />
              </g>
            )
          })}
          {bp &&
            (() => {
              // beside the kept point, on whichever side has room
              const cx = x(bp.step) + off(bp.seed)
              const right = cx + 200 < width
              return (
                <text x={right ? cx + 14 : cx - 14} y={Math.min(Math.max(y(bp.r.rate) + 22, M.top + 8), H - M.bottom - 6)} textAnchor={right ? 'start' : 'end'} style={{ ...axisText, fill: 'var(--vesper-color-text-secondary)' }}>
                  kept: seed {bp.seed}, step {bp.step.toLocaleString()}
                </text>
              )
            })()}
        </svg>
        {hover && (
          <Tip x={x(hover.step) + off(hover.seed)} y={y(hover.r.rate)} width={width}>
            <Typography as="div" variant="label-sm-mono" className="text-vesper-text-primary tabular-nums">
              {hover.r.k}/{hover.r.n} · {pct(hover.r.rate)}
            </Typography>
            <Typography as="div" variant="label-xs-mono" className="text-vesper-text-tertiary">
              95% CI {pct(hover.r.ci[0], 1)}–{pct(hover.r.ci[1], 1)}
            </Typography>
            <Typography as="div" variant="label-xs" className="text-vesper-text-secondary">
              seed {hover.seed} · step {hover.step.toLocaleString()}
            </Typography>
          </Tip>
        )}
      </div>
    </figure>
  )
}
