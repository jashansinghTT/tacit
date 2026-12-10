// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useEffect, useRef } from 'react'
import { StatusIndicator, type StatusIndicatorState } from '@tenstorrent/vesper/status-indicator'
import type { JobStatusV2, JobV2 } from '@/lib/api/types'
import { reportFinish, useJobFeed, type Reported } from '@/lib/jobs'
import { CommandBlock } from '@/components/ui/CommandBlock'
import { Checklist } from '@/components/step/Checklist'
import { FailureCard } from '@/components/step/FailureCard'
import { LogViewer } from '@/components/step/LogViewer'
import { asFailure, checklistOf } from '@/components/step/PipelineStepPanel'
import { MONO_STATUS } from '@/components/step/status'

const STATE: Record<JobStatusV2, { state: StatusIndicatorState; label: string; animated?: boolean }> = {
  queued: { state: 'queued', label: 'Queued', animated: true },
  running: { state: 'progress', label: 'Running', animated: true },
  cancelling: { state: 'progress', label: 'Cancelling', animated: true },
  done: { state: 'ready', label: 'Done' },
  failed: { state: 'error', label: 'Failed' },
  cancelled: { state: 'cancelled', label: 'Cancelled' },
}


/** What a command's answer means when its non-zero exit is an answer, not a breakdown ("does not fit"). */
export type Verdict = { state: StatusIndicatorState; label: string; animated?: boolean }

/**
 * One robotics action as it runs (v3 D11): the exact `tt robotics …` command, its checklist, its live log
 * and, if it fails, the failure card. `onFinished` fires once when the job ends. `verdict`, for a failed job whose
 * result says why (a dataset that does not fit), replaces "Failed" and the card: the page shows that result instead.
 */
export function JobView({ jobId, title, onFinished, onRetry, verdict }: { jobId: string; title: string; onFinished?: (job: JobV2) => void; onRetry?: () => void; verdict?: Verdict | null }) {
  const feed = useJobFeed(jobId, true)
  const job = feed.job
  const fired = useRef<Reported>(null)
  useEffect(() => {
    if (!job) return
    const next = reportFinish(fired.current, job)
    if (next) {
      fired.current = next
      onFinished?.(job)
    }
  }, [job, onFinished])
  const answered = job?.status === 'failed' && verdict ? verdict : null
  const failure = job?.status === 'failed' && !answered ? asFailure(job.error) : null
  const s = answered ?? (job ? STATE[job.status] : STATE.queued)
  return (
    <div className="flex flex-col gap-vesper-4" data-testid="job-view" data-status={job?.status ?? 'queued'}>
      {job?.cli && <CommandBlock command={job.cli} label="Command" note="What this runs. The same command works in a terminal on the box." />}
      <StatusIndicator as="span" state={s.state} animated={s.animated} label={s.label} className={MONO_STATUS} data-testid="job-status" />
      {job && <Checklist rows={checklistOf(job, feed.progress)} />}
      {failure && <FailureCard failure={failure} live={feed.failedWhileWatching} onRetry={onRetry} />}
      <LogViewer lines={feed.lines} label={`${title} log`} focusLine={failure?.log_line} emptyState="Waiting for the first line…" />

    </div>
  )
}
