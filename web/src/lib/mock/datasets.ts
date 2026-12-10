// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

// Mock mode: the Datasets API (v3 CONTRACT 3, data card: POST /dataset/validate, /dataset/convert → {job}) on the result
// shapes ui proposes in lib/datasets.ts. Two invented datasets, named as examples, cover what 686.1 asks for: a LeRobot
// dataset recorded for the CPU reference policy (it fits that policy, not GR00T), and a ROS 2 bag from a DROID-style
// rig (two cameras and joint states: it fits GR00T N1.7's cameras but not its end-effector state). Converting the bag
// writes a LeRobot copy that validates the same way. Fine-tuning has no backend on Blackhole (686.2): not mocked.
import type { ConvertResult, FieldMapping, ValidationReport } from '../datasets'
import type { FieldProblem, Spec } from '../robotics'
import { MockHttpError } from './errors'
import { renderRobotics } from './commands'
import { snapshot2, startJob2, type StagePlan } from './jobs2'
import { policySpec } from './integrate'

interface Stream {
  source: string
  width: number
  /** for a camera: its frame size */
  wh?: [number, number]
}

interface Dataset {
  format: 'lerobot' | 'rosbag2'
  episodes: number
  frames: number
  fps: number
  /** what each of its streams provides, by the policy field it feeds (`images.*`, `state.*`, `actions.*`), as a real
   *  mapping would say it; streams no policy field names are left over */
  fields: Record<string, Stream>
  extra: Stream[]
  instruction: string | null
}

const BRACKET: Dataset = {
  format: 'lerobot', episodes: 50, frames: 15000, fps: 30,
  fields: {
    'state.obs': { source: 'observation.state', width: 25 },
    'actions.tcp_delta': { source: 'action[0:3]', width: 3 },
    'actions.yaw_delta': { source: 'action[3]', width: 1 },
    'actions.gripper': { source: 'action[4]', width: 1 },
  },
  extra: [],
  instruction: 'task (meta/tasks.jsonl)',
}
// a DROID-style rig: two 16:9 cameras, joint and gripper states and commands, no end-effector pose
const DROID_BAG: Dataset = {
  format: 'rosbag2', episodes: 12, frames: 4320, fps: 15,
  fields: {
    'images.exterior_image_1_left': { source: '/camera/exterior/image_raw', width: 0, wh: [1280, 720] },
    'images.wrist_image_left': { source: '/camera/wrist/image_raw', width: 0, wh: [1280, 720] },
    'state.joint_position': { source: '/joint_states (position)', width: 7 },
    'state.gripper_position': { source: '/gripper/state', width: 1 },
    'actions.joint_position': { source: '/joint_commands', width: 7 },
    'actions.gripper_position': { source: '/gripper/command', width: 1 },
  },
  extra: [],
  instruction: '/task/instruction',
}

const datasets = new Map<string, Dataset>()
function seed() {
  datasets.clear()
  datasets.set('~/datasets/example-pick-bracket-lerobot', BRACKET)
  datasets.set('~/datasets/example-droid-rosbag', DROID_BAG)
}
seed()

const norm = (p: string) => p.trim().replace(/\/+$/, '').replace(/^\/home\/[^/]+/, '~')
const values = (n: number) => `${n} value${n === 1 ? '' : 's'}`

/** Field by field: does the dataset have what the policy's spec asks for, in the right shape? */
function check(spec: Spec, d: Dataset): { mapping: FieldMapping[]; errors: FieldProblem[] } {
  const mapping: FieldMapping[] = []
  const errors: FieldProblem[] = []
  const used = new Set<string>()
  for (const c of spec.cameras) {
    const key = `images.${c.name}`
    const got = d.fields[key]
    if (got) used.add(key)
    const wide = c.canonical_wh ? c.canonical_wh[0] / c.canonical_wh[1] : null
    const sizeOk = !got?.wh || wide == null || Math.abs(got.wh[0] / got.wh[1] - wide) < 0.08
    mapping.push({ spec: key, dataset: got?.source ?? null, ok: Boolean(got) && sizeOk, note: got?.wh ? `${got.wh[0]}×${got.wh[1]}` : null })
    if (!got) errors.push({ field: key, problem: 'missing camera', expected: `${c.frames} frame(s), ${c.size}`, got: 'nothing' })
    else if (!sizeOk) errors.push({ field: key, problem: 'wrong frame size', expected: c.size, got: `${got.wh![0]}×${got.wh![1]}` })
  }
  const groups = (want: Spec['state'], kind: 'state' | 'actions') => {
    for (const g of want) {
      const key = `${kind}.${g.name}`
      const got = d.fields[key]
      if (got) used.add(key)
      const ok = Boolean(got) && got.width === g.width
      mapping.push({ spec: key, dataset: got?.source ?? null, ok, note: got ? values(got.width) : null })
      if (!got) errors.push({ field: key, problem: kind === 'state' ? 'missing state group' : 'missing action group', expected: values(g.width), got: 'nothing' })
      else if (!ok) errors.push({ field: key, problem: kind === 'state' ? 'wrong state width' : 'wrong action width', expected: values(g.width), got: `${got.source}: ${values(got.width)}` })
    }
  }
  groups(spec.state, 'state')
  groups(spec.actions, 'actions')
  if (spec.cameras.length) {
    mapping.push({ spec: 'instruction', dataset: d.instruction, ok: Boolean(d.instruction), note: null })
    if (!d.instruction) errors.push({ field: 'instruction', problem: 'missing instruction', expected: 'a sentence per episode', got: 'nothing' })
  }
  // what the dataset records that this policy does not read
  for (const [key, st] of Object.entries(d.fields)) if (!used.has(key)) mapping.push({ spec: null, dataset: st.source, ok: true, used: false, note: st.wh ? `${st.wh[0]}×${st.wh[1]}` : values(st.width) })
  return { mapping, errors }
}

function startValidate(body: Record<string, unknown>) {
  const path = typeof body.path === 'string' ? body.path : ''
  const model = typeof body.model === 'string' ? body.model : null
  if (!path.trim()) throw new MockHttpError(400, 'bad_request', 'Say which dataset to check (a path on the box).')
  const spec = policySpec(model) // 404 / 503 / 502 as GET /spec, before a job starts
  const d = datasets.get(norm(path))
  const format = typeof body.format === 'string' && body.format ? body.format : null
  const cli = renderRobotics('dataset validate', [path.trim()], { model, format, json: true })
  const plan: StagePlan[] = [
    { name: 'read', label: 'Read the dataset', secs: 1.2, detail: d ? `${d.format === 'lerobot' ? 'LeRobot' : 'ROS 2 bag'}: ${d.episodes} episodes, ${d.frames.toLocaleString()} frames` : undefined },
    { name: 'spec', label: `Read ${model}'s spec`, secs: 0.5, detail: `${spec.contract} contract` },
    { name: 'fields', label: 'Match the fields', secs: 1.2 },
  ]
  if (!d) {
    return startJob2({
      kind: 'dataset', skillId: null, plan, cli,
      fail: { stage: 'read', atFrac: 0.7, card: { cause: `No dataset at ${path.trim()}`, detail: 'Neither a LeRobot dataset (meta/info.json) nor a ROS 2 bag (metadata.yaml) is there.', consequence: 'Nothing was checked.', actions: [{ label: 'Check the path on the box', kind: 'command', command: `ls ${path.trim()}` }] } },
    })
  }
  const { mapping, errors } = check(spec, d)
  const report: ValidationReport = {
    ok: errors.length === 0, path: path.trim(), format: d.format, model: model!, contract: spec.contract, episodes: d.episodes, frames: d.frames, fps: d.fps, mapping, errors,
    notes: spec.contract === 'reduced' ? ['The policy is read through an adapter: its spec is approximate.'] : [],
  }
  const total = plan.reduce((s, p) => s + p.secs, 0)
  if (report.ok) return startJob2({ kind: 'dataset', skillId: null, plan, cli, result: (el) => (el >= total ? (report as unknown as Record<string, unknown>) : null) })
  // `dataset validate` exits 1 on a mismatch; the job fails and its result names the fields
  const at = plan[0].secs + plan[1].secs + plan[2].secs * 0.9
  return startJob2({
    kind: 'dataset', skillId: null, plan, cli,
    fail: { stage: 'fields', atFrac: 0.9, card: { cause: `The dataset does not fit ${model}: ${errors.length} field${errors.length === 1 ? '' : 's'}`, evidence: errors.map((e) => `${e.field}: ${e.problem}`).join('; '), consequence: 'Fine-tuning on it as it is would fail at these fields.' }, lines: errors.map((e) => ({ level: 'error', text: `  ${e.field}: ${e.problem} (expected ${e.expected}, got ${e.got})` })) },
    result: (el) => (el >= at ? (report as unknown as Record<string, unknown>) : null),
  })
}

function startConvert(body: Record<string, unknown>) {
  const src = typeof body.src === 'string' ? body.src.trim() : ''
  const to = body.to === 'rosbag2' ? 'rosbag2' : 'lerobot'
  const d = datasets.get(norm(src))
  if (!src) throw new MockHttpError(400, 'bad_request', 'Say which dataset to convert (a path on the box).')
  const dst = typeof body.dst === 'string' && body.dst.trim() ? body.dst.trim() : `${src.replace(/\/+$/, '')}-${to}`
  const cli = renderRobotics('dataset convert', [src], { to, out: typeof body.dst === 'string' && body.dst.trim() ? dst : null, json: true })
  if (!d) {
    return startJob2({ kind: 'dataset', skillId: null, plan: [{ name: 'read', label: 'Read the source', secs: 1 }], cli, fail: { stage: 'read', atFrac: 0.7, card: { cause: `No dataset at ${src}`, detail: 'Neither a LeRobot dataset nor a ROS 2 bag is there.', consequence: 'Nothing was written.' } } })
  }
  if (d.format === to) throw new MockHttpError(400, 'bad_request', `${src} is a ${to === 'lerobot' ? 'LeRobot dataset' : 'ROS 2 bag'} already.`)
  const result: ConvertResult = { ok: true, src, dst, from: d.format, to, episodes: d.episodes, frames: d.frames, notes: to === 'lerobot' ? ['Images are written as MP4 per camera; state and actions as parquet columns.'] : [] }
  const plan: StagePlan[] = [
    { name: 'read', label: 'Read the source', secs: 1, detail: `${d.episodes} episodes` },
    { name: 'write', label: `Write ${to === 'lerobot' ? 'LeRobot' : 'the bag'}`, secs: 4, count: { total: d.episodes, unit: 'episodes' } },
    { name: 'meta', label: 'Write its metadata', secs: 0.6, detail: to === 'lerobot' ? 'meta/info.json' : 'metadata.yaml' },
  ]
  const total = plan.reduce((s, p) => s + p.secs, 0)
  return startJob2({ kind: 'dataset', skillId: null, plan, cli, result: (el) => (el >= total ? (result as unknown as Record<string, unknown>) : null), onDone: () => datasets.set(norm(dst), { ...d, format: to }) })
}

// ---------------------------------------------------------------------------------------------- routes
type Route = [string, RegExp, (ctx: { m: RegExpMatchArray; url: URL; body: unknown }) => unknown]
const asBody = (b: unknown) => (b && typeof b === 'object' ? (b as Record<string, unknown>) : {})

/** As the robotics mock's `tt-robotics.mock.endpoints = 'models'`: a build that has only the catalog. */
function built(url: URL) {
  let only = ''
  try {
    only = localStorage.getItem('tt-robotics.mock.endpoints') ?? ''
  } catch {
    /* no storage */
  }
  if (only === 'models') throw new MockHttpError(405, 'bad_request', `Method Not Allowed: ${url.pathname}`)
}

const started = (id: string) => {
  const job = snapshot2(id)!
  return { job, command: job.cli }
}

export function dataRoutes(): Route[] {
  return [
    ['POST', /^\/api\/robotics\/dataset\/validate$/, ({ url, body }) => (built(url), started(startValidate(asBody(body))))],
    ['POST', /^\/api\/robotics\/dataset\/convert$/, ({ url, body }) => (built(url), started(startConvert(asBody(body))))],
  ]
}

/** Tests: back to the two example datasets. */
export function resetData() {
  seed()
}
