// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useEffect, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { v2, jobSocket, type JobFilter } from '@/lib/api/v2'
import { FINAL_JOB_STATUSES, type JobFailure, type JobStatusV2, type JobV2, type LogLine, type PipelineStep, type StepRun } from '@/lib/api/types'
import { mergeLines } from '@/lib/log'

export const qk2 = {
  jobs: (f: JobFilter = {}) => ['v2', 'jobs', f] as const,
  pipeline: ['v2', 'pipeline'] as const,
  skillPipeline: (id: string) => ['v2', 'pipeline', id] as const,
  robot: (id: string) => ['v2', 'robot', id] as const,
}

export const isFinal = (s: JobStatusV2 | string | undefined | null) => FINAL_JOB_STATUSES.includes(s as JobStatusV2)
const anyActive = (steps: { status: string }[] | undefined) => (steps ?? []).some((s) => s.status === 'running' || s.status === 'queued' || s.status === 'cancelling')

/** Jobs, newest first. Polls faster while one runs (Runs page, sidebar dots). */
export function useJobs(filter: JobFilter = {}, { enabled = true }: { enabled?: boolean } = {}) {
  return useQuery({
    queryKey: qk2.jobs(filter),
    queryFn: () => v2.jobs(filter),
    enabled,
    refetchInterval: (q) => (anyActive(q.state.data) ? 2000 : 10_000),
    staleTime: 1000,
  })
}

/** The box's steps: setup, then one serve step per model group. */
export function usePipeline() {
  return useQuery({ queryKey: qk2.pipeline, queryFn: v2.pipeline, refetchInterval: (q) => (anyActive(q.state.data) ? 2000 : 5000), staleTime: 1000 })
}

/** One skill's steps, video to deployed policy. Polls while a step is queued or running. */
export function useSkillPipeline(skillId: string | undefined) {
  return useQuery({
    queryKey: qk2.skillPipeline(skillId ?? ''),
    queryFn: () => v2.skillPipeline(skillId!),
    enabled: Boolean(skillId),
    refetchInterval: (q) => (anyActive(q.state.data) ? 1500 : 15_000),
    staleTime: 1000,
  })
}

export interface StageProgress {
  done: number
  total: number
  unit: string
}

export interface JobFeed {
  job: JobV2 | null
  /** Every line so far, in order (the newest LOG_MAX_LINES). */
  lines: LogLine[]
  /** Counted progress per stage, from `progress` events. */
  progress: Record<string, StageProgress>
  /** The socket is open and the job is not finished. */
  live: boolean
  /** The job failed while this page watched it: announce the failure card. */
  failedWhileWatching: boolean
}

const EMPTY: JobFeed = { job: null, lines: [], progress: {}, live: false, failedWhileWatching: false }

/**
 * Follows one job (CONTRACT 2): the whole log so far from `GET /api/jobs/{id}/log`, then the socket's
 * snapshots and typed events (`log`, `step`, `progress`, `error`; a message without `type` is a
 * snapshot). If the socket drops before the job ends, it polls the job and its log every second.
 * `watched`: the page started this job, so its failure is news even if it never saw it running.
 */
export function useJobFeed(jobId: string | null | undefined, watched = false): JobFeed {
  const [feed, setFeed] = useState<JobFeed>(EMPTY)
  const lastN = useRef(0)
  // a job this page started counts as watched from the start, so a failure that lands before the first
  // snapshot (a Retry that fails at once) is still announced
  const watchedRef = useRef(watched)
  watchedRef.current = watched

  useEffect(() => {
    setFeed(EMPTY)
    lastN.current = 0
    if (!jobId) return
    let stopped = false
    let finished = false
    let poll: ReturnType<typeof setInterval> | null = null

    const addLines = (incoming: LogLine[]) => {
      if (stopped || incoming.length === 0) return
      lastN.current = Math.max(lastN.current, incoming[incoming.length - 1].n)
      setFeed((f) => ({ ...f, lines: mergeLines(f.lines, incoming) }))
    }
    const acceptJob = (j: JobV2) => {
      if (stopped) return
      setFeed((f) => {
        const wasActive = f.job ? !isFinal(f.job.status) : watchedRef.current
        return {
          ...f,
          job: j,
          live: f.live && !isFinal(j.status),
          failedWhileWatching: f.failedWhileWatching || (wasActive && j.status === 'failed'),
        }
      })
      if (j.log_tail?.length) addLines(j.log_tail)
      if (isFinal(j.status)) {
        finished = true
        if (poll) clearInterval(poll)
      }
    }
    const fetchLog = async () => {
      // the whole log so far, a page at a time
      for (let i = 0; i < 50 && !stopped; i++) {
        const page = await v2.jobLog(jobId, lastN.current).catch(() => null)
        if (!page) return
        addLines(page.lines)
        if (page.lines.length < 1000) return
      }
    }
    const startPolling = () => {
      if (poll || finished || stopped) return
      const tick = async () => {
        const j = await v2.job(jobId).catch(() => null)
        if (j) acceptJob(j)
        await fetchLog()
      }
      void tick()
      poll = setInterval(tick, 1000)
    }

    void v2.job(jobId).then(acceptJob).catch(() => undefined)
    void fetchLog()

    const sock = jobSocket(jobId)
    sock.onState((s) => {
      if (stopped) return
      if (s === 'open') setFeed((f) => ({ ...f, live: !f.job || !isFinal(f.job.status) }))
      if (s === 'error' || s === 'closed') {
        setFeed((f) => ({ ...f, live: false }))
        if (!finished) startPolling()
      }
    })
    sock.onMessage((msg) => {
      if (stopped) return
      if (!('type' in msg)) {
        acceptJob(msg as JobV2)
        return
      }
      switch (msg.type) {
        case 'log': {
          const { type: _t, ...line } = msg
          addLines([line])
          break
        }
        case 'progress':
          setFeed((f) => ({ ...f, progress: { ...f.progress, [msg.key]: { done: msg.done, total: msg.total, unit: msg.unit } } }))
          break
        case 'error': {
          const { type: _t, ...card } = msg
          setFeed((f) => ({ ...f, failedWhileWatching: true, job: f.job ? { ...f.job, status: 'failed', error: card as JobFailure } : f.job }))
          // the event carries the card only; the job's snapshot also has what the failed command printed as its result
          void v2.job(jobId).then(acceptJob).catch(() => undefined)
          break
        }
        default:
          // `step` events: the next snapshot carries the stage change
          break
      }
    })
    return () => {
      stopped = true
      sock.close()
      if (poll) clearInterval(poll)
    }
  }, [jobId])

  return feed
}

/**
 * The command a step would run with edited params, from `POST /api/pipeline/preview` (DECISIONS 25),
 * debounced. `null` while the params are the step's defaults (show the step's own command).
 */
export function useCommandPreview(skillId: string | null, key: string, params: Record<string, unknown> | null, delayMs = 300) {
  const [debounced, setDebounced] = useState(params)
  const json = params ? JSON.stringify(params) : null
  useEffect(() => {
    const t = setTimeout(() => setDebounced(json ? (JSON.parse(json) as Record<string, unknown>) : null), delayMs)
    return () => clearTimeout(t)
  }, [json, delayMs])
  const q = useQuery({
    queryKey: ['v2', 'preview', skillId, key, debounced],
    queryFn: () => v2.preview({ skill_id: skillId, key, params: debounced! }),
    enabled: debounced !== null,
    staleTime: Infinity,
    retry: false,
  })
  const settled = json === (debounced ? JSON.stringify(debounced) : null)
  const data = params && settled ? q.data : undefined
  return {
    command: data?.command ?? null,
    note: data?.note ?? null,
    unrendered: data?.unrendered ?? [],
    missing: data?.missing ?? [],
    pending: params !== null && (!settled || q.isFetching),
    error: q.error,
  }
}

/** Runs a pipeline step and refreshes everything that shows it. */
export function useRunStep() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ run, params }: { run: StepRun; params: Record<string, unknown>; step?: PipelineStep }) => v2.runStep(run, params),
    onSettled: () => {
      void qc.invalidateQueries({ queryKey: ['v2', 'pipeline'] })
      void qc.invalidateQueries({ queryKey: ['v2', 'jobs'] })
    },
  })
}

export function useCancelJob() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (jobId: string) => v2.cancelJob(jobId),
    onSettled: () => {
      void qc.invalidateQueries({ queryKey: ['v2', 'pipeline'] })
      void qc.invalidateQueries({ queryKey: ['v2', 'jobs'] })
    },
  })
}

/** What a job view last reported as finished: the job, and whether its result was still empty then. */
export type Reported = { id: string; empty: boolean } | null

const emptyResult = (r: unknown) => r == null || (typeof r === 'object' && Object.keys(r as object).length === 0)

/**
 * Whether a job view reports `job` as finished now: once when it ends, and once more if its result arrives after
 * that (a failure event lands before the job's snapshot, whose result is what the failed command printed). Returns
 * what to remember, or null for nothing to report.
 */
export function reportFinish(prev: Reported, job: Pick<JobV2, 'id' | 'status' | 'result'>): Reported {
  if (!isFinal(job.status)) return null
  const empty = emptyResult(job.result)
  if (prev?.id !== job.id || (prev.empty && !empty)) return { id: job.id, empty }
  return null
}
