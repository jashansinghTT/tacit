// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

// Mock mode: the Integrate and Simulate APIs (v3 CONTRACT 2-3: GET /spec, POST /check, /bench, /sim) for a running
// policy. The specs are what policy's `spec.describe` makes of each bundle's recorded /info
// (tests/fixtures/policy/<bundle>/info.json on v3/policy) and of the CPU reference server; the check and bench
// numbers of the reference server are CPU numbers, and nothing here claims a Blackhole result. On this box only the
// reference server answers: GR00T N1.6 and N1.7 stall at load on chip 3 (evidence/policy/bundles-on-qb2.md).
import type { BenchResult, BenchRun, CheckResult, FieldProblem, RunningModel, SimResult, SimRun, Spec } from '../robotics'
import { failedResult, MockHttpError } from './errors'
import { renderRobotics, type Rendered } from './commands'
import { snapshot2, startJob2, type StagePlan } from './jobs2'
import { runningModel, runningModels } from './robotics'
import { playCheckpoint } from './train'

type SpecBody = Omit<Spec, 'model' | 'name' | 'url' | 'command'> & { model: string; name: string }

const GR00T_N17: SpecBody = {
  model: 'NVIDIA Isaac GR00T N1.7-3B',
  name: 'GR00T-N1.7-3B-p150',
  contract: 'full',
  embodiment: 'oxe_droid_relative_eef_relative_joint',
  cameras: ['exterior_image_1_left', 'wrist_image_left'].map((name) => ({
    name,
    frames: 2,
    offsets_steps: [-15, 0],
    spacing_s: null,
    size: 'landscape, width/height 1.686-1.814 (16:9), sides 64-4096 px',
    canonical_wh: [320, 180] as [number, number],
  })),
  state: [
    { name: 'eef_9d', width: 9, units: null, steps: 1 },
    { name: 'gripper_position', width: 1, units: null, steps: 1 },
    { name: 'joint_position', width: 7, units: null, steps: 1 },
  ],
  instruction: { max_chars: 2000, token_budget: 51 },
  actions: [
    { name: 'eef_9d', width: 9, units: null, steps: null },
    { name: 'gripper_position', width: 1, units: null, steps: null },
    { name: 'joint_position', width: 7, units: null, steps: null },
  ],
  horizon: 40,
  fps: null,
  chunk_s: null,
  notes: ['actions: eef_9d is an absolute end-effector pose composed from the request’s eef_9d state; physical units of the DROID data'],
}

const gr1 = (name: string, model: string, budget: number): SpecBody => ({
  model,
  name,
  contract: 'full',
  embodiment: 'gr1',
  cameras: [{ name: 'ego_view_bg_crop_pad_res256_freq20', frames: 1, offsets_steps: [0], spacing_s: null, size: 'any size, both sides 64-4096 px (the server crops and resizes)', canonical_wh: [256, 256] }],
  state: ['left_arm', 'right_arm', 'left_hand', 'right_hand', 'waist'].map((g) => ({ name: g, width: g.endsWith('arm') ? 7 : g.endsWith('hand') ? 6 : 3, units: 'rad', steps: 1 })),
  instruction: { max_chars: 2000, token_budget: budget },
  actions: ['left_arm', 'right_arm', 'left_hand', 'right_hand', 'waist'].map((g) => ({ name: g, width: g.endsWith('arm') ? 7 : g.endsWith('hand') ? 6 : 3, units: 'rad', steps: null })),
  horizon: 16,
  fps: null,
  chunk_s: null,
  notes: ['actions: GR1 joint positions in radians; arms and hands are composed with the request’s state, waist is absolute'],
})

const XVLA: SpecBody = {
  model: 'X-VLA base',
  name: 'xvla-base-p150',
  contract: 'reduced',
  embodiment: null,
  cameras: ['image', 'image2', 'image3'].map((name) => ({ name, frames: 1, offsets_steps: null, spacing_s: null, size: 'any size', canonical_wh: null })),
  state: [{ name: 'state', width: 8, units: null, steps: 1 }],
  instruction: { max_chars: null, token_budget: null },
  actions: [{ name: 'actions', width: 20, units: 'ee6d raw model space, not robot units', steps: null }],
  horizon: 30,
  fps: null,
  chunk_s: null,
  notes: [
    'Read through the X-VLA adapter: /info is prose, so cameras, state and actions are the adapter’s reading of it.',
    'device time is X-VLA’s timing_ms.inference: the policy call, including the vision encoder on the host CPU.',
  ],
}

const REFERENCE: SpecBody = {
  model: 'TT-Robotics reference policy (CPU)',
  name: 'reference-policy',
  contract: 'full',
  embodiment: null,
  cameras: [],
  state: [{ name: 'obs', width: 25, units: 'privileged simulator state in the robot base frame', steps: 1 }],
  instruction: { max_chars: 2000, token_budget: null },
  actions: [
    { name: 'tcp_delta', width: 3, units: 'metres, target minus current TCP, robot base frame', steps: null },
    { name: 'yaw_delta', width: 1, units: 'radians', steps: null },
    { name: 'gripper', width: 1, units: 'probability closed', steps: null },
  ],
  horizon: 10,
  fps: 30,
  chunk_s: 0.333,
  notes: ['Runs on the host CPU: timing_ms.device is its CPU inference time. It is TT-Robotics’ reference server, not a Tenstorrent bundle.'],
}

const SPECS: Record<string, SpecBody> = {
  'changh95/GR00T-N1.7-3B-p150': GR00T_N17,
  'changh95/GR00T-N1.6-3B-p150': gr1('GR00T-N1.6-3B-p150', 'NVIDIA Isaac GR00T N1.6-3B', 24),
  'changh95/GR00T-N1.5-3B-p150': gr1('GR00T-N1.5-3B-p150', 'NVIDIA Isaac GR00T N1.5-3B', 24),
  'changh95/xvla-base-p150': XVLA,
  'tt-robotics/reference-policy': REFERENCE,
}

const err = (status: number, code: string, message: string, next_step: string | null, extra: Record<string, unknown> = {}) =>
  new MockHttpError(status, code, message, { ...(next_step ? { next_step } : {}), ...extra })

/** train's reference server on the CPU (it offers to start it for a browser loop): not tt-served, not in status. */
export const REFERENCE_URL = 'http://127.0.0.1:21053'

/** A policy server by its URL: a running model with that endpoint, train's reference server, else nothing answers. */
function byUrl(url: string): RunningModel {
  const u = url.replace(/\/+$/, '')
  const m = runningModels().find((x) => x.endpoint === u)
  if (m) return m
  if (u === REFERENCE_URL)
    return { name: u, model: 'tt-robotics/reference-policy', role: 'policy', group: null, chips: [], endpoint: u, health: 'ready', why: 'answers', uptime_s: 60, container: null, stack: null, started_by: 'other', commands: {} }
  throw err(502, 'unreachable', `No policy answers at ${u}.`, 'Start the server, or check the URL', { command: renderRobotics('spec', [u]).command, evidence: 'connection refused' })
}

/** The running policy a request names, and its spec, or the error GET /spec answers. */
function policyOf(name: string | null): { m: RunningModel; spec: Spec } {
  const command = renderRobotics('spec', [name]).command
  if (!name) throw err(404, 'no_policy', 'No policy to describe: give a name from tt robotics status, or a URL.', 'tt robotics list, then tt robotics serve MODEL', { command })
  const m = /^https?:\/\//.test(name) ? byUrl(name) : runningModel(name)
  if (!m) throw err(404, 'no_policy', `Nothing called ${name} runs here.`, 'tt robotics list, then tt robotics serve MODEL', { command })
  if (m.health === 'starting') throw err(503, 'starting', `${m.endpoint} is still starting.`, 'tt robotics status', { command })
  if (m.health === 'down') throw err(502, 'unreachable', `No policy answers at ${m.endpoint}.`, 'tt robotics status', { command, evidence: 'connection refused' })
  const body = SPECS[m.model]
  if (!body || m.role !== 'policy')
    throw err(502, 'not_on_contract', `${m.endpoint} does not follow the policy-server contract.`, 'See docs/POLICY-SERVER.md', {
      command,
      errors: [{ field: 'info.inputs', problem: 'missing', expected: 'the contract’s inputs (cameras, state_groups, action_groups, action_horizon)', got: 'nothing' }],
    })
  return { m, spec: { ...body, url: m.endpoint ?? '', command } }
}

/** A running policy's spec, or the error GET /spec gives (the Datasets mock validates against it). */
export const policySpec = (name: string | null) => policyOf(name).spec

/** A policy's spec recorded on disk (`check --record DIR`, as tests/fixtures/policy/<name>/), by the directory's name. */
export function recordedSpec(dir: string): Spec | null {
  const name = dir.replace(/\/+$/, '').split('/').pop() ?? ''
  const id = Object.keys(SPECS).find((k) => k.split('/').pop()!.toLowerCase() === name.toLowerCase())
  return id ? { ...SPECS[id], url: `recorded:${dir}` } : null
}

// ----------------------------------------------------------------------------------------------- check
const PAYLOAD_DIR = '/home/tt-robotics/.tt-robotics/data/policy'

function actionShapes(spec: Spec): Record<string, number[]> {
  const h = spec.horizon ?? 1
  return Object.fromEntries(spec.actions.map((a) => [a.name, a.width === 1 && spec.contract === 'full' && spec.name === 'reference-policy' ? [h] : [h, a.width]]))
}

/** The fields an observation gets wrong against the spec, as check names them (docs/POLICY-SERVER.md). */
function problems(spec: Spec, obs: unknown): FieldProblem[] {
  if (!obs || typeof obs !== 'object' || Array.isArray(obs)) return [{ field: 'request', problem: 'not a JSON object', expected: 'a /predict body', got: Array.isArray(obs) ? 'a list' : typeof obs }]
  const o = obs as { images?: Record<string, unknown>; state?: Record<string, unknown>; instruction?: unknown }
  const out: FieldProblem[] = []
  const images = o.images && typeof o.images === 'object' ? o.images : {}
  for (const c of spec.cameras) {
    const got = (images as Record<string, unknown>)[c.name]
    if (got == null) out.push({ field: `images.${c.name}`, problem: 'missing camera', expected: `${c.frames} frame(s)`, got: 'nothing' })
    else if (Array.isArray(got) && got.length !== c.frames) out.push({ field: `images.${c.name}`, problem: 'wrong number of frames', expected: `${c.frames}`, got: `${got.length}` })
  }
  for (const k of Object.keys(images)) if (!spec.cameras.some((c) => c.name === k)) out.push({ field: `images.${k}`, problem: 'unexpected camera', expected: spec.cameras.length ? spec.cameras.map((c) => c.name).join(', ') : 'no cameras', got: k })
  const state = o.state && typeof o.state === 'object' ? o.state : {}
  for (const g of spec.state) {
    const v = (state as Record<string, unknown>)[g.name]
    if (v == null) out.push({ field: `state.${g.name}`, problem: 'missing state group', expected: `${g.width} values`, got: 'nothing' })
    else if (Array.isArray(v) && v.length !== g.width) out.push({ field: `state.${g.name}`, problem: 'wrong state width', expected: `${g.width}`, got: `${v.length}` })
    else if (Array.isArray(v) && v.some((x) => typeof x !== 'number' || !Number.isFinite(x))) out.push({ field: `state.${g.name}`, problem: 'non-finite value', expected: 'numbers', got: 'a value that is not a finite number' })
  }
  for (const k of Object.keys(state)) if (!spec.state.some((g) => g.name === k)) out.push({ field: `state.${k}`, problem: 'unexpected state group', expected: spec.state.map((g) => g.name).join(', '), got: k })
  if (spec.cameras.length && typeof o.instruction !== 'string') out.push({ field: 'instruction', problem: 'missing instruction', expected: 'a sentence', got: 'nothing' })
  return out
}

function checkResult(m: RunningModel, spec: Spec, observation: unknown | undefined): CheckResult {
  const port = (m.endpoint ?? '').split(':').pop()
  const payload = `${PAYLOAD_DIR}/predict-127.0.0.1-${port}.json`
  const errors = observation === undefined ? [] : problems(spec, observation)
  const ok = errors.length === 0
  const cpu = m.chips.length === 0
  return {
    ok,
    url: m.endpoint ?? '',
    model: spec.name,
    contract: spec.contract,
    request: observation === undefined ? 'demo' : 'observation',
    sent: ok,
    shape_ok: ok,
    finite: ok,
    matches_expected: ok && observation === undefined ? true : null,
    pcc: ok && observation === undefined ? 0.99999 : null,
    pcc_min: observation === undefined ? 0.999 : null,
    max_abs_err: ok && observation === undefined ? 0.00002 : null,
    horizon: spec.horizon,
    actions: ok ? actionShapes(spec) : {},
    errors,
    timing_ms: ok ? (cpu ? { client: 4.3, server: 2.4, device: 1.2 } : { client: 93.7, server: 88.2, device: 52.4 }) : null,
    curl: ok ? `curl -sS -X POST ${m.endpoint}/predict -H 'Content-Type: application/json' --data-binary @${payload}` : null,
    payload: ok ? payload : null,
    notes: observation === undefined ? [] : ['Checked against /info before sending: a wrong field is named here and nothing reaches the server.'],
  }
}

function startCheck(name: string | null, observation: unknown | undefined) {
  const { m, spec } = policyOf(name)
  const file = observation === undefined ? null : `${PAYLOAD_DIR}/observations/5c0ffee0d15ea5e1.json`
  const cli = renderRobotics('check', [name], { observation: file })
  const result = checkResult(m, spec, observation)
  const plan: StagePlan[] = [
    { name: 'info', label: 'Read /info', secs: 0.6, detail: `${spec.contract} contract` },
    observation === undefined
      ? { name: 'demo', label: 'Read /demo', secs: 0.4, detail: 'the request and its expected output' }
      : { name: 'validate', label: 'Check the observation against /info', secs: 0.5, detail: result.ok ? 'every field as expected' : undefined },
    { name: 'predict', label: 'POST /predict', secs: 1.2, detail: result.timing_ms ? `${result.timing_ms.client} ms` : undefined },
    { name: 'compare', label: observation === undefined ? 'Compare with the expected output' : 'Check the answer', secs: 0.6, detail: result.pcc != null ? `pcc ${result.pcc}` : 'shapes and values' },
  ]
  const total = plan.reduce((s, p) => s + p.secs, 0)
  if (result.ok) return startJob2({ kind: 'check', skillId: null, plan, cli, result: (el) => (el >= total ? (result as unknown as Record<string, unknown>) : null) })
  // `check` exits 1 when a field is wrong: the job fails with policy's card (one detail line per field, as
  // job_2c5c2df1 on the box at 20:53 UTC) and keeps its CheckResult (core 23e769f; `{}` before it)
  const n = result.errors.length
  return startJob2({
    kind: 'check',
    skillId: null,
    plan,
    cli,
    fail: {
      stage: 'validate',
      atFrac: 0.8,
      card: {
        cause: `Check failed: ${n} problem(s) with ${spec.name}`,
        detail: result.errors.map((e) => `${e.field}: ${e.problem}; expected ${e.expected}; got ${e.got}`).join('\n'),
        evidence: `log line 1: CommandFailed: Check failed: ${n} problem(s) with ${spec.name}`,
        consequence: 'The observation was not sent.',
        actions: [{ label: renderRobotics('spec', [m.endpoint]).command, kind: 'command' }],
      },
      lines: [{ level: 'error', text: `CommandFailed: Check failed: ${n} problem(s) with ${spec.name}` }],
    },
    result: () => failedResult(result as unknown as Record<string, unknown>),
  })
}

// ----------------------------------------------------------------------------------------------- bench
const stats = (p50: number, spread: number, n: number) => ({ p50, p95: Math.round(p50 * (1 + spread) * 10) / 10, max: Math.round(p50 * (1 + 2.2 * spread) * 10) / 10, mean: Math.round(p50 * (1 + spread / 4) * 10) / 10, n })

function control(latency: number, horizon: number, execute: number, control_hz: number | null): BenchRun['control'] {
  const requery = Math.round((1000 / latency) * 100) / 100
  const at =
    control_hz == null
      ? null
      : (() => {
          const stale = Math.ceil((latency * control_hz) / 1000)
          return { control_hz, chunk_s: Math.round((horizon / control_hz) * 1000) / 1000, stale_actions: stale, fresh_actions: Math.max(0, horizon - stale), keeps_up: stale < horizon, blocking_hz: Math.round((execute / (execute / control_hz + latency / 1000)) * 100) / 100 }
        })()
  return {
    latency_ms: latency,
    horizon,
    execute,
    requery_hz: requery,
    supported_control_hz: Math.round(execute * requery * 10) / 10,
    at_hz: at,
    explain: `One chunk of ${horizon} actions per ${Math.round(latency)} ms (p95 round trip). Asking for the next chunk while the robot executes ${execute} of them, the loop never runs out of actions up to ${Math.round(execute * requery)} actions per second.`,
  }
}

function benchResult(m: RunningModel, spec: Spec, b: { n: number; rate_hz: number | null; execute: number | null; control_hz: number | null; load: boolean }): BenchResult {
  const cpu = m.chips.length === 0
  const horizon = spec.horizon ?? 1
  const execute = b.execute ?? horizon
  const hz = b.control_hz ?? spec.fps
  const base = cpu ? { client: 4.2, server: 2.3, device: 1.1, spread: 0.35 } : { client: 94, server: 88, device: 52, spread: 0.08 }
  const run = (k: number): BenchRun => {
    const client = stats(Math.round(base.client * k * 10) / 10, base.spread * k, b.n)
    return {
      n: b.n,
      rate_hz: b.rate_hz,
      achieved_hz: Math.round((b.rate_hz ?? 1000 / client.mean) * 10) / 10,
      errors: 0,
      latency_ms: { client, server: stats(Math.round(base.server * k * 10) / 10, base.spread * k, b.n), device: stats(Math.round(base.device * (cpu ? k : 1.02) * 10) / 10, base.spread, b.n) },
      control: control(client.p95, horizon, execute, hz),
    }
  }
  const quiet = run(1)
  return {
    model: spec.name,
    url: m.endpoint ?? '',
    contract: spec.contract,
    horizon,
    ...quiet,
    load: b.load,
    loaded: b.load ? { ...run(cpu ? 2.6 : 1.35), load: { cpu_processes: 16, cores: 32, perception: { requests: 4210, per_s: 70.2, not_answering: [] }, loadavg_1m: 17.8, seconds: 60 } } : null,
    notes: cpu ? ['The reference server runs on the host CPU: these are CPU numbers, not a Blackhole result.'] : [],
  }
}

function startBench(body: Record<string, unknown>) {
  const name = typeof body.model === 'string' ? body.model : null
  const { m, spec } = policyOf(name)
  const num = (k: string) => (typeof body[k] === 'number' && Number.isFinite(body[k]) ? (body[k] as number) : null)
  const b = { n: num('n') ?? 50, rate_hz: num('rate_hz'), execute: num('execute'), control_hz: num('control_hz'), load: Boolean(body.load) }
  const cli = renderRobotics('bench', [name], { requests: b.n, rate: b.rate_hz, execute: b.execute, control_hz: b.control_hz, load: b.load })
  const plan: StagePlan[] = [
    { name: 'info', label: 'Read /info and /demo', secs: 0.8 },
    { name: 'warmup', label: 'Warm up', secs: 1, detail: '5 requests' },
    { name: 'quiet', label: 'Measure', secs: 4, count: { total: b.n, unit: 'requests' } },
    ...(b.load
      ? ([
          { name: 'load', label: 'Start the load', secs: 1.2, detail: '16 CPU processes, perception requests' },
          { name: 'loaded', label: 'Measure under load', secs: 5, count: { total: b.n, unit: 'requests' } },
        ] as StagePlan[])
      : []),
    { name: 'report', label: 'Work out the control rate', secs: 0.4 },
  ]
  const total = plan.reduce((s, p) => s + p.secs, 0)
  const result = benchResult(m, spec, b)
  return startJob2({ kind: 'bench', skillId: null, plan, cli, result: (el) => (el >= total ? (result as unknown as Record<string, unknown>) : null) })
}

// ------------------------------------------------------------------------------------------------- sim
// train's served loop (robotics/sim, slice 2): a smoke test unless a task check is asked for
const SMOKE_NOTE =
  "A smoke test: the served policy drove the Robot Lab's simulated arm through the policy-server contract. It says nothing about whether the task was done: no task check was asked for (--task-check)."

function startSim(body: Record<string, unknown>) {
  const name = typeof body.model === 'string' ? body.model : null
  const { m, spec } = policyOf(name)
  const episodes = typeof body.episodes === 'number' ? body.episodes : 3
  const seed = typeof body.seed === 'number' ? body.seed : 0
  const seconds = typeof body.seconds === 'number' && body.seconds > 0 ? body.seconds : null
  const taskCheck = body.task_check === true
  const cli: Rendered = renderRobotics('sim', [name], { episodes, seconds, task_check: taskCheck })
  const of = seconds ? Math.round(seconds * 30) : 600
  const cpu = !m.chips.length
  const runs: SimRun[] = Array.from({ length: episodes }, (_, i) => {
    const answered = Math.round(of / spec.horizon!)
    const success = taskCheck ? i % 3 !== 2 : null
    return {
      seed: seed + i, steps: of, of, seconds: of / 30, wall_s: Math.round((of / 30) * 1.1 * 10) / 10, queries: answered, answered, failed: 0, holds: i === 1 ? 2 : 0,
      latency_ms: { client: cpu ? { p50: 4.6, p95: 6.1, max: 9.8 } : { p50: 96.2, p95: 112.4, max: 130.1 }, server: cpu ? { p50: 3.9, p95: 5.2, max: 8.4 } : { p50: 92.0, p95: 108.3, max: 125.6 }, device: null },
      success, ...(taskCheck ? { tasks: { done: success ? 2 : 1, of: 2 } } : {}), error: null,
    }
  })
  const result: SimResult = {
    id: 'sim_20261210-policy',
    kind: 'policy',
    model: spec.name,
    task: null,
    where: `the Robot Lab's scene (MuJoCo) on this machine's CPU; the policy at ${m.endpoint}${cpu ? ' on cpu' : ''}`,
    episodes,
    seed,
    state: 'done',
    runs,
    metrics: { episodes, steps: runs.reduce((n, r) => n + r.steps, 0), queries: runs.reduce((n, r) => n + r.answered, 0), failed_queries: 0, holds: runs.reduce((n, r) => n + r.holds, 0) },
    check: taskCheck ? { rule: 'the program’s tasks are done: every object in its target at the end', passed: runs.filter((r) => r.success).length, of: episodes } : null,
    smoke_test: !taskCheck,
    notes: taskCheck ? [] : [SMOKE_NOTE],
    // the path on the box and, as train's SimResult, a URL the browser can open (the mock's: a static file)
    video: '/home/tt-robotics/.tt-robotics/data/sim/sim_20261210-policy/policy-loop.mp4',
    video_url: '/mock/sim/policy-loop.mp4',
    elapsed_s: 12.4,
    error: null,
  }
  const plan: StagePlan[] = [
    { name: 'connect', label: 'Connect to the policy', secs: 0.8, detail: spec.name },
    { name: 'episodes', label: 'Run the closed loop in MuJoCo', secs: 6, count: { total: episodes, unit: 'episodes' } },
    { name: 'video', label: 'Write the video', secs: 1.2, detail: 'policy-loop.mp4' },
  ]
  const total = plan.reduce((s, p) => s + p.secs, 0)
  return startJob2({ kind: 'sim', skillId: null, plan, cli, result: (el) => (el >= total ? (result as unknown as Record<string, unknown>) : null) })
}

/** `tt-robotics.mock.sim = 'unbuilt'`: POST /sim with a served model answers as main does today (train's sim/api.py). */
function simUnbuilt(body: Record<string, unknown>) {
  let mode = ''
  try {
    mode = localStorage.getItem('tt-robotics.mock.sim') ?? ''
  } catch {
    /* no storage */
  }
  if (mode === 'unbuilt' && body.model) throw new MockHttpError(501, 'unsupported', 'A closed loop with a served policy is not in this build yet.', { model: body.model })
}

// ---------------------------------------------------------------------------------------------- routes
type Route = [string, RegExp, (ctx: { m: RegExpMatchArray; url: URL; body: unknown }) => unknown]
const asBody = (b: unknown) => (b && typeof b === 'object' ? (b as Record<string, unknown>) : {})

/** As the robotics mock's `tt-robotics.mock.endpoints = 'models'`: a build that has only the catalog. */
function built(method: string, url: URL) {
  let only = ''
  try {
    only = localStorage.getItem('tt-robotics.mock.endpoints') ?? ''
  } catch {
    /* no storage */
  }
  if (only !== 'models') return
  throw method === 'GET' ? new MockHttpError(404, 'not_found', url.pathname) : new MockHttpError(405, 'bad_request', 'Method Not Allowed')
}

export function integrateRoutes(): Route[] {
  return [
    ['GET', /^\/api\/robotics\/spec$/, ({ url }) => (built('GET', url), policyOf(url.searchParams.get('model')).spec)],
    ['POST', /^\/api\/robotics\/check$/, ({ url, body }) => {
      built('POST', url)
      const b = asBody(body)
      return { job: snapshot2(startCheck(typeof b.model === 'string' ? b.model : null, 'observation' in b && b.observation !== null ? b.observation : undefined)) }
    }],
    ['POST', /^\/api\/robotics\/bench$/, ({ url, body }) => (built('POST', url), { job: snapshot2(startBench(asBody(body))) })],
    // one route for both: a checkpoint plays a training run (train's sim), a model runs the served policy's loop
    ['POST', /^\/api\/robotics\/sim$/, ({ url, body }) => (built('POST', url), typeof asBody(body).checkpoint === 'string' ? playCheckpoint(asBody(body)) : (simUnbuilt(asBody(body)), { job: snapshot2(startSim(asBody(body))) }))],
  ]
}
