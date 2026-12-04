// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { cn } from '@/lib/cn'

export type DotState = 'done' | 'running' | 'failed' | 'idle'

/**
 * A skill's pipeline at a glance: one short segment per step (TT Studio's onboarding dots), with
 * the whole state in the accessible name, e.g. "Pipeline: 4 of 6 done, Evaluate failed".
 */
export function PipelineDots({ steps, className }: { steps: { title: string; state: DotState }[]; className?: string }) {
  const done = steps.filter((s) => s.state === 'done').length
  const failed = steps.filter((s) => s.state === 'failed').map((s) => `${s.title} failed`)
  const running = steps.filter((s) => s.state === 'running').map((s) => `${s.title} running`)
  const label = [`Pipeline: ${done} of ${steps.length} done`, ...running, ...failed].join(', ')
  return (
    <span role="img" aria-label={label} className={cn('inline-flex items-center gap-vesper-1', className)} data-testid="pipeline-dots">
      {steps.map((s) => (
        <span
          key={s.title}
          className={cn(
            'h-1.5 w-5 rounded-full',
            s.state === 'done' && 'bg-vesper-icon-success',
            s.state === 'running' && 'animate-pulse bg-vesper-background-warning-base',
            s.state === 'failed' && 'bg-vesper-background-error-base',
            s.state === 'idle' && 'bg-vesper-alpha-stone-300',
          )}
        />
      ))}
    </span>
  )
}
