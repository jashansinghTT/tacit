// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { Spinner } from '@tenstorrent/vesper/icons'
import { Typography } from '@tenstorrent/vesper/typography'
import { formatDuration } from '@/lib/duration'
import { cn } from '@/lib/cn'

export type ChecklistState = 'pending' | 'active' | 'done' | 'failed' | 'skipped'

export interface ChecklistRow {
  key: string
  label: string
  state: ChecklistState
  /** Models and where they run, a counter, or what was found: "HaMeR · Gaze-LLE on chip 0". */
  detail?: string | null
  /** A skip is a decision, so it says why (tt-cli). */
  skipReason?: string | null
  ms?: number | null
}

const GLYPH: Record<ChecklistState, { glyph: string; className: string; sr: string }> = {
  done: { glyph: '✓', className: 'text-vesper-icon-success', sr: 'done' },
  active: { glyph: '◉', className: 'text-vesper-icon-accent', sr: 'in progress' },
  pending: { glyph: '○', className: 'text-vesper-icon-tertiary', sr: 'pending' },
  failed: { glyph: '✗', className: 'text-vesper-icon-error', sr: 'failed' },
  skipped: { glyph: '○', className: 'text-vesper-icon-tertiary', sr: 'skipped' },
}

/** tt-cli's checklist: one row per stage with its glyph, a detail, and a duration past 0.8 s. */
export function Checklist({ rows, className }: { rows: ChecklistRow[]; className?: string }) {
  if (rows.length === 0) return null
  return (
    <ol className={cn('flex flex-col', className)} data-testid="checklist">
      {rows.map((r) => {
        const g = GLYPH[r.state]
        const took = formatDuration(r.ms)
        return (
          <li key={r.key} data-state={r.state} className="grid grid-cols-[1.25rem_minmax(0,1fr)_auto] items-baseline gap-x-vesper-2 py-vesper-1">
            <span aria-hidden className={cn('font-vesper-mono', g.className)}>
              {r.state === 'active' ? (
                <>
                  <Spinner className="inline h-3.5 w-3.5 animate-spin align-[-2px] motion-reduce:hidden" />
                  <span className="hidden motion-reduce:inline">◉</span>
                </>
              ) : (
                g.glyph
              )}
            </span>
            <span className="min-w-0">
              <Typography as="span" variant="label-sm" className={r.state === 'pending' || r.state === 'skipped' ? 'text-vesper-text-secondary' : 'text-vesper-text-primary'}>
                {r.label}
              </Typography>
              {(r.state === 'skipped' ? r.skipReason && `skipped: ${r.skipReason}` : r.detail) && (
                <Typography as="span" variant="copy-xs-mono" className="text-vesper-text-tertiary">
                  {'  '}
                  {r.state === 'skipped' ? `skipped: ${r.skipReason}` : r.detail}
                </Typography>
              )}
              <span className="sr-only"> {g.sr}</span>
            </span>
            <Typography as="span" variant="label-xs-mono" className="text-vesper-text-tertiary tabular-nums">
              {took ?? ''}
            </Typography>
          </li>
        )
      })}
    </ol>
  )
}
