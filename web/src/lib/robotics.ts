// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useCallback, useEffect, useRef } from 'react'
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiError, request } from './api/client'
import type { JobFailure, JobV2 } from './api/types'

/*
 * The Robotics section's data (v3 CONTRACT 2 and 3, `/api/robotics/*`). Instant reads return data; actions
 * return `{job}` whose `cli` is the exact `tt robotics …` command it runs (v3 D11). The UI never builds a
 * command string: every command on screen comes from a response.
 */

/** `tt robotics list`: one row per bundle in tt's catalog (policies) or this repository's recipe (perception). */
export interface ModelRow {
  id: string
  name: string
  role: 'policy' | 'perception' | (string & {})
  hardware: string[]
  /** null: unknown (a listing of every board where this box's own listing failed). */
  runs_here: boolean | null
  cached: boolean
  /** tt's catalog says Tenstorrent verified it; an unverified bundle asks before it serves. */
  verified: boolean
  source: string
  size_gb: number | null
  /** `tt robotics serve <id>` */
  command: string
}

export type Health = 'ready' | 'busy' | 'starting' | 'down'

/** `tt robotics status`: one row per model; a co-host member is its own row with its own endpoint. */
export interface RunningModel {
  /** the instance name: a co-host member's, the reference stack's group, else tt-model's name for the container */
  name: string
  /** what it is: the bundle id, or a co-host member's model name */
  model: string
  role: 'policy' | 'perception' | (string & {}) | null
  /** The co-host (one container) this member runs in, by its instance name; a member's commands name it. */
  group: string | null
  chips: number[]
  endpoint: string | null
  health: Health
  /** what the health rests on ("answers", "holds the chip", …) */
  why?: string | null
  uptime_s: number | null
  container: string | null
  /** The deployment (stack file) that started it, if any. */
  stack: string | null
  started_by: 'tt-robotics' | 'tt' | 'other' | (string & {})
  /** The login its container runs as (whoever served it); null when the container does not say. */
  owner?: string | null
  /** tt's bundle id for its container, the same for every member of a co-host ("" when unknown; absent before core
   * slice 4): how the catalog knows a bundle runs */
  bundle?: string
  /** tt-model's instance name (`serve --name`); null for the unnamed instance */
  instance?: string | null
  /** The other models its Stop takes down too, by name: the bundle's other instances, which tt-model stops together
   * with the unnamed one */
  also_stops?: string[]
  commands: { logs?: string; stop?: string } & Record<string, string | undefined>
}

export interface AppInfo {
  running: boolean
  url?: string | null
  version?: string | null
  /** `tt robotics demo status` */
  command?: string | null
}

export interface StatusResponse {
  models: RunningModel[]
  app: AppInfo | null
  /** chips nothing holds now */
  free_chips?: number[]
  command?: string
}

/** running: reused (same model on its chips); absent: Serve starts it; blocked: its chips are held by something else. */
export type InstanceState = 'running' | 'absent' | 'blocked'

export interface StackInstance {
  name: string
  model: string
  chips: number[]
  port: number | null
  /** core slice 4; absent in older builds */
  state?: InstanceState
  /** what runs there, or the holder of a blocked instance's chip */
  container?: string | null
  /** in core's words: "already running", "chip 3 is held by …", or "" */
  why?: string
  /** whether this stack started it: `tt robotics stop --stack` stops only these */
  started_by_stack?: boolean
}

/** What holds a chip or port serve would need (core's preflight): `stop` frees it; null for what TT-Robotics must not
 *  stop (a process or a container tt did not start, another run's claim). */
export interface PreflightHolder {
  chip: number | null
  port: number | null
  name: string
  model: string | null
  container: string | null
  kind: 'model' | 'claim' | 'container' | 'process' | 'unknown' | (string & {})
  /** the freeing command, or null for what TT-Robotics must not stop */
  stop: string | null
  /** a process's or a run's (claim's) */
  pid?: number | null
}

/** `GET /serve/preflight?model=` (core, D39, CONTRACT 3 as built in 9bdb2bd): the chip(s) and port serve would use, or
 *  why it would not start. POST /serve refuses with the same document as its 409's detail. */
export interface Preflight {
  model: string
  ok: boolean
  /** nothing was requested: the preflight chose the chip and port, as tt-model would */
  picked: boolean
  reason: 'chip_taken' | 'port_taken' | 'no_free_chip' | 'no_such_chip' | (string & {}) | null
  /** null when no chip was found */
  chips: number[] | null
  port: number | null
  /** what the bundle takes: chips, and ports (a co-host publishes one per member) */
  need: { chips: number; ports: number }
  summary: string
  holders: PreflightHolder[]
  /** the refusal's card, as the CLI prints it */
  error: JobFailure | null
  /** extra tt serve arguments (`--device-id N` when a process outside docker holds tt-model's own pick) */
  adds: string[]
  command: string
}

/** `tt robotics --json`, the first screen (onboard, D40): what runs, the app, and three commands to try in stage order. */
export interface FirstScreen {
  version: string
  commit: string | null
  /** one entry per model group, by chip; health is GET /status's */
  running: { name: string; models: string[]; chips: number[]; role: string | null; stack: string | null }[]
  free_chips: number[]
  error: string | null
  app: { running: boolean; url: string | null; version?: string | null; home?: string | null; command: string }
  /** the server's own SSH_CONNECTION: not the browser's, so the page does not show it */
  ssh: string | null
  /** three, in stage order */
  try: { command: string; argv: string[]; why: string }[]
  /** nothing runs, or only the reference stack: Models shows the three commands then */
  newcomer: boolean
  /** a legacy home that `tt robotics home` would move (onboard slice 2), else null */
  old_home?: string | null
  commands: { status: string; help: string; home?: string }
}

/** A shipped stack file (`stacks/*.yaml`, tt-model deployment YAML) and how much of it runs. */
export interface StackInfo {
  name: string
  path: string
  description?: string | null
  instances: StackInstance[]
  state: 'up' | 'partial' | 'down'
  /** the instances whose bundle tt's catalog does not verify: serving them asks first, as for one model (older builds: absent) */
  unverified?: { name: string; model: string }[]
  commands: { serve: string; stop: string; status?: string }
}

/** Where and when the rows were read (core's `Listing`): `stale` = tt failed just now and these rows are from `fetched_at`. */
export interface CatalogSource {
  device: string | null
  /** The tt command the rows come from (`tt model list --include-unverified --json --hw p300x2`). */
  command: string
  fetched_at: number | null
  age_s: number | null
  stale: boolean
  error: string | null
  /** `pipeline_tag`, or `known ids` with an older tt. */
  filter: string
}

/** `tt robotics list --json` and GET /models. */
export interface CatalogResponse {
  models: ModelRow[]
  catalog: CatalogSource
}

export interface CatalogFilter {
  all?: boolean
  cached?: boolean
  /** Read tt's catalog again instead of the cached copy. */
  refresh?: boolean
}

export interface ServeBody {
  model?: string
  stack?: string
  /** Answers tt's confirmation for an unverified bundle (`--yes`). */
  yes?: boolean
  offline?: boolean
}

export interface LogsResponse {
  lines: (string | { text: string; level?: string; t?: number })[]
  command?: string
}

// ------------------------------------------------------------------------- integrate (policy card, CONTRACT 2)

/** `tt robotics spec --json` (+ `command` from GET /spec): what the policy expects and returns, read from its /info. */
export interface Spec {
  model: string
  name: string
  url: string
  /** "reduced": read through an adapter (X-VLA), so some fields are approximations; see `notes`. */
  contract: 'full' | 'reduced'
  embodiment: string | null
  cameras: { name: string; frames: number; offsets_steps: number[] | null; spacing_s: number | null; size: string; canonical_wh: [number, number] | null }[]
  state: { name: string; width: number; units: string | null; steps: number | null }[]
  instruction: { max_chars: number | null; token_budget: number | null } | null
  actions: { name: string; width: number; units: string | null; steps: number | null }[]
  horizon: number | null
  fps: number | null
  chunk_s: number | null
  notes: string[]
  command?: string
}

export interface FieldProblem {
  field: string
  problem: string
  expected?: string | null
  got?: string | null
}

export interface Timing {
  client: number | null
  server: number | null
  device: number | null
}

/** `tt robotics check --json`: exit 0 iff `ok`. */
export interface CheckResult {
  ok: boolean
  url: string
  model: string
  contract: 'full' | 'reduced'
  request: 'demo' | 'observation'
  sent: boolean
  shape_ok: boolean
  finite: boolean
  matches_expected: boolean | null
  pcc: number | null
  pcc_min: number | null
  max_abs_err: number | null
  horizon: number | null
  actions: Record<string, number[]>
  errors: FieldProblem[]
  timing_ms: Timing | null
  curl: string | null
  payload: string | null
  notes: string[]
}

export interface LatencyStats {
  p50: number
  p95: number
  max: number
  mean: number
  n: number
}

export interface ControlRate {
  latency_ms: number
  horizon: number
  execute: number
  requery_hz: number
  supported_control_hz: number
  at_hz: { control_hz: number; chunk_s: number; stale_actions: number; fresh_actions: number; keeps_up: boolean; blocking_hz: number } | null
  explain: string
}

/** One measurement (quiet, or under load). */
export interface BenchRun {
  n: number
  rate_hz: number | null
  achieved_hz: number
  errors: number
  latency_ms: { client: LatencyStats; server: LatencyStats | null; device: LatencyStats | null }
  control: ControlRate
}

/** `tt robotics bench --json`; with `--load`, `loaded` is the same measurement under load. */
export interface BenchResult extends BenchRun {
  model: string
  url: string
  contract: 'full' | 'reduced'
  horizon: number
  load: boolean
  loaded: (BenchRun & { load: { cpu_processes: number; cores: number; perception: { requests: number; per_s: number; not_answering: string[] } | null; loadavg_1m: number; seconds: number } }) | null
  notes: string[]
}

export interface BenchBody {
  model?: string
  n?: number
  rate_hz?: number
  execute?: number
  control_hz?: number
  load?: boolean
}

type Pct = { p50: number; p95: number; max: number } | null

/** One episode of a served policy's closed loop (train's `runs`): what ran, the queries and their latency. */
export interface SimRun {
  seed: number
  steps: number
  /** the episode's length in control steps */
  of: number
  seconds: number
  wall_s: number
  queries: number
  answered: number
  failed: number
  holds: number
  latency_ms: { client: Pct; server: Pct; device: Pct }
  /** null unless a task check ran */
  success: boolean | null
  tasks?: { done: number; of: number }
  error: string | null
}

/** A closed loop of a served policy in MuJoCo (train card): a smoke test unless a task check is configured. */
export interface SimResult {
  id: string
  kind: 'policy' | 'checkpoint'
  model?: string | null
  task?: string | null
  where: string
  episodes: number
  seed: number
  state: string
  metrics: Record<string, number>
  /** null: no task check configured, so nothing here is a task success rate (v3 D10). */
  check: { rule: string; passed: number; of: number } | null
  /** the video's path on the box, where the command wrote it */
  video: string | null
  /** where a browser gets it (train's GET /api/robotics/sim/{id}/video); null when there is none to serve */
  video_url?: string | null
  elapsed_s: number | null
  error: { type?: string; message: string } | null
  /** a served policy's loop: each episode (train slice 2); a checkpoint's playback has none */
  runs?: SimRun[]
  /** true: no task check, so this shows the loop runs, not that the task was done */
  smoke_test?: boolean
  notes?: string[]
}

const qs = (params: Record<string, string | number | boolean | undefined>) => {
  const p = new URLSearchParams()
  for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== false && v !== '') p.set(k, String(v === true ? 1 : v))
  const s = p.toString()
  return s ? `?${s}` : ''
}

export const robotics = {
  models: (f: CatalogFilter = {}) => request<CatalogResponse>(`/api/robotics/models${qs({ ...f })}`),
  status: () => request<StatusResponse>('/api/robotics/status'),
  stacks: () => request<{ stacks: StackInfo[] }>('/api/robotics/stacks'),
  serve: (body: ServeBody) => request<{ job: JobV2 }>('/api/robotics/serve', { method: 'POST', body }),
  stop: (body: { name?: string; stack?: string; yes?: boolean }) => request<{ job: JobV2 }>('/api/robotics/stop', { method: 'POST', body }),
  preflight: (model: string) => request<Preflight>(`/api/robotics/serve/preflight${qs({ model })}`),
  first: () => request<FirstScreen>('/api/robotics/first'),
  logs: (name: string, tail = 200) => request<LogsResponse>(`/api/robotics/logs/${encodeURIComponent(name)}${qs({ tail })}`),
  spec: (model: string) => request<Spec>(`/api/robotics/spec${qs({ model })}`),
  check: (body: { model?: string; observation?: unknown }) => request<{ job: JobV2 }>('/api/robotics/check', { method: 'POST', body }),
  bench: (body: BenchBody) => request<{ job: JobV2 }>('/api/robotics/bench', { method: 'POST', body }),
  sim: (body: { model?: string; episodes?: number; seed?: number; seconds?: number; task_check?: boolean }) => request<{ job: JobV2 }>('/api/robotics/sim', { method: 'POST', body }),
}

export const qkr = {
  models: (f: { all?: boolean; cached?: boolean }) => ['robotics', 'models', f.all ?? false, f.cached ?? false] as const,
  status: ['robotics', 'status'] as const,
  stacks: ['robotics', 'stacks'] as const,
  logs: (name: string) => ['robotics', 'logs', name] as const,
  spec: (name: string) => ['robotics', 'spec', name] as const,
}

/**
 * The build answering has no such endpoint yet (v3 D21: a section can merge before the card that backs it): the
 * backend's catch-all answers a GET with 404 whose message is the path itself, and a POST with 405. A 404 from a
 * real endpoint ("nothing called X runs here") is not this.
 */
export function notInThisBuild(e: unknown): boolean {
  return e instanceof ApiError && (e.status === 405 || (e.status === 404 && e.message.startsWith('/api/')))
}

/** Queries of endpoints that may not exist yet: no retries and no polling once the build says it lacks them. */
const missingOk = { retry: (n: number, e: unknown) => !notInThisBuild(e) && n < 2 }

/** The catalog for a filter; while another filter's list loads (tt takes seconds), the rows on screen stay. */
export function useCatalog(f: { all?: boolean; cached?: boolean } = {}) {
  return useQuery({ queryKey: qkr.models(f), queryFn: () => robotics.models(f), staleTime: 30_000, retry: false, placeholderData: keepPreviousData })
}

/** Reads tt's catalog again (`refresh=1`) and puts the answer where the page's query reads it. */
export function useRefreshCatalog(f: { all?: boolean; cached?: boolean }) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: () => robotics.models({ ...f, refresh: true }),
    onSuccess: (data) => qc.setQueryData(qkr.models(f), data),
  })
}

/** What runs now; polled faster while something is starting. */
export function useRunning() {
  return useQuery({
    queryKey: qkr.status,
    queryFn: robotics.status,
    ...missingOk,
    refetchInterval: (q) => (notInThisBuild(q.state.error) ? false : q.state.data?.models.some((m) => m.health === 'starting') ? 2000 : 5000),
  })
}

/** What serving `model` would use, or what holds the chips (core's preflight, D39); refetched whenever it is asked for. */
export function usePreflight(model: string | null) {
  return useQuery({ queryKey: ['robotics', 'preflight', model], queryFn: () => robotics.preflight(model!), enabled: !!model, staleTime: 0, ...missingOk })
}

/** Reads a model's preflight ahead when a person shows they may serve it (its Serve hovered or focused for a moment), so
 *  the Serve dialog opens with the answer instead of growing when it arrives (core's first read of a bundle asks tt for
 *  its plan, about a second). Only on a build that serves the preflight; a pass over many rows reads none. */
export function usePrefetchPreflight() {
  const qc = useQueryClient()
  const has = useApiHas('/api/robotics/serve/preflight')
  const timer = useRef<number | null>(null)
  const cancel = useCallback(() => {
    if (timer.current != null) window.clearTimeout(timer.current)
    timer.current = null
  }, [])
  const soon = useCallback(
    (model: string) => {
      cancel()
      if (has !== true) return
      timer.current = window.setTimeout(() => void qc.prefetchQuery({ queryKey: ['robotics', 'preflight', model], queryFn: () => robotics.preflight(model), staleTime: 5_000 }), 150)
    },
    [cancel, has, qc],
  )
  useEffect(() => cancel, [cancel])
  return { soon, cancel }
}

/** The first screen's data (`tt robotics --json`, onboard): what runs, the app, and three commands to try. */
export function useFirstScreen(enabled = true) {
  return useQuery({ queryKey: ['robotics', 'first'], queryFn: robotics.first, enabled, staleTime: 15_000, ...missingOk })
}

/** Whether this backend serves `path` (GET), from its own OpenAPI document, read once: a page asks only for an endpoint
 *  the build has, so a backend without it gets no request (the browser logs every 404 as a console error). undefined
 *  while the document is read; true when it cannot be read (then the endpoint is asked and a 404 handled). */
export function useApiHas(path: string): boolean | undefined {
  const doc = useQuery({
    queryKey: ['api', 'paths'],
    queryFn: () => request<{ paths?: Record<string, unknown> }>('/openapi.json').then((d) => Object.keys(d.paths ?? {})),
    staleTime: Infinity,
    gcTime: Infinity,
    retry: false,
  })
  if (doc.isPending) return undefined
  return doc.isError ? true : doc.data.includes(path)
}

export function useStacks() {
  return useQuery({ queryKey: qkr.stacks, queryFn: robotics.stacks, ...missingOk, refetchInterval: (q) => (notInThisBuild(q.state.error) ? false : 10_000) })
}

/** A model's container log, re-read every two seconds while `enabled` (the Logs dialog is open). */
export function useModelLogs(name: string | null) {
  return useQuery({
    queryKey: qkr.logs(name ?? ''),
    queryFn: () => robotics.logs(name!, 500),
    enabled: Boolean(name),
    refetchInterval: 2000,
  })
}

/** What a running policy expects and returns; re-read every 5 s while it is still starting (503). */
export function useSpec(name: string | null) {
  return useQuery({
    queryKey: qkr.spec(name ?? ''),
    queryFn: () => robotics.spec(name!),
    enabled: Boolean(name),
    retry: false,
    refetchInterval: (q) => (q.state.error instanceof ApiError && q.state.error.status === 503 ? 5000 : false),
  })
}

/** After a serve or stop job ends, what runs (and so every stack's state) has changed. */
export function useRefreshRunning() {
  const qc = useQueryClient()
  return () => {
    void qc.invalidateQueries({ queryKey: qkr.status })
    void qc.invalidateQueries({ queryKey: qkr.stacks })
    void qc.invalidateQueries({ queryKey: ['robotics', 'models'] })
    // what the first screen suggests and what a serve would use follow what runs
    void qc.invalidateQueries({ queryKey: ['robotics', 'first'] })
    void qc.invalidateQueries({ queryKey: ['robotics', 'preflight'] })
  }
}

export function useServe() {
  return useMutation({ mutationFn: (body: ServeBody) => robotics.serve(body).then((r) => r.job) })
}

export function useStop() {
  return useMutation({ mutationFn: (body: { name?: string; stack?: string; yes?: boolean }) => robotics.stop(body).then((r) => r.job) })
}

// ---------------------------------------------------------------------------------------------- display

/** `12 s`, `4 min`, `3 h`: how old the rows are. */
export function ageLabel(s: number | null | undefined): string | null {
  if (s == null || !Number.isFinite(s)) return null
  if (s < 90) return `${Math.max(0, Math.round(s))} s`
  if (s < 90 * 60) return `${Math.round(s / 60)} min`
  return `${Math.round(s / 3600)} h`
}

export const HEALTH_LABEL: Record<Health, string> = { ready: 'Ready', busy: 'Busy', starting: 'Starting', down: 'Down' }

/** `chip 3`, `chips 0-1`, `CPU` (a reference server holds no chip). */
export function chipsLabel(chips: number[]): string {
  if (chips.length === 0) return 'CPU'
  const sorted = [...chips].sort((a, b) => a - b)
  const contiguous = sorted.every((c, i) => i === 0 || c === sorted[i - 1] + 1)
  if (sorted.length === 1) return `chip ${sorted[0]}`
  return contiguous ? `chips ${sorted[0]}-${sorted[sorted.length - 1]}` : `chips ${sorted.join(', ')}`
}

/** The other models a stop takes down with this one: the members of its co-host group. */
export function stopsWith(model: RunningModel, all: RunningModel[]): RunningModel[] {
  if (!model.group) return []
  return all.filter((m) => m.group === model.group && m.name !== model.name && m.container === model.container)
}

/** The other containers a stop takes down with this one (its `also_stops`: other instances of its bundle), one row each. */
export function alsoStops(model: RunningModel, all: RunningModel[]): RunningModel[] {
  const names = new Set(model.also_stops ?? [])
  const out: RunningModel[] = []
  for (const m of all) {
    if (names.has(m.group ?? m.name) && !out.some((o) => o.container === m.container)) out.push(m)
  }
  return out
}

/** Text with `code` spans (core's stack descriptions mark commands with backticks): [text, code, text, …]. */
export const codeSpans = (text: string): { code: boolean; text: string }[] =>
  text.split('`').map((t, i) => ({ code: i % 2 === 1, text: t })).filter((x) => x.text)

// A failed command job keeps `result: {}` (core's runner: stdout JSON is the result, a non-zero exit the failure card),
// so a tab renders a result only when it has the result's shape; the failure card and its detail say the rest.
const obj = (r: unknown): r is Record<string, unknown> => typeof r === 'object' && r !== null
export const isCheckResult = (r: unknown): r is CheckResult => obj(r) && typeof r.ok === 'boolean' && Array.isArray(r.errors)
export const isBenchResult = (r: unknown): r is BenchResult => obj(r) && obj(r.latency_ms) && obj(r.control)
export const isSimResult = (r: unknown): r is SimResult => obj(r) && typeof r.state === 'string' && obj(r.metrics)

/** One line about a stack instance, in core's terms: what runs there, what holds its chip, or what Serve does. */
export function instanceNote(i: StackInstance): string | null {
  if (i.state === 'running') return [i.container, i.started_by_stack ? 'started by this stack' : i.why || 'running'].filter(Boolean).join(' · ')
  if (i.state === 'blocked') return i.why || (i.container ? `Held by ${i.container}` : null)
  if (i.state === 'absent') return 'Serve starts it.'
  return null
}

/** The header's and footer's count on the Robotics pages: how many running models answer (ready or busy). */
export function summarizeRunning(models: RunningModel[] | undefined, failed: boolean) {
  if (!models) return { health: failed ? ('offline' as const) : ('loading' as const), label: failed ? 'Status unavailable' : 'Checking', answering: 0, total: 0 }
  const answering = models.filter((m) => m.health === 'ready' || m.health === 'busy').length
  const down = models.some((m) => m.health === 'down')
  const health = !models.length ? ('idle' as const) : down ? ('down' as const) : answering < models.length ? ('starting' as const) : ('ok' as const)
  return { health, label: models.length ? `${answering}/${models.length} running` : 'Nothing running', answering, total: models.length }
}

/** Which catalog rows already run, by bundle id; a co-host bundle is named by its first member. */
export function runningById(all: RunningModel[] | undefined): Map<string, RunningModel> {
  const out = new Map<string, RunningModel>()
  // by the bundle its container serves (a co-host's members share one), else by its model; the first member wins
  for (const m of all ?? []) {
    const id = m.bundle || m.model
    if (!out.has(id)) out.set(id, m)
  }
  return out
}

/**
 * Log lines from the API as LogViewer lines (`n` counts from 1). A container's log is plain text with no
 * level or time of its own: none is invented, only errors and warnings are marked so they stand out.
 */
export function toLogLines(lines: LogsResponse['lines']) {
  return lines.map((l, i) =>
    typeof l === 'string'
      ? { n: i + 1, t: 0, level: /\b(error|exception|traceback)\b/i.test(l) ? 'error' : /\bwarn(ing)?\b/i.test(l) ? 'warn' : '', text: l }
      : { n: i + 1, t: l.t ?? 0, level: l.level ?? '', text: l.text },
  )
}
