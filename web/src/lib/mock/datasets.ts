// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

// Mock mode: the Datasets API as the data card built it (v3 CONTRACT 2-3, `robotics/data/api.py`): POST
// /dataset/validate and /dataset/convert → {job, command}, GET /finetune. Its reports follow data's own (evidence/data/
// 686-human-raw.txt): a fitting dataset is a done job with a ValidationReport; one that does not fit fails the job with
// the command's card ("N fields of the dataset do not fit NAME", one detail line per field) and `result: {}`, as core's
// runner keeps a failed command's result. Two invented datasets, named as examples: a LeRobot dataset recorded for the
// CPU reference policy (it fits it) and a ROS 2 bag from a DROID-style rig (it fits GR00T N1.7's cameras and joints,
// not its end-effector pose). Paths are on the box: absolute or from ~, which the API expands.
import type { ConvertResult, Dataset, DataFieldError, Family, FieldRow, Stream, ValidationReport } from '../datasets'
import type { Spec } from '../robotics'
import { failedResult, MockHttpError } from './errors'
import { renderRobotics } from './commands'
import { snapshot2, startJob2, type StagePlan } from './jobs2'
import { policySpec, recordedSpec } from './integrate'

const HOME = '/home/tt-robotics'
const expand = (p: string) => p.trim().replace(/\/+$/, '').replace(/^~(?=\/|$)/, HOME)

const stream = (kind: Stream['kind'], key: string, name: string, width: number | null, fps: number, extra: Partial<Stream> = {}): Stream => ({
  key, kind, name, width, height: null, start: null, end: null, encoding: kind === 'camera' ? 'video' : null, fps, source: key, ...extra,
})

function doc(path: string, d: Omit<Dataset, 'path' | 'summary' | 'problems' | 'ignored'>): Dataset {
  const what = d.format === 'lerobot' ? `LeRobot ${d.version}` : 'ROS 2 bag (MCAP)'
  const summary = `${what}: ${d.episodes} episode${d.episodes === 1 ? '' : 's'}, ${d.frames.toLocaleString('en-US')} frames, ${d.fps} fps`
  return { path, summary, ...d, problems: [], ignored: [] }
}

const BRACKET = (path: string) =>
  doc(path, {
    format: 'lerobot', version: 'v3.0', episodes: 50, frames: 15000, fps: 30, layout: 'feature names',
    cameras: [],
    state: [stream('state', 'observation.state.obs', 'obs', 25, 30)],
    actions: [stream('action', 'action.tcp_delta', 'tcp_delta', 3, 30), stream('action', 'action.yaw_delta', 'yaw_delta', 1, 30), stream('action', 'action.gripper', 'gripper', 1, 30)],
    tasks: { count: 1, examples: ['pick the bracket and place it on the fixture'], longest_chars: 44 },
  })

// a DROID-style rig: two 16:9 cameras, joint and gripper states and commands, no end-effector pose
const DROID_TOPICS = {
  cameras: [['/exterior_image_1_left/image_raw/compressed', 'exterior_image_1_left'], ['/wrist_image_left/image_raw/compressed', 'wrist_image_left']],
  state: [['/observation/state/joint_position', 'joint_position', 7], ['/observation/state/gripper_position', 'gripper_position', 1]],
  actions: [['/action/joint_position', 'joint_position', 7], ['/action/gripper_position', 'gripper_position', 1]],
} as const
const DROID = (path: string, lerobot: boolean) => {
  // as data's convert names them: a camera by its topic's first segment, a vector by its last
  const key = (k: string, kind: string) => {
    const parts = k.split('/').filter(Boolean)
    return lerobot ? `${kind === 'camera' ? 'observation.images' : kind === 'state' ? 'observation.state' : 'action'}.${kind === 'camera' ? parts[0] : parts[parts.length - 1]}` : k
  }
  return doc(path, {
    format: lerobot ? 'lerobot' : 'ros2', version: lerobot ? 'v3.0' : null, episodes: 12, frames: 4320, fps: 15, layout: lerobot ? 'feature names' : 'topic names',
    cameras: DROID_TOPICS.cameras.map(([k, n]) => stream('camera', key(k, 'camera'), n, 1280, 15, { height: 720, encoding: lerobot ? 'video' : 'sensor_msgs/msg/CompressedImage' })),
    state: DROID_TOPICS.state.map(([k, n, w]) => stream('state', key(k, 'state'), n, w, 15)),
    actions: DROID_TOPICS.actions.map(([k, n, w]) => stream('action', key(k, 'action'), n, w, 15)),
    tasks: { count: 3, examples: ['put the marker in the cup', 'open the drawer', 'wipe the table'], longest_chars: 25 },
  })
}

/** What is on the box: path -> its dataset. */
const datasets = new Map<string, Dataset>()
function seed() {
  datasets.clear()
  for (const [p, d] of [
    ['~/datasets/example-pick-bracket-lerobot', BRACKET],
    ['~/datasets/example-droid-rosbag', (x: string) => DROID(x, false)],
  ] as const)
    datasets.set(expand(p), d(expand(p)))
}
seed()

const values = (n: number, perStep = false) => `${n} value${n === 1 ? '' : 's'}${perStep ? ' per step' : ''}`

/** data's validate, field by field: each policy field, the stream it pairs with by name, and what does not fit. */
function validate(spec: Spec, d: Dataset): { fields: FieldRow[]; errors: DataFieldError[]; unused: string[] } {
  const fields: FieldRow[] = []
  const errors: DataFieldError[] = []
  const used = new Set<string>()
  const list = (xs: Stream[]) => xs.map((s) => (s.kind === 'camera' ? s.key : `${s.key} (${s.width})`)).join(', ')
  for (const c of spec.cameras) {
    const s = d.cameras.find((x) => x.name === c.name)
    const field = `images.${c.name}`
    if (s) used.add(s.key)
    const wide = c.canonical_wh ? c.canonical_wh[0] / c.canonical_wh[1] : null
    const sizeOk = !s?.width || !s.height || wide == null || Math.abs(s.width / s.height - wide) < 0.08
    fields.push({ field, ok: Boolean(s) && sizeOk, expected: `${c.frames} frame${c.frames === 1 ? '' : 's'}; ${c.size}`, found: s ? `${s.key}: ${s.width}x${s.height} image` : 'nothing', source: s?.key ?? null, paired: s ? 'name' : null })
    if (!s) errors.push({ field, problem: 'missing camera', expected: `${c.frames} frame(s)`, got: `nothing named ${c.name} (the dataset's cameras: ${list(d.cameras) || 'none'})` })
    else if (!sizeOk) errors.push({ field, problem: 'wrong frame size', expected: c.size, got: `${s.width}x${s.height}` })
  }
  const groups = (want: Spec['state'], have: Stream[], kind: 'state' | 'action') => {
    for (const g of want) {
      const s = have.find((x) => x.name === g.name)
      const field = `${kind === 'state' ? 'state' : 'actions'}.${g.name}`
      if (s) used.add(s.key)
      const ok = Boolean(s) && s!.width === g.width
      fields.push({ field, ok, expected: values(g.width, kind === 'action'), found: s ? `${s.key}: ${values(s.width ?? 0)}` : 'nothing', source: s?.key ?? null, paired: s ? 'name' : null })
      // data's FieldError says "N values" for any N (its field rows use the singular)
      if (!s) errors.push({ field, problem: `missing ${kind} group`, expected: `${g.width} values`, got: `nothing named ${g.name} (the dataset's ${kind} vectors: ${list(have) || 'none'})` })
      else if (!ok) errors.push({ field, problem: `wrong ${kind} width`, expected: g.width, got: s.width })
    }
  }
  groups(spec.state, d.state, 'state')
  if (spec.instruction) {
    const ok = d.tasks.count > 0
    fields.push({ field: 'instruction', ok, expected: `a task string${spec.instruction.max_chars ? `, at most ${spec.instruction.max_chars.toLocaleString('en-US')} characters` : ''}`, found: ok ? `${d.tasks.count} task string${d.tasks.count === 1 ? '' : 's'}, the longest ${d.tasks.longest_chars} characters` : 'nothing', source: null, paired: null })
    if (!ok) errors.push({ field: 'instruction', problem: 'missing instruction', expected: 'a sentence', got: 'nothing' })
  }
  groups(spec.actions, d.actions, 'action')
  const unused = [...d.cameras, ...d.state, ...d.actions].map((s) => s.key).filter((k) => !used.has(k))
  return { fields, errors, unused }
}

const bad = (status: number, code: string, message: string, detail: Record<string, unknown> = {}) => new MockHttpError(status, code, message, detail)

/** As the API refuses before a job: no path, a relative one, nothing there. */
function onBox(value: unknown, what: string): string {
  const raw = typeof value === 'string' ? value.trim() : ''
  if (!raw) throw bad(400, 'bad_request', `Give the ${what}'s path.`)
  if (!raw.startsWith('/') && !raw.startsWith('~')) throw bad(400, 'bad_request', `The ${what}'s path must be absolute or start with ~ (got '${raw}').`)
  return expand(raw)
}

function startValidate(body: Record<string, unknown>) {
  const path = onBox(body.path, 'dataset')
  const d = datasets.get(path)
  if (!d) throw bad(404, 'not_found', `No dataset at ${path}.`)
  const model = typeof body.model === 'string' && body.model ? body.model : null
  const specPath = typeof body.spec === 'string' && body.spec.trim() ? onBox(body.spec, 'spec') : null
  if (model && specPath) throw bad(400, 'bad_request', 'Give model or spec, not both.')
  // a served policy's spec (404 no_policy / 503 / 502 as GET /spec, before a job), or one recorded on disk
  const spec = specPath ? recordedSpec(specPath) : policySpec(model)
  if (!spec) throw bad(404, 'not_found', `No spec at ${specPath}.`)
  const cli = renderRobotics('dataset validate', [path], { model, spec: specPath })
  const plan: StagePlan[] = [
    { name: 'read', label: `Read ${path.split('/').pop()}`, secs: 1.2, detail: d.summary },
    { name: 'spec', label: `Read ${spec.name}'s /info`, secs: 0.5, detail: `${spec.contract} contract` },
    { name: 'fields', label: 'Pair the fields', secs: 1.2 },
  ]
  const { fields, errors, unused } = validate(spec, d)
  const report: ValidationReport = {
    ok: errors.length === 0,
    command: cli.command,
    dataset: d,
    policy: { model: spec.model, name: spec.name, url: spec.url, contract: spec.contract, takes: takes(spec) },
    fields,
    errors,
    unused,
    notes: spec.contract === 'reduced' ? ['The policy is read through an adapter: its spec is approximate.'] : [],
  }
  const total = plan.reduce((s, p) => s + p.secs, 0)
  if (report.ok) return startJob2({ kind: 'validate', skillId: null, plan, cli, result: (el) => (el >= total ? (report as unknown as Record<string, unknown>) : null) })
  // exit 1: the job fails with the command's card and keeps its report as the result (core 23e769f; {} before it)
  const first = errors.find((e) => e.problem.startsWith('missing'))
  return startJob2({
    kind: 'validate',
    skillId: null,
    plan,
    cli,
    fail: {
      stage: 'fields',
      atFrac: 0.9,
      card: {
        cause: `${errors.length} field${errors.length === 1 ? '' : 's'} of the dataset do${errors.length === 1 ? 'es' : ''} not fit ${spec.name}`,
        detail: errors.map((e) => `${e.field}: ${e.problem}; expected ${e.expected}; got ${e.got}`).join('\n'),
        evidence: '',
        consequence: '',
        actions: [
          ...(first ? [{ label: `A field named differently in the dataset: ${cli.command} --map ${first.field}=KEY`, kind: 'command' as const }] : []),
          { label: `What the policy takes: ${specPath ? renderRobotics('spec', [], { recorded: specPath }).command : renderRobotics('spec', [model]).command}`, kind: 'command' as const },
        ],
      },
      lines: [{ level: 'error', text: `✗ ${errors.length} fields of the dataset do not fit ${spec.name}` }],
    },
    result: () => failedResult({ ...report, error: { cause: `${errors.length} fields of the dataset do not fit ${spec.name}` } } as unknown as Record<string, unknown>),
  })
}

/** policy's one-line summary of what a spec takes and returns. */
function takes(s: Spec): string {
  const cams = s.cameras.length ? `${s.cameras.length} camera${s.cameras.length === 1 ? '' : 's'}, ` : ''
  return `${cams}${s.state.length} state group${s.state.length === 1 ? '' : 's'}${s.instruction ? ' and an instruction' : ''}; returns ${s.actions.length} action group${s.actions.length === 1 ? '' : 's'} x ${s.horizon ?? 1} steps`
}

const TO = ['lerobot', 'lerobot-v21', 'mcap'] as const

function startConvert(body: Record<string, unknown>) {
  const to = String(body.to ?? '')
  if (!(TO as readonly string[]).includes(to)) throw bad(400, 'bad_request', `to is one of ${TO.join(', ')} (got '${to}').`)
  const src = onBox(body.src, 'dataset')
  const d = datasets.get(src)
  if (!d) throw bad(404, 'not_found', `No dataset at ${src}.`)
  const dst = typeof body.dst === 'string' && body.dst.trim() ? onBox(body.dst, 'destination') : `${src}-${to}`
  if (datasets.has(dst)) throw bad(409, 'exists', `${dst} exists and is not empty.`, { dst, next_step: 'Name a new directory as dst.' })
  const cli = renderRobotics('dataset convert', [src, dst], { to })
  const lerobot = to !== 'mcap'
  const copy: Dataset = d.format === 'ros2' && lerobot ? DROID(dst, true) : { ...d, path: dst }
  if (to === 'lerobot-v21') Object.assign(copy, { version: 'v2.1', summary: copy.summary.replace('v3.0', 'v2.1') })
  const names = Object.fromEntries([...d.cameras, ...d.state, ...d.actions].map((s, i) => [s.key, [...copy.cameras, ...copy.state, ...copy.actions][i]?.key ?? s.key]))
  const result: ConvertResult = {
    ok: true, to, src: d, dst: copy, episodes: d.episodes, frames: d.frames, dropped: 0, problems: [], names, elapsed_s: 6.2, notes: [],
    command: cli.command, next: renderRobotics('dataset validate', [dst], { model: 'MODEL' }).command,
  }
  const plan: StagePlan[] = [
    { name: 'read', label: `Read ${src.split('/').pop()}`, secs: 1, detail: d.summary },
    { name: 'write', label: `Convert to ${to}`, secs: 4, count: { total: d.episodes, unit: 'episodes' } },
    { name: 'check', label: 'Read the copy back', secs: 0.6, detail: copy.summary },
  ]
  const total = plan.reduce((s, p) => s + p.secs, 0)
  return startJob2({ kind: 'convert', skillId: null, plan, cli, result: (el) => (el >= total ? (result as unknown as Record<string, unknown>) : null), onDone: () => datasets.set(dst, copy) })
}

// `tt robotics finetune --list --json` on main (2026-12-10 21:16 UTC)
const WHY_NOT =
  'No framework fine-tunes a vision-language-action policy on Tenstorrent hardware yet: it needs the model’s backward pass and an optimizer on the chips, and a checkpoint its bundle can serve. Hyunggi Chang, who ported these bundles, plans one for Q1 2027.'
const FAMILIES: Family[] = [
  {
    name: 'GR00T N1.x', models: ['changh95/GR00T-N1.5-3B-p150', 'changh95/GR00T-N1.6-3B-p150', 'changh95/GR00T-N1.7-3B-p150'], params_b: 3,
    needs: 'About 3B parameters: a full fine-tune with AdamW keeps about 16 bytes per parameter (weights, gradients, two moments), about 48 GB before activations, so at least 2 Blackhole chips (32 GB each) with the model split across them; tuning only the action head and its projector, as GR00T’s fine-tuning script does by default (the vision-language backbone frozen), needs far less. An estimate, not a measurement.',
    meanwhile: 'Fine-tune with NVIDIA’s Isaac GR00T code on a GPU host; serving that checkpoint here needs the bundle rebuilt from it by its author.',
    available: false, backend: null, framework: null, why_not: WHY_NOT,
  },
  {
    name: 'X-VLA', models: ['changh95/xvla-base-p150'], params_b: 0.9,
    needs: 'About 0.9B parameters: a full fine-tune with AdamW keeps about 16 bytes per parameter (weights, gradients, two moments), about 14 GB before activations, within one Blackhole chip’s 32 GB. An estimate, not a measurement.',
    meanwhile: 'Fine-tune where X-VLA’s training code runs (LeRobot, on a GPU host); serving that checkpoint here needs the bundle rebuilt from it by its author.',
    available: false, backend: null, framework: null, why_not: WHY_NOT,
  },
  {
    name: 'RLDX-1', models: ['changh95/RLDX-1-PT-p150', 'changh95/RLDX-1-PT-IMG-p150'], params_b: null,
    needs: 'Not estimated: its size is not recorded here.', meanwhile: 'Ask the bundle’s author how it was trained.',
    available: false, backend: null, framework: null, why_not: WHY_NOT,
  },
]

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

const started = (id: string) => {
  const job = snapshot2(id)!
  return { job, command: job.cli }
}

export function dataRoutes(): Route[] {
  return [
    ['POST', /^\/api\/robotics\/dataset\/validate$/, ({ url, body }) => (built('POST', url), started(startValidate(asBody(body))))],
    ['POST', /^\/api\/robotics\/dataset\/convert$/, ({ url, body }) => (built('POST', url), started(startConvert(asBody(body))))],
    ['GET', /^\/api\/robotics\/finetune$/, ({ url }) => (built('GET', url), { families: FAMILIES, why_not: WHY_NOT, command: renderRobotics('finetune', [], { list: true }).command })],
  ]
}

/** Tests: back to the two example datasets. */
export function resetData() {
  seed()
}
