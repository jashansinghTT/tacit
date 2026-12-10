// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useCallback, useState } from 'react'
import { ApiError } from '@/lib/api/client'
import type { JobV2 } from '@/lib/api/types'
import { notInThisBuild } from '@/lib/robotics'

/** What starting an action ran into: a refusal to show, or "this build cannot do it yet" with the command that can. */
export type StartProblem = { kind: 'error'; message: string; next: string | null } | { kind: 'missing'; command: string | null }

/**
 * One action of a running model's tab (check, bench, sim): start it, follow its job (JobView does), and keep the
 * finished job, whose `result` is the command's `--json` output. A job that failed may still carry a result (check
 * exits 1 when a field is wrong and says which).
 */
export function useActionJob<R>() {
  const [jobId, setJobId] = useState<string | null>(null)
  const [finished, setFinished] = useState<JobV2 | null>(null)
  const [problem, setProblem] = useState<StartProblem | null>(null)
  const [starting, setStarting] = useState(false)

  const start = useCallback(async (call: () => Promise<{ job: JobV2 }>) => {
    setProblem(null)
    setFinished(null)
    setJobId(null)
    setStarting(true)
    try {
      const { job } = await call()
      setJobId(job.id)
    } catch (e) {
      const detail = e instanceof ApiError ? e.detail : {}
      const str = (k: string) => (typeof detail[k] === 'string' ? (detail[k] as string) : null)
      // 501: this build has the endpoint but not the runner behind it (policy's API without core's jobs.run_command)
      if (notInThisBuild(e) || (e instanceof ApiError && e.status === 501)) setProblem({ kind: 'missing', command: str('command') ?? str('next_step') })
      else setProblem({ kind: 'error', message: e instanceof Error ? e.message : String(e), next: str('next_step') })
    } finally {
      setStarting(false)
    }
  }, [])

  const onFinished = useCallback((job: JobV2) => setFinished(job), [])
  const result = (finished?.result as R | null | undefined) ?? null
  const running = jobId !== null && finished === null
  return { jobId, finished, result, problem, starting, running, start, onFinished }
}
