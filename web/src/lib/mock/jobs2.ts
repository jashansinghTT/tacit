// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

// Mock mode: v2 jobs (CONTRACT 2). A job is a plan of stages on a timeline; its snapshot, its log
// and its socket events are all computed from the time elapsed, so polling, `GET /log` and the
// socket always agree. Faults mirror the backend's failure cards; cancel goes through `cancelling`.
import type { JobEvent, JobFailure, JobStageV2, JobStatusV2, JobV2, LogLine } from '../api/types'
import { logsCommand, type Rendered } from './commands'

export interface StagePlan {
  name: string
  label: string
  secs: number
  /** What the stage found, shown when it is done (and in its done line). */
  detail?: string
  models?: string[]
  /** The command that runs this stage alone. */
  cli?: string | null
  /** A counted stage: progress lines and `progress` events. */
  count?: { total: number; unit: string }
  /** A stage the job skips (secs 0), with the reason. */
  skip?: string
}

export interface ReplayLine {
  at: number
  level: string
  text: string
}

export interface JobSpec {
  kind: string
  skillId: string | null
  plan: StagePlan[]
  cli: Rendered | null
  /** Seconds spent queued before the first stage (one CPU-heavy job at a time). */
  queuedSecs?: number
  /** A captured log to replay instead of generated lines (seconds from the first stage). */
  replay?: ReplayLine[]
  /** Fail in this stage, this far into it, with this card (and these log lines before it). */
  fail?: { stage: string; atFrac?: number; card: Omit<JobFailure, 'consequence' | 'actions'> & Partial<Pick<JobFailure, 'consequence' | 'actions'>>; lines?: { level: string; text: string }[] }
  /** A v1-style failure (a restart cut it short): a plain string error, as old jobs had. */
  legacyFailAt?: string
  result?: (elapsedInStages: number, done: boolean) => Record<string, unknown> | null
  onDone?: () => void
  onFail?: () => void
  onCancel?: () => void
  /** History: the job started this many seconds ago. */
  ageSecs?: number
}

interface MockJob {
  id: string
  spec: JobSpec
  createdMs: number
  startPerf: number
  cancelAt: number | null
  fired: boolean
}

const jobs = new Map<string, MockJob>()
const order: string[] = []

const rid = (p: string) => `${p}_${Math.random().toString(36).slice(2, 10)}`
const iso = (ms: number) => new Date(ms).toISOString().replace(/\.\d{3}Z$/, 'Z')

function fmtSecs(s: number) {
  if (s < 60) return `${s.toFixed(1)}s`
  return `${Math.floor(s / 60)}m ${String(Math.round(s % 60)).padStart(2, '0')}s`
}

/** The kinds the fault switch fails, like TT_ROBOTICS_FAULT (mock: localStorage `tt-robotics.mock.fault`). */
function faultKinds(): Set<string> {
  try {
    return new Set((localStorage.getItem('tt-robotics.mock.fault') ?? '').split(',').map((s) => s.trim()).filter(Boolean))
  } catch {
    return new Set()
  }
}

export function startJob2(spec: JobSpec): string {
  const id = rid('job')
  // the fault switch fails new jobs only; seeded history stays as it was
  if (!spec.fail && !spec.ageSecs && faultKinds().has(spec.kind) && spec.plan.length) {
    spec = {
      ...spec,
      fail: {
        stage: spec.plan[0].name,
        atFrac: 0.05,
        card: {
          cause: 'injected fault (TT_ROBOTICS_FAULT)',
          detail: `TT_ROBOTICS_FAULT=${[...faultKinds()].sort().join(',')} was set when the app started: ${spec.kind} jobs fail at their first stage`,
          evidence: `InjectedFault: TT_ROBOTICS_FAULT=${[...faultKinds()].sort().join(',')} was set when the app started (jobs.py:175 in _maybe_fault)`,
          actions: [{ label: 'Restart the app without TT_ROBOTICS_FAULT', kind: 'command', command: 'unset TT_ROBOTICS_FAULT' }],
        },
      },
    }
  }
  const age = spec.ageSecs ?? 0
  jobs.set(id, { id, spec, createdMs: Date.now() - age * 1000, startPerf: performance.now() - age * 1000, cancelAt: null, fired: false })
  order.unshift(id)
  return id
}

export function hasJob2(id: string) {
  return jobs.has(id)
}

const elapsed = (j: MockJob) => (performance.now() - j.startPerf) / 1000

interface Computed {
  status: JobStatusV2
  stage: string | null
  stages: JobStageV2[]
  progress: number
  lines: LogLine[]
  error: JobFailure | string | null
  counts: Record<string, { done: number; total: number; unit: string }>
  finishedAt: number | null
}

function compute(j: MockJob, now = elapsed(j)): Computed {
  const { spec } = j
  const q = spec.queuedSecs ?? 0
  const total = spec.plan.reduce((s, p) => s + p.secs, 0)
  const failPoint = (() => {
    if (!spec.fail) return null
    let acc = 0
    for (const p of spec.plan) {
      if (p.name === spec.fail.stage) return acc + p.secs * (spec.fail.atFrac ?? 0.5)
      acc += p.secs
    }
    return null
  })()
  const legacyFail = (() => {
    if (!spec.legacyFailAt) return null
    let acc = 0
    for (const p of spec.plan) {
      if (p.name === spec.legacyFailAt) return acc + 0.01
      acc += p.secs
    }
    return null
  })()
  // where the timeline stops: cancel, failure or the end
  const cancelIn = j.cancelAt != null ? j.cancelAt - q : null
  let el = Math.max(0, now - q)
  let status: JobStatusV2 = now < q ? 'queued' : 'running'
  let stopAt: number | null = null
  if (cancelIn != null && (failPoint == null || cancelIn < failPoint) && cancelIn < total) {
    stopAt = Math.max(0, cancelIn)
    if (el >= stopAt) status = now - (j.cancelAt ?? 0) < 0.6 ? 'cancelling' : 'cancelled'
  }
  const failAt = failPoint ?? legacyFail
  if (stopAt == null && failAt != null && el >= failAt) {
    stopAt = failAt
    status = 'failed'
  }
  if (stopAt != null) el = Math.min(el, stopAt)
  if (status === 'running' && el >= total) {
    el = total
    status = 'done'
  }
  if (now < q) el = 0

  const lines: LogLine[] = []
  const t0 = j.createdMs / 1000 + q
  const push = (at: number, level: string, text: string) => lines.push({ n: lines.length + 1, t: Math.round((t0 + at) * 1000) / 1000, level, text })
  const stages: JobStageV2[] = []
  const counts: Computed['counts'] = {}
  let stage: string | null = null
  let acc = 0
  const started = now >= q
  for (const p of spec.plan) {
    const s0 = acc
    const s1 = acc + p.secs
    acc = s1
    const base: JobStageV2 = { name: p.name, label: p.label, status: 'pending', cli: p.cli ?? null, models: p.models }
    if (p.skip != null) {
      stages.push({ ...base, status: 'skipped', detail: p.skip })
      continue
    }
    if (!started || el < s0 || (el === s0 && status !== 'running' && status !== 'done')) {
      stages.push(base)
      continue
    }
    const ended = el >= s1 && !(stopAt != null && stopAt < s1)
    if (!spec.replay) push(s0, 'info', `▸ ${p.label}${p.models?.length ? ` (${p.models.join(', ')})` : ''}`)
    const frac = Math.min(1, (el - s0) / Math.max(p.secs, 1e-6))
    if (p.count) {
      const shown = Math.floor(frac * p.count.total)
      counts[p.name] = { done: ended ? p.count.total : shown, total: p.count.total, unit: p.count.unit }
      if (!spec.replay) for (let k = 1; k <= 5; k++) if (frac >= k / 6) push(s0 + (p.secs * k) / 6, 'info', `  ${Math.floor((p.count.total * k) / 6)} / ${p.count.total} ${p.count.unit}`)
    }
    if (ended) {
      stages.push({ ...base, status: 'done', progress: 1, ms: Math.round(p.secs * 1000), detail: p.detail ?? null })
      if (!spec.replay) push(s1, 'info', `✓ ${p.label} ${fmtSecs(p.secs)}${p.detail ? `: ${p.detail}` : ''}`)
      continue
    }
    stage = p.name
    if (status === 'failed') {
      for (const l of spec.fail?.lines ?? []) push(el, l.level, l.text)
      if (spec.fail) push(el, 'error', `✗ ${p.label}: ${spec.fail.card.cause}`)
      stages.push({ ...base, status: 'failed', progress: Math.round(frac * 100) / 100, detail: spec.fail?.card.cause ?? 'interrupted' })
    } else if (status === 'cancelled' || status === 'cancelling') {
      if (status === 'cancelled') push(el, 'warn', `✗ Cancelled during “${p.label}”`)
      stages.push({ ...base, status: status === 'cancelled' ? 'cancelled' : 'running', progress: Math.round(frac * 100) / 100 })
    } else {
      stages.push({ ...base, status: 'running', progress: Math.round(frac * 100) / 100, detail: p.detail && p.count ? `${counts[p.name]?.done}/${p.count.total} ${p.count.unit}` : null })
    }
  }
  if (spec.replay && started) for (const l of spec.replay) if (l.at <= el + 1e-9) push(l.at, l.level, l.text)
  if (status === 'done' && !spec.replay) push(total, 'info', 'Done')
  lines.sort((a, b) => a.t - b.t).forEach((l, i) => (l.n = i + 1))

  let error: JobFailure | string | null = null
  if (status === 'failed') {
    if (spec.fail) {
      const label = spec.plan.find((p) => p.name === spec.fail!.stage)?.label ?? spec.fail.stage
      const after = stages.filter((s) => s.status === 'pending').length
      error = {
        consequence: after ? `The job stopped at “${label}”; the ${after} stage${after === 1 ? '' : 's'} after it did not run.` : `The job stopped at “${label}”.`,
        ...spec.fail.card,
        actions: [
          ...(spec.fail.card.actions ?? []),
          ...(spec.cli ? [{ label: 'Run it again', kind: 'retry' as const, command: spec.cli.command }] : []),
          { label: 'Read the log', kind: 'log' as const, command: logsCommand(j.id, false) },
        ],
        log_path: `/home/tt-robotics/.tt-robotics/data/jobs/${j.id}.jsonl`,
        log_line: lines.findIndex((l) => l.level === 'error') + 1 || null,
      }
    } else error = 'interrupted by a backend restart'
  }
  const final = status === 'done' || status === 'failed' || status === 'cancelled'
  return {
    status,
    stage: status === 'done' ? (spec.plan[spec.plan.length - 1]?.name ?? null) : stage,
    stages,
    progress: total ? Math.round((el / total) * 1000) / 1000 : 1,
    lines,
    error,
    counts,
    finishedAt: final ? j.createdMs + (q + (stopAt ?? total)) * 1000 + (status === 'cancelled' ? 600 : 0) : null,
  }
}

function fire(j: MockJob, c: Computed) {
  if (j.fired) return
  if (c.status === 'done') {
    j.fired = true
    j.spec.onDone?.()
  } else if (c.status === 'failed') {
    j.fired = true
    j.spec.onFail?.()
  } else if (c.status === 'cancelled') {
    j.fired = true
    j.spec.onCancel?.()
  }
}

export function snapshot2(id: string, withTail = true): JobV2 | null {
  const j = jobs.get(id)
  if (!j) return null
  const c = compute(j)
  fire(j, c)
  const q = j.spec.queuedSecs ?? 0
  return {
    id: j.id,
    kind: j.spec.kind,
    skill_id: j.spec.skillId,
    status: c.status,
    progress: c.progress,
    stage: c.stage,
    stages: c.stages,
    cli: j.spec.cli?.command ?? null,
    argv: j.spec.cli?.argv ?? null,
    ...(withTail ? { log_tail: c.lines.slice(-50) } : {}),
    error: c.error,
    result: j.spec.result ? j.spec.result(Math.max(0, elapsed(j) - q), c.status === 'done') : c.status === 'done' ? {} : null,
    created_at: iso(j.createdMs),
    started_at: c.status === 'queued' ? null : iso(j.createdMs + q * 1000),
    finished_at: c.finishedAt ? iso(c.finishedAt) : null,
  }
}

export function log2(id: string, after = 0, limit = 1000): { lines: LogLine[]; next: number } | null {
  const j = jobs.get(id)
  if (!j) return null
  const lines = compute(j).lines.filter((l) => l.n > after).slice(0, limit)
  return { lines, next: lines.length ? lines[lines.length - 1].n : after }
}

export function list2(f: { kind?: string; skill_id?: string; status?: string; limit?: number }): JobV2[] {
  const kinds = f.kind ? new Set(f.kind.split(',')) : null
  const statuses = f.status ? new Set(f.status.split(',')) : null
  const out: JobV2[] = []
  // newest first by creation, as the app lists them
  const byCreated = [...order].sort((a, b) => jobs.get(b)!.createdMs - jobs.get(a)!.createdMs)
  for (const id of byCreated) {
    const s = snapshot2(id, false)
    if (!s) continue
    if (kinds && !kinds.has(s.kind)) continue
    if (f.skill_id && s.skill_id !== f.skill_id) continue
    if (statuses && !statuses.has(s.status)) continue
    out.push(s)
    if (out.length >= Math.min(f.limit ?? 50, 500)) break
  }
  return out
}

/** `POST /api/jobs/{id}/cancel`: a queued job is cancelled at once; a running one goes through `cancelling`. */
export function cancel2(id: string): JobV2 | 'not_running' | null {
  const j = jobs.get(id)
  if (!j) return null
  const c = compute(j)
  if (c.status === 'done' || c.status === 'failed' || c.status === 'cancelled') return 'not_running'
  j.cancelAt = elapsed(j)
  if (c.status === 'queued') j.cancelAt -= 1 // no cancelling phase for a job that never started
  return snapshot2(id)
}

/** The newest job of a kind for a skill (the pipeline steps' `job_id`). */
export function latest2(skillId: string, kind: string): JobV2 | null {
  for (const id of order) {
    const j = jobs.get(id)!
    if (j.spec.skillId === skillId && j.spec.kind === kind) return snapshot2(id, false)
  }
  return null
}

/** What changed since the last call, as the socket sends it: typed events, then a snapshot. */
export function jobEvents(id: string, prev: { lines: number; stages: string; counts: string; status: string } | null) {
  const j = jobs.get(id)
  if (!j) return null
  const snap = snapshot2(id)!
  const c = compute(j)
  const events: JobEvent[] = []
  for (const l of c.lines.slice(prev?.lines ?? 0)) events.push({ type: 'log', ...l })
  const stageKey = c.stages.map((s) => s.status).join(',')
  if (prev && prev.stages !== stageKey) {
    const before = prev.stages.split(',')
    c.stages.forEach((s, i) => {
      if (before[i] === s.status) return
      const label = s.label ?? s.name
      if (s.status === 'running') events.push({ type: 'step', key: s.name, state: 'start', label, detail: '' })
      if (s.status === 'done') events.push({ type: 'step', key: s.name, state: 'done', label, detail: s.detail ?? '' })
      if (s.status === 'failed') events.push({ type: 'step', key: s.name, state: 'fail', label, detail: typeof c.error === 'object' && c.error ? c.error.cause : '' })
      if (s.status === 'skipped') events.push({ type: 'step', key: s.name, state: 'skip', label, detail: s.detail ?? '' })
    })
  }
  const countKey = JSON.stringify(c.counts)
  if (countKey !== prev?.counts) for (const [key, v] of Object.entries(c.counts)) events.push({ type: 'progress', key, ...v })
  if (c.status === 'failed' && prev?.status !== 'failed' && c.error && typeof c.error === 'object') events.push({ type: 'error', ...c.error })
  const changed = !prev || prev.status !== c.status || prev.stages !== stageKey || prev.lines !== c.lines.length
  return { events, snapshot: changed ? snap : null, final: c.status === 'done' || c.status === 'failed' || c.status === 'cancelled', state: { lines: c.lines.length, stages: stageKey, counts: countKey, status: c.status } }
}
