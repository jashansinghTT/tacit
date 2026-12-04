// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { StatusIndicator, type StatusIndicatorState } from '@tenstorrent/vesper/status-indicator'
import { cn } from '@/lib/cn'

/** A pipeline step's state: CONTRACT 2's `status`, plus `waiting` (an earlier step is missing). */
export type StepStatus = 'waiting' | 'idle' | 'queued' | 'running' | 'done' | 'failed' | 'cancelled' | 'skipped'

const MAP: Record<StepStatus, { state: StatusIndicatorState; label: string; animated?: boolean }> = {
  waiting: { state: 'cancelled', label: 'Waiting' },
  idle: { state: 'cancelled', label: 'Not run' },
  queued: { state: 'queued', label: 'Queued', animated: true },
  running: { state: 'progress', label: 'Running', animated: true },
  done: { state: 'ready', label: 'Done' },
  failed: { state: 'error', label: 'Failed' },
  cancelled: { state: 'cancelled', label: 'Cancelled' },
  skipped: { state: 'cancelled', label: 'Skipped' },
}

export function statusLabel(status: StepStatus) {
  return MAP[status].label
}

/** Status labels in mono uppercase, like TT Studio's MONO_STATUS. */
export const MONO_STATUS =
  '[&_.vesper-status-indicator-label]:font-vesper-mono [&_.vesper-status-indicator-label]:text-xs [&_.vesper-status-indicator-label]:uppercase [&_.vesper-status-indicator-label]:text-vesper-text-secondary'

/** One vocabulary for jobs, steps, models and devices (design brief 7.6). */
export function StepStatusIndicator({ status, label, className }: { status: StepStatus; label?: string; className?: string }) {
  const m = MAP[status]
  return <StatusIndicator as="span" state={m.state} animated={m.animated} label={label ?? m.label} className={cn('shrink-0', MONO_STATUS, className)} data-status={status} />
}

/** Container borders by state (brief 7.4); step panels use border-secondary when idle or done. */
export function stepBorder(status: StepStatus): string {
  switch (status) {
    case 'running':
      return 'border-vesper-border-warning-subtle'
    case 'queued':
      return 'border-vesper-border-accent-subtle'
    case 'failed':
      return 'border-vesper-border-error-subtle'
    default:
      return 'border-vesper-border-secondary'
  }
}
