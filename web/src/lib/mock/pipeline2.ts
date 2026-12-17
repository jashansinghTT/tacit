// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

// Mock mode: the v2 routes for jobs, pipeline steps, the command preview and the robot v2 API
// (CONTRACT 2 and 3), served by the in-app fake backend (server.ts).
import type { BoxStatus, PipelineStep, Skill } from '../api/types'
import { cancelCommand, logsCommand, render, renderTt, type Rendered } from './commands'
import { cancel2, latest2, list2, log2, snapshot2, startJob2 } from './jobs2'
import { MockHttpError } from './errors'
import { samples } from './data'
import * as robot from './robot2'
import { groupName } from '../box'
import { runningModels } from './robotics'

export { MockHttpError } from './errors'

const notFound = (what: string) => new MockHttpError(404, 'not_found', `${what} not found`)

type Ctx = { m: RegExpMatchArray; url: URL; body: unknown }
export type V2Route = [string, RegExp, (ctx: Ctx) => unknown]

function step(key: string, title: string, description: string, cli: Rendered | null, o: Partial<PipelineStep> & { runs_on: string }): PipelineStep {
  return {
    key,
    title,
    description,
    command: cli?.command ?? null,
    argv: cli?.argv ?? null,
    status: 'idle',
    job_id: null,
    summary: '',
    run: null,
    logs_command: o.job_id ? logsCommand(o.job_id) : null,
    cancel_command: o.job_id ? cancelCommand(o.job_id) : null,
    ...o,
  }
}

// ------------------------------------------------------------------------------------- the box
/** `localStorage['tt-robotics.mock.gr00t']`: 'booting' (what this box showed while chip 3 booted) or 'down'. */
export function mockGr00tMode(): 'up' | 'booting' | 'down' {
  try {
    const v = localStorage.getItem('tt-robotics.mock.gr00t')
    return v === 'booting' || v === 'down' ? v : 'up'
  } catch {
    return 'up'
  }
}

/** `localStorage['tt-robotics.mock.down']`: a group to take down (e.g. 'cohost-speech'), for a required group's outage.
 *  Before `demo up` (robotics 'empty' or 'xvla') it is the one group `serve --stack reference` started (tacit#9). */
export function mockDownGroup(): string | null {
  try {
    return localStorage.getItem('tt-robotics.mock.down')
  } catch {
    return null
  }
}

function flag(key: string) {
  try {
    return localStorage.getItem(key) === '1'
  } catch {
    return false
  }
}

/** The default recipe marks GR00T optional (DECISIONS 22). */
const OPTIONAL_GROUPS = new Set(['gr00t'])

const SERVE_TITLE: Record<string, string> = { 'tt-robotics-vision': 'vision', 'cohost-speech': 'speech', 'gpt-oss-20b': 'gpt-oss-20b', gr00t: 'GR00T N1.7' }

export function boxSteps(box: BoxStatus): PipelineStep[] {
  const setup = step('setup', 'Fetch models and samples', 'Download the MediaPipe hand and pose models and the sample videos, checked against their recorded sha256.', render('setup'), {
    runs_on: 'cpu',
    status: 'done',
    summary: 'MediaPipe models present · 6 of 6 sample videos',
  })
  const serves = box.chips.map((c) => {
    const target = c.served_by?.bundle ?? c.group
    const up = c.models.filter((m) => m.healthy).length
    const argv = (c.serve_command ?? `tt serve ${target} --device-id ${c.id} --detach`).split(' ')
    // the board's state (main: ready, booting, blocked, absent); booting = our container runs, not ready yet
    const booting = c.group === 'gr00t' && mockGr00tMode() === 'booting'
    // a group nobody asked for (`demo up` never ran) is not started; a robotics model may hold its chip (tacit#9)
    const requested = c.requested !== false
    const holder = requested ? undefined : runningModels().find((r) => r.chips.includes(c.id))
    const state = !requested ? (holder ? 'blocked' : 'absent') : up === c.models.length ? 'ready' : booting || up ? 'booting' : 'absent'
    const held = holder ? ` · chip ${c.id} runs ${holder.bundle}` : ''
    return step('serve', `Serve ${SERVE_TITLE[c.group] ?? groupName(c)}`, `${c.models.map((m) => m.name).join(', ')} on chip ${c.id}.`, { command: argv.join(' '), argv }, {
      runs_on: `chip:${c.id}`,
      status: state === 'ready' ? 'done' : state === 'booting' ? 'running' : 'idle',
      summary: !requested ? `Not started${held}` : state === 'ready' ? `${up} of ${c.models.length} answering` : state === 'booting' ? `Booting · ${up} of ${c.models.length} answering` : 'Not serving',
      optional: OPTIONAL_GROUPS.has(c.group),
      state,
      requested,
      held_by: holder?.bundle ?? null,
      group: c.group,
      bundle: target,
      logs_command: renderTt(['model', 'logs', target], { follow: true }).command,
      cancel_command: renderTt(['model', 'stop', target]).command,
    })
  })
  return [setup, ...serves]
}

// ----------------------------------------------------------------------------------- a skill
const ROBOT_TEXT: Record<string, [string, string]> = {
  task: ['Check the task', "Turn the skill's robot program into a simulated task and check that the scripted expert can do it."],
  dataset: ['Build a dataset', 'Generate demonstrations in simulation (MuJoCo, on the CPU) and write them as a LeRobot dataset.'],
  train: ['Train a policy', 'Train a policy on the dataset on the CPU, several seeds, validated on held-out episodes.'],
  eval: ['Evaluate', 'Run the policy on test episodes, in distribution and held out, with 95% intervals.'],
  export: ['Export', 'Write the dataset or the policy for other tools: LeRobot, ROS 2 MCAP or ONNX.'],
  deploy: ['Deploy', 'Serve the policy, check it answers like it did in training, and soak it.'],
}

const JOB_STATUS: Record<string, PipelineStep['status']> = { queued: 'queued', running: 'running', cancelling: 'running', done: 'done', failed: 'failed', cancelled: 'cancelled' }

function skillStep(s: Skill): PipelineStep {
  const job = latest2(s.id, 'process')
  const status: PipelineStep['status'] = job ? (JOB_STATUS[job.status] ?? 'idle') : s.status === 'ready' ? 'done' : 'idle'
  let summary = 'Not processed yet'
  if (s.status === 'ready') summary = `${s.steps.length} steps · 3D check ${s.verification.status}`
  else if (job && (job.status === 'running' || job.status === 'queued')) summary = job.stages.find((x) => x.name === job.stage)?.label ?? 'Queued'
  else if (job && job.status === 'failed') summary = typeof job.error === 'object' && job.error ? job.error.cause : 'Failed'
  else if (job && job.status === 'cancelled') summary = 'Cancelled'
  return step('skill', 'Turn the video into a skill', 'Hands, gaze and parts on chip 0, the steps and the why on chip 2, narration on chip 1.', render('skill process', [s.id]), {
    runs_on: 'chips:0-2',
    status,
    job_id: job?.id ?? null,
    summary,
    run: { method: 'POST', path: `/api/skills/${s.id}/process`, params: {} },
  })
}

export function skillSteps(s: Skill): PipelineStep[] {
  const st = robot.pipelineState(s.id)
  const ready = s.status === 'ready'
  const steps = (['task', 'dataset', 'train', 'eval', 'export', 'deploy'] as const).map((k) => {
    const x = st[k]
    const [title, description] = ROBOT_TEXT[k]
    const cli = x.cli ? render(x.cli.verb, x.cli.args, (x.cli.opts ?? {}) as Record<string, string | number | boolean | null | (string | number)[]>) : null
    // DECISIONS 34: robot steps wait for the processed skill
    if (!ready) return step(k, title, description, cli, { runs_on: x.runs_on, status: 'waiting', summary: 'Needs 01: process the video', run: null })
    return step(k, title, description, cli, { runs_on: x.runs_on, status: x.status as PipelineStep['status'], job_id: x.job_id, summary: x.summary, run: x.run })
  })
  const first = skillStep(s)
  // DECISIONS 29: one run job for what is left, from the first step that is not done (null: start at the
  // beginning). The app offers it before processing too, starting with the skill; this mock only once the
  // skill is processed.
  if (ready) {
    const from = RUN_ORDER.find((k) => st[k].status !== 'done') ?? null
    first.run_all = { ...render('run', [s.id], { preset: 'realistic', from }), run: { method: 'POST', path: `/api/skills/${s.id}/run`, params: { preset: 'realistic', from } } }
  }
  return [first, ...steps]
}

/** The run job's steps after the skill (export and deploy are not part of it). */
const RUN_ORDER = ['task', 'dataset', 'train', 'eval'] as const
const KIND_OF: Record<string, string> = { task: 'task_check', dataset: 'dataset', train: 'train_v2', eval: 'eval' }

/** `POST /api/skills/{id}/run` (DECISIONS 29): the remaining steps as child jobs, chained, under one run job. */
export function runRemaining(s: Skill, body: { preset?: string; from?: string | null }) {
  if (s.status !== 'ready') throw new MockHttpError(409, 'skill_not_ready', 'Process the video first (step 01).')
  const preset = body.preset ?? 'realistic'
  const from = body.from ?? null
  if (from !== null && from !== 'skill' && !(RUN_ORDER as readonly string[]).includes(from)) throw new MockHttpError(400, 'bad_request', `from must be one of skill, task, dataset, train, eval or null, got '${from}'`)
  const busy = list2({ kind: 'run', skill_id: s.id }).find((j) => j.status === 'queued' || j.status === 'running' || j.status === 'cancelling')
  if (busy) throw new MockHttpError(409, 'busy', `a run is already going for ${s.id}: ${busy.id}`, { job_id: busy.id })
  // as the app: every step from `from` (the task, for a processed skill) runs again; the earlier ones are skipped
  const startAt = from === null || from === 'skill' ? 'task' : from
  const todo = RUN_ORDER.slice(RUN_ORDER.indexOf(startAt as (typeof RUN_ORDER)[number]))
  let dsId: string | null = robot.robotOf(s.id).datasets.find((d) => d.status === 'done')?.id ?? null
  let runId: string | null = robot.robotOf(s.id).runs.find((r) => r.status === 'done')?.id ?? null
  if (startAt === 'train' && !dsId) throw new MockHttpError(409, 'not_ready', 'cannot start at train: Build a dataset first', { from, next_step: render('run', [s.id], { from: 'dataset' }).command })
  if (startAt === 'eval' && !runId) throw new MockHttpError(409, 'not_ready', 'cannot start at eval: Train a policy first', { from, next_step: render('run', [s.id], { from: 'train' }).command })
  const st = robot.pipelineState(s.id)
  const stages: { name: string; label: string; secs: number; detail?: string; skip?: string }[] = [{ name: 'skill', label: 'Turn the video into a skill', secs: 0, skip: 'the skill is processed' }]
  for (const k of RUN_ORDER.slice(0, RUN_ORDER.indexOf(startAt as (typeof RUN_ORDER)[number]))) stages.push({ name: k, label: ROBOT_TEXT[k][0], secs: 0, skip: 'done before this run' })
  let t = 0.5
  for (const k of todo) {
    const params = { ...(st[k].run?.params ?? {}), ...(k === 'dataset' ? { preset } : {}), __queued: t }
    let detail = ''
    if (k === 'task') detail = robot.startTaskCheck(s.id, params).job_id
    if (k === 'dataset') {
      const r = robot.startDataset(s.id, params)
      dsId = r.dataset_id
      detail = r.job_id
    }
    if (k === 'train' && dsId) {
      const r = robot.startTrain(dsId, params)!
      runId = r.run_id
      detail = r.job_id
    }
    if (k === 'eval' && runId) detail = robot.startEval({ ...params, skill_id: s.id, target: runId }).job_id
    const secs = robot.stepSecs(KIND_OF[k], params) + 0.5
    stages.push({ name: k, label: ROBOT_TEXT[k][0], secs, detail: `job ${detail}` })
    t += secs
  }
  const cli = render('run', [s.id], { preset, from })
  const job_id = startJob2({ kind: 'run', skillId: s.id, plan: stages, cli, queuedSecs: 0.2 })
  return { job_id, command: cli.command }
}

/** The params a step's CLI takes as options; the rest only go to the API. Mirrors CONTRACT 4. */
const FLAGS: Record<string, string[]> = {
  task: ['episodes'],
  dataset: ['preset', 'episodes', 'source', 'seed'],
  train: ['steps', 'seeds', 'preset', 'policy', 'lr', 'batch', 'dagger'],
  eval: ['episodes', 'baseline'],
  export: ['format'],
  deploy: ['port', 'soak'],
}

/** `POST /api/pipeline/preview` (DECISIONS 25): the step's command with the edited params. */
export function preview(s: Skill, key: string, params: Record<string, unknown>): Rendered & { unrendered: string[]; missing: string[] } | { command: null; argv: null; unrendered: string[]; missing: string[] } {
  if (key === 'skill') return { ...render('skill process', [s.id]), unrendered: [], missing: [] }
  const st = robot.pipelineState(s.id)[key]
  if (!st) throw new MockHttpError(400, 'bad_request', `no step ${key}`)
  if (!st.cli) return { command: null, argv: null, unrendered: [], missing: [key === 'train' || key === 'export' ? 'dataset' : 'run'] }
  const unrendered: string[] = []
  const defaults = st.run?.params ?? {}
  const opts: Record<string, string | number | boolean | null | (string | number)[]> = { ...((st.cli.opts ?? {}) as Record<string, string | number>) }
  let args = st.cli.args
  for (const [k, v] of Object.entries(params)) {
    if (JSON.stringify(v) === JSON.stringify(defaults[k])) continue
    if (key === 'eval' && k === 'target') args = [String(v)]
    else if (key === 'eval' && k === 'splits') opts.split = (v as string[]).map((x) => x.replace('_', '-'))
    else if (key === 'export' && k === 'source') args = [String(v)]
    else if ((FLAGS[key] ?? []).includes(k)) opts[k] = v as string | number | boolean
    else unrendered.push(k)
  }
  return { ...render(st.cli.verb, args, opts), unrendered, missing: [] }
}

// -------------------------------------------------------------------------------------- routes
/** DECISIONS 34: the robot routes refuse a skill whose video has not been processed. */
function processed(s: Skill): Skill {
  if (s.status !== 'ready') throw new MockHttpError(409, 'skill_not_ready', 'Process the video first (step 01).')
  return s
}

export function v2Routes(skillOr404: (id: string) => Skill, box: () => BoxStatus): V2Route[] {
  const body = (b: unknown) => (b ?? {}) as Record<string, unknown>
  return [
    // `localStorage['tt-robotics.mock.nojobs'] = '1'`: a box that has run nothing yet (the Runs empty state)
    ['GET', /^\/api\/jobs$/, ({ url }) => (flag('tt-robotics.mock.nojobs') ? [] : list2(Object.fromEntries(url.searchParams) as Record<string, string> & { limit?: number }))],
    ['GET', /^\/api\/jobs\/([\w-]+)\/log$/, ({ m, url }) => {
      const out = log2(m[1], Number(url.searchParams.get('after') ?? 0), Number(url.searchParams.get('limit') ?? 1000))
      if (!out) throw notFound(`job ${m[1]}`)
      return out
    }],
    ['POST', /^\/api\/jobs\/([\w-]+)\/cancel$/, ({ m }) => {
      const out = cancel2(m[1])
      if (!out) throw notFound(`job ${m[1]}`)
      if (out === 'not_running') throw new MockHttpError(409, 'not_running', `job ${m[1]} already ended`)
      return out
    }],
    ['GET', /^\/api\/jobs\/([\w-]+)$/, ({ m }) => {
      const j = snapshot2(m[1])
      if (!j) throw notFound(`job ${m[1]}`)
      return j
    }],
    ['GET', /^\/api\/pipeline$/, () => boxSteps(box())],
    ['POST', /^\/api\/pipeline\/preview$/, ({ body: b }) => {
      const { skill_id, key, params } = body(b) as { skill_id: string | null; key: string; params: Record<string, unknown> }
      // proposed to the lead: the command New skill is the same as (`tt tacit skill ingest …`)
      if (key === 'ingest') {
        const p = params ?? {}
        if (p.source === 'live') return { command: null, argv: null, unrendered: [], missing: [], note: 'live capture runs in the browser; the CLI ingests a recorded file' }
        // as the backend: an unknown sample is a 404 ("no sample None" when none is given)
        if (p.source === 'sample' && !samples.some((x) => x.id === p.sample_id)) throw new MockHttpError(404, 'not_found', `no sample ${String(p.sample_id ?? 'None')}`)
        const video = p.source === 'sample' ? `~/.tt-robotics/data/samples/${String(p.sample_id).replace(/^smp_/, '')}.mp4` : p.video ? String(p.video) : null
        if (!video) return { command: null, argv: null, unrendered: [], missing: ['video'] }
        return { ...render('skill ingest', [video], { title: (p.title as string) || null, expert: (p.expert as string) || null, consent: Boolean(p.consent) }), unrendered: [], missing: [] }
      }
      if (!skill_id) throw new MockHttpError(400, 'bad_request', 'box steps take no params')
      if (key === 'run') return { ...render('run', [skill_id], { preset: (params?.preset as string) ?? 'realistic' }), unrendered: [], missing: [] }
      // proposed to the lead (ui2): the command an audit is the same as, `tt tacit audit run <skill> <video> [--worker NAME]`
      if (key === 'audit') {
        const video = params?.video ? String(params.video).split(/[\\/]/).pop()! : null
        if (!video) return { command: null, argv: null, unrendered: [], missing: ['video'] }
        return { ...render('audit run', [skill_id, video], { worker: (params?.worker as string) || null }), unrendered: [], missing: [] }
      }
      return preview(skillOr404(skill_id), key, params ?? {})
    }],
    ['GET', /^\/api\/skills\/([\w-]+)\/pipeline$/, ({ m }) => skillSteps(skillOr404(m[1]))],
    ['POST', /^\/api\/skills\/([\w-]+)\/run$/, ({ m, body: b }) => runRemaining(skillOr404(m[1]), body(b) as { preset?: string; from?: string | null })],

    ['GET', /^\/api\/v2\/robot\/datasets\/([\w-]+)$/, ({ m }) => robot.findDataset(m[1])?.d ?? (() => { throw notFound(`dataset ${m[1]}`) })()],
    ['POST', /^\/api\/v2\/robot\/datasets\/([\w-]+)\/train$/, ({ m, body: b }) => robot.startTrain(m[1], body(b)) ?? (() => { throw notFound(`dataset ${m[1]}`) })()],
    ['GET', /^\/api\/v2\/robot\/runs\/([\w-]+)\/metrics$/, ({ m }) => {
      const f = robot.findRun(m[1])
      if (!f) throw notFound(`run ${m[1]}`)
      return { rows: f.t.metrics }
    }],
    ['GET', /^\/api\/v2\/robot\/runs\/([\w-]+)$/, ({ m }) => {
      const f = robot.findRun(m[1])
      if (!f) throw notFound(`run ${m[1]}`)
      const { metrics: _m, ...run } = f.t
      return run
    }],
    ['POST', /^\/api\/v2\/robot\/evals$/, ({ body: b }) => robot.startEval(body(b))],
    ['GET', /^\/api\/v2\/robot\/artifacts\/([\w-]+)\/download$/, ({ m, url }) => {
      const csv = url.searchParams.get('file') === 'episodes.csv' ? robot.episodesCsv(m[1]) : null
      if (!csv) throw notFound(`${url.searchParams.get('file') ?? 'artifact'} of ${m[1]}`)
      return new Response(csv, { headers: { 'Content-Type': 'text/csv; charset=utf-8' } })
    }],
    ['POST', /^\/api\/v2\/robot\/evals\/([\w-]+)\/watch$/, ({ m, body: b }) => robot.startWatch(m[1], body(b))],
    ['GET', /^\/api\/v2\/robot\/evals\/([\w-]+)$/, ({ m }) => robot.findEval(m[1]) ?? (() => { throw notFound(`eval ${m[1]}`) })()],
    ['POST', /^\/api\/v2\/robot\/exports$/, ({ body: b }) => robot.startExport(body(b)) ?? (() => { throw notFound('export source') })()],
    ['GET', /^\/api\/v2\/robot\/exports\/([\w-]+)$/, ({ m }) => robot.findExport(m[1]) ?? (() => { throw notFound(`export ${m[1]}`) })()],
    ['POST', /^\/api\/v2\/robot\/deploy$/, ({ body: b }) => robot.startDeploy(body(b)) ?? (() => { throw notFound('run') })()],
    ['GET', /^\/api\/v2\/robot\/deploy$/, () => robot.currentDeploy()],
    ['POST', /^\/api\/v2\/robot\/deploy\/soak$/, ({ body: b }) => robot.startSoak(body(b))],
    ['DELETE', /^\/api\/v2\/robot\/deploy$/, () => {
      robot.stopDeploy()
      return { ok: true }
    }],
    ['POST', /^\/api\/v2\/robot\/([\w-]+)\/task\/check$/, ({ m, body: b }) => robot.startTaskCheck(processed(skillOr404(m[1])).id, body(b))],
    ['POST', /^\/api\/v2\/robot\/([\w-]+)\/datasets$/, ({ m, body: b }) => robot.startDataset(processed(skillOr404(m[1])).id, body(b))],
    ['GET', /^\/api\/v2\/robot\/([\w-]+)$/, ({ m }) => robot.overview(skillOr404(m[1]).id, skillOr404(m[1]).robot?.program ?? null)],
  ]
}
