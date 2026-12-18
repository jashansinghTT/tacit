// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

// Mock mode: the Robotics section's API (v3 CONTRACT 2 and 3, `/api/robotics/*`). The seeded box is this
// QuietBox 2 as the v3 team found it: the reference stack on chips 0-2 (the vision and speech co-hosts and
// gpt-oss), GR00T N1.7 on chip 3 stuck starting, and the CPU reference policy server. Serve and stop are
// jobs on the shared mock job engine, so their logs, failure cards and Runs entries work like any other.
//
// Switches, in localStorage before the page loads:
//   tt-robotics.mock.robotics = 'empty'  nothing robotics runs (and the reference app is down: `demo up` never ran,
//                                          so the Box page says the reference app's models are not started, tacit#9)
//   tt-robotics.mock.robotics = 'xvla'   only X-VLA, served with `tt robotics serve` on chip 0; `demo up` never ran
//                                          (tacit#9: the vision group's chip runs it, none of the reference app's models
//                                          is down; the app itself runs). With `tt-robotics.mock.down` = a group, that
//                                          group alone was asked for (`serve --stack reference`) and is down
//   tt-robotics.mock.robotics = 'ready'  GR00T N1.7 answers instead of hanging at start
//   tt-robotics.mock.robotics = 'reference' only the reference stack runs (chips 0-2), as `demo up` leaves a box:
//                                          a newcomer's box for the first screen (chip 3 free)
//   tt-robotics.mock.catalog = 'stale'   tt's catalog failed just now: the rows are an older copy
//   tt-robotics.mock.catalog = 'down'    tt's catalog failed and there is no copy (502 catalog_unavailable)
//   tt-robotics.mock.endpoints = 'models' only GET /models exists, as on main before core's next slices: the rest
//                                          answer as the backend's catch-all does (GET 404 with the path, POST 405)
//   tt-robotics.mock.round2 = 'absent'   a backend before round 2's reads: no GET /serve/preflight, no GET /first (404,
//                                          and /openapi.json does not list them)
//   tt-robotics.mock.foreign = '3'       a process tt did not start (tt-lab, as v3 D42 warns) holds chip 3 after
//                                          whatever runs there stops; the page names it and does not stop it
import { chipsLabel, type AppInfo, type FirstScreen, type Health, type ModelRow, type Preflight, type PreflightHolder, type RunningModel, type StackInfo, type StackInstance } from '../robotics'
import { MockHttpError } from './errors'
import { renderRobotics, renderTt, type Rendered } from './commands'
import { snapshot2, startJob2, type StagePlan } from './jobs2'

const setting = (key: string) => {
  try {
    return localStorage.getItem(key) ?? ''
  } catch {
    return ''
  }
}
const scenario = () => setting('tt-robotics.mock.robotics')

const CHIPS = [0, 1, 2, 3]

// ------------------------------------------------------------------------------------------- catalog
type Seed = Omit<ModelRow, 'command'>

// `tt robotics list --json` on this box (evidence/core/675-human.txt; on disk as at 18:56 UTC): every changh95 bundle is verified
// in tt's catalog, sizes only for what is on disk, this tt has no pipeline_tag (filter "known ids"), and --all adds
// no robotics row. One row is invented, and says so, so the mock can show tt's confirmation for an unverified bundle.
const CATALOG: Seed[] = [
  { id: 'changh95/GR00T-N1.5-3B-p150', name: 'GR00T N1.5 3B', role: 'policy', hardware: ['p150'], runs_here: true, cached: true, verified: true, source: 'HuggingFace', size_gb: 5.4 },
  { id: 'changh95/GR00T-N1.6-3B-p150', name: 'GR00T N1.6 3B', role: 'policy', hardware: ['p150'], runs_here: true, cached: true, verified: true, source: 'HuggingFace', size_gb: 6.6 },
  { id: 'changh95/GR00T-N1.7-3B-p150', name: 'GR00T N1.7 3B', role: 'policy', hardware: ['p150'], runs_here: true, cached: true, verified: true, source: 'HuggingFace', size_gb: 6.9 },
  { id: 'changh95/RLDX-1-PT-IMG-p150', name: 'RLDX 1 PT IMG', role: 'policy', hardware: ['p150'], runs_here: true, cached: false, verified: true, source: 'HuggingFace', size_gb: null },
  { id: 'changh95/RLDX-1-PT-p150', name: 'RLDX 1 PT', role: 'policy', hardware: ['p150'], runs_here: true, cached: false, verified: true, source: 'HuggingFace', size_gb: null },
  { id: 'changh95/xvla-base-p150', name: 'xvla base', role: 'policy', hardware: ['p150'], runs_here: true, cached: true, verified: true, source: 'HuggingFace', size_gb: 3.5 },
  { id: 'mock-only/unverified-example-p150', name: 'Unverified example (mock only)', role: 'policy', hardware: ['p150'], runs_here: true, cached: false, verified: false, source: 'HuggingFace', size_gb: 3.2 },
  { id: 'changh95/hamer-p150', name: 'HaMeR', role: 'perception', hardware: ['p150'], runs_here: true, cached: true, verified: true, source: 'HuggingFace', size_gb: 2.7 },
  { id: 'changh95/gaze-lle-p150', name: 'Gaze-LLE', role: 'perception', hardware: ['p150'], runs_here: true, cached: true, verified: true, source: 'HuggingFace', size_gb: 0.4 },
  { id: 'changh95/rf-detr-p150', name: 'RF-DETR', role: 'perception', hardware: ['p150'], runs_here: true, cached: true, verified: true, source: 'HuggingFace', size_gb: 0.1 },
  { id: 'changh95/vggt-1b-p150', name: 'VGGT-1B', role: 'perception', hardware: ['p150'], runs_here: true, cached: true, verified: true, source: 'HuggingFace', size_gb: 5.0 },
  { id: 'jashansinghTT/cohost-speech-blackhole', name: 'Whisper large-v3 (Speech co-host)', role: 'perception', hardware: ['p150'], runs_here: true, cached: true, verified: false, source: 'HuggingFace', size_gb: 11.0 },
]

const row = (s: Seed): ModelRow => ({ ...s, command: renderRobotics('serve', [s.id]).command })
const byId = (id: string) => CATALOG.find((s) => s.id === id)

// ----------------------------------------------------------------------------------------- running
interface Live {
  row: Omit<RunningModel, 'uptime_s' | 'commands' | 'health'> & { health: Health }
  /** performance.now() at start, so uptime grows. */
  since: number
  /** Seconds after `since` until a starting model answers (null: it never does). */
  readyAfter?: number | null
}

const live = new Map<string, Live>()
const now = () => performance.now()
const ago = (s: number) => now() - s * 1000

function add(r: Live['row'], upSecs: number, readyAfter?: number | null) {
  live.set(r.name, { row: r, since: ago(upSecs), readyAfter })
}

function seed() {
  live.clear()
  if (scenario() === 'empty') return
  if (scenario() === 'xvla') {
    add({ name: 'xvla-base-p150', model: 'changh95/xvla-base-p150', role: 'policy', group: null, chips: [0], endpoint: 'http://127.0.0.1:20000', health: 'ready', why: 'answers', container: 'tt-model-xvla-base-p150-default', stack: null, started_by: 'tt', bundle: 'changh95/xvla-base-p150' }, 2 * 60)
    return
  }
  const up = 5 * 3600 + 21 * 60
  // as core's status reads this box (evidence: GET /api/robotics/status at 19:25 and 20:42 UTC): a co-host member's
  // `model` is its model's name and its `bundle` the co-host's, the reference stack's other models have no role, and
  // tt served them (started_by "tt"). (On the box the vision co-host's container label still says tacit/cohost-vision;
  // the stack file and the contract name it tt-robotics/cohost-vision, as here.)
  const vision = { group: 'vision', chips: [0], container: 'tt-model-cohost-vision-p150', stack: 'reference', started_by: 'tt', bundle: 'tt-robotics/cohost-vision' }
  add({ name: 'hamer', model: 'HaMeR', role: 'perception', endpoint: 'http://127.0.0.1:21000', health: 'ready', why: 'answers', ...vision }, up)
  add({ name: 'gaze', model: 'Gaze-LLE', role: 'perception', endpoint: 'http://127.0.0.1:21001', health: 'busy', why: 'a check timed out; it answered 40 s ago', ...vision }, up)
  add({ name: 'rfdetr', model: 'RF-DETR', role: 'perception', endpoint: 'http://127.0.0.1:21002', health: 'ready', why: 'answers', ...vision }, up)
  add({ name: 'vggt', model: 'VGGT-1B', role: 'perception', endpoint: 'http://127.0.0.1:21003', health: 'ready', why: 'answers', ...vision }, up)
  const speech = { group: 'speech', chips: [1], container: 'tt-model-cohost-speech-blackhole-p150', stack: 'reference', started_by: 'tt', bundle: 'jashansinghTT/cohost-speech-blackhole' }
  add({ name: 'whisper', model: 'Whisper large-v3', role: 'perception', endpoint: 'http://127.0.0.1:21010', health: 'ready', why: 'answers', ...speech }, up)
  add({ name: 's2pro', model: 'S2 Pro', role: null, endpoint: 'http://127.0.0.1:21011', health: 'ready', why: 'answers', ...speech }, up)
  add({ name: 'music3', model: 'MiniMax Music 3', role: null, endpoint: 'http://127.0.0.1:21012', health: 'ready', why: 'answers', ...speech }, up)
  add({ name: 'llm', model: 'jashansinghTT/gpt-oss-20b-blackhole-fast', role: null, group: null, chips: [2], endpoint: 'http://127.0.0.1:21020/v1', health: 'ready', why: 'answers', container: 'tt-model-gpt-oss-20b-blackhole-fast-p150', stack: 'reference', started_by: 'tt', bundle: 'jashansinghTT/gpt-oss-20b-blackhole-fast' }, up)
  if (scenario() === 'reference') return
  // GR00T N1.7 hangs at start on this box (v2 DECISIONS 37), unless the scenario says otherwise
  add(
    { name: 'gr00t', model: 'changh95/GR00T-N1.7-3B-p150', role: 'policy', group: null, chips: [3], endpoint: 'http://127.0.0.1:21030', health: 'starting', why: 'has not answered since its container started', container: 'tt-model-gr00t-n1.7-3b-p150-default', stack: null, started_by: 'tt', bundle: 'changh95/GR00T-N1.7-3B-p150' },
    up,
    scenario() === 'ready' ? 0 : null,
  )
  add({ name: 'reference-policy', model: 'tt-robotics/reference-policy', role: 'policy', group: null, chips: [], endpoint: 'http://127.0.0.1:21040', health: 'ready', why: 'answers', container: null, stack: null, started_by: 'tt-robotics', bundle: 'tt-robotics/reference-policy' }, 40 * 60)
}
seed()

function snapshot(l: Live): RunningModel {
  const up = (now() - l.since) / 1000
  let health = l.row.health
  if (health === 'starting' && l.readyAfter != null && up >= l.readyAfter) health = 'ready'
  return {
    ...l.row,
    health,
    uptime_s: Math.round(up),
    why: health === l.row.health ? l.row.why : 'answers',
    // a co-host member's commands name its co-host (core: they stop together)
    commands: { logs: renderRobotics('logs', [l.row.group ?? l.row.name]).command, stop: renderRobotics('stop', [l.row.group ?? l.row.name]).command },
  }
}

const running = () => [...live.values()].map(snapshot)

/** Everything running now (the Train mock reads who holds each chip from it). */
export const runningModels = () => running()

/** Whether `demo up` ran (the Box page's groups were asked for): not in the 'empty' and 'xvla' scenarios (tacit#9). */
export const referenceStarted = () => !['empty', 'xvla'].includes(scenario())

/** One running model by name, as `status` reports it (the Integrate mock resolves `model` with it). */
export const runningModel = (name: string) => {
  const l = live.get(name)
  return l ? snapshot(l) : undefined
}

function app(): AppInfo {
  if (scenario() === 'empty') return { running: false, url: null, version: null, command: renderRobotics('demo status').command }
  return { running: true, url: 'http://127.0.0.1:8710', version: '3.0.0.dev0', command: renderRobotics('demo status').command }
}

/** Chip holders that are not served models: a training run's claim (the Train mock registers them) and the
 *  `foreign` switch's process. */
let claimHolders: () => PreflightHolder[] = () => []
export function setClaimHolders(fn: () => PreflightHolder[]) {
  claimHolders = fn
}
export function foreignHolder(): PreflightHolder | null {
  const chip = Number.parseInt(setting('tt-robotics.mock.foreign'), 10)
  if (!CHIPS.includes(chip) || [...live.values()].some((l) => l.row.chips.includes(chip))) return null
  return { chip, port: null, name: 'tt-lab', model: null, container: null, kind: 'process', stop: null, pid: 52310 }
}
function otherHolders(): PreflightHolder[] {
  const f = foreignHolder()
  return [...claimHolders(), ...(f ? [f] : [])]
}

/** chip -> the name of what holds it (a co-host group by its group name, a run by its id, a process by its name). */
function holders(): Map<number, string> {
  const out = new Map<number, string>()
  for (const l of live.values()) for (const c of l.row.chips) out.set(c, l.row.group ?? l.row.name)
  for (const h of otherHolders()) if (h.chip != null && !out.has(h.chip)) out.set(h.chip, h.name)
  return out
}

// ------------------------------------------------------------------------------------------ stacks
interface StackDef {
  name: string
  path: string
  description: string
  instances: { name: string; model: string; chips: number[]; port: number; members: string[]; role: string | null; group: string | null }[]
}

const VISION = { name: 'vision', model: 'tt-robotics/cohost-vision', chips: [0], port: 21000, members: ['hamer', 'gaze', 'rfdetr', 'vggt'], role: 'perception', group: 'vision' }

/** core's stacks/ (slice 4): tt-model deployment files, as GET /stacks reads them. */
const STACKS: StackDef[] = [
  {
    name: 'policy-perception',
    path: '/home/tt-robotics/tacit/stacks/policy-perception.yaml',
    description: 'A robot policy with the perception models a robot app feeds it (`tt robotics serve --stack policy-perception`).',
    instances: [VISION, { name: 'policy', model: 'changh95/xvla-base-p150', chips: [3], port: 21030, members: ['policy'], role: 'policy', group: null }],
  },
  {
    name: 'reference',
    path: '/home/tt-robotics/tacit/stacks/reference.yaml',
    description: "The reference app's models on a QuietBox 2 (`tt robotics demo up` serves them): three groups on chips 0-2.",
    instances: [
      VISION,
      { name: 'speech', model: 'jashansinghTT/cohost-speech-blackhole', chips: [1], port: 21010, members: ['whisper', 's2pro', 'music3'], role: 'perception', group: 'speech' },
      { name: 'llm', model: 'jashansinghTT/gpt-oss-20b-blackhole-fast', chips: [2], port: 21020, members: ['llm'], role: null, group: null },
    ],
  },
]

const findStack = (ref: string) => STACKS.find((x) => x.path === ref || x.name === ref)

/** What each stack started (core keeps it in run/stacks/<name>.json): `stop --stack` stops only these. */
const startedBy = new Map<string, Set<string>>()

/** core's plan(): running (the same bundle on the same chips, reused), blocked (a chip held by something else), absent. */
function plan(d: StackDef): StackInstance[] {
  const rows = running()
  return d.instances.map(({ name, model, chips, port }) => {
    const same = rows.find((r) => r.bundle === model && r.chips.join() === chips.join())
    if (same) return { name, model, chips, port, state: 'running' as const, container: same.container, why: 'already running', started_by_stack: startedBy.get(d.name)?.has(name) ?? false }
    const holder = rows.find((r) => r.chips.some((c) => chips.includes(c)))
    if (holder) {
      const held = holder.chips.filter((c) => chips.includes(c)).join(',')
      return { name, model, chips, port, state: 'blocked' as const, container: holder.container, why: `chip ${held} is held by ${holder.container} (${holder.bundle})`, started_by_stack: false }
    }
    return { name, model, chips, port, state: 'absent' as const, container: null, why: '', started_by_stack: false }
  })
}

/** core's `stacks.unverified`: the instances whose bundle the catalog does not verify (a local build never counts). */
const unverifiedOf = (d: StackDef) => d.instances.filter((i) => byId(i.model)?.verified === false).map(({ name, model }) => ({ name, model }))

function stackInfo(d: StackDef): StackInfo {
  const instances = plan(d)
  const up = instances.filter((i) => i.state === 'running').length
  return {
    name: d.name,
    path: d.path,
    description: d.description,
    instances,
    state: up === instances.length ? 'up' : up === 0 ? 'down' : 'partial',
    unverified: unverifiedOf(d),
    commands: {
      serve: renderRobotics('serve', [], { stack: d.name }).command,
      stop: renderRobotics('stop', [], { stack: d.name }).command,
      status: renderRobotics('status', [], { stack: d.name }).command,
    },
  }
}

// -------------------------------------------------------------------------------------------- jobs
const job = (kind: string, plan: StagePlan[], cli: Rendered, extra: Partial<Parameters<typeof startJob2>[0]> = {}) => startJob2({ kind, skillId: null, plan, cli, ...extra })

// ------------------------------------------------------------------------------------------ first screen
/** onboard's first screen (`tt robotics --json`, D40, D45; cli/first_screen.py `gather`): what runs by group, three
 *  commands in stage order (commands.py `first_steps`), and `newcomer` while nothing or only the reference stack runs. */
function firstScreen(): FirstScreen {
  const rows = running()
  const groups = new Map<string, FirstScreen['running'][number]>()
  for (const r of rows) {
    const k = r.group ?? r.name
    const g = groups.get(k) ?? { name: k, models: [], chips: r.chips, role: null, stack: r.stack }
    g.models.push(r.model ?? r.name)
    if (r.role === 'policy' || (r.role && !g.role)) g.role = r.role
    groups.set(k, g)
  }
  const free = CHIPS.filter((c) => !holders().has(c))
  const a = app()
  const policy = rows.find((r) => r.role === 'policy')
  const steps: [Rendered, string][] = policy
    ? [
        [renderRobotics('spec', [policy.name]), 'what the policy takes and returns'],
        [renderRobotics('check', [policy.name]), 'send it its demo request and check the answer'],
        [renderRobotics('bench', [policy.name]), 'measure its latency'],
      ]
    : [
        [renderRobotics('list'), 'the robot policies this box can serve'],
        [renderRobotics('serve', ['MODEL']), free.length ? 'serve one on a free chip' : 'serve one (no chip is free now: status shows what holds them)'],
        rows.some((r) => r.stack === 'reference') && a.running ? [renderRobotics('demo ingest', ['VIDEO']), 'teach the reference app a skill from a video'] : [renderRobotics('demo up'), 'the reference app: its models and the web UI'],
      ]
  return {
    version: '3.0.0.dev0',
    commit: 'd73a102',
    running: [...groups.values()].sort((x, y) => (Math.min(...x.chips, 1 << 20) - Math.min(...y.chips, 1 << 20)) || x.name.localeCompare(y.name)),
    free_chips: free,
    error: null,
    app: { running: a.running, url: a.url ?? null, version: a.version ?? null, home: a.running ? '~/.tt-robotics' : null, command: renderRobotics('ui').command },
    ssh: null,
    try: steps.map(([r, why]) => ({ ...r, why })),
    newcomer: rows.every((r) => r.stack === 'reference'),
    old_home: null,
    commands: { status: renderRobotics('status').command, help: 'tt robotics --help', home: renderRobotics('home').command },
  }
}

// ---------------------------------------------------------------------------------------------- preflight
// core's preflight as built (serving.py `preflight`, v3/core 9bdb2bd): its wording, tt-model's picks (the lowest free
// chip; the first free port from 20000), the card's actions
const portOf = (endpoint: string | null) => Number(endpoint?.split(':').pop()?.split('/')[0]) || null
const DEFAULT_PORT = 20000
const portOpen = (port: number) => [...live.values()].some((l) => portOf(l.row.endpoint) === port)

/** What holds `chip`, as the preflight names it: a model as `status` names it (a co-host by its group), with the
 *  `stop` that frees it; a run's claim or a process with its pid and no stop. */
function holderOf(chip: number): PreflightHolder | null {
  const l = [...live.values()].find((x) => x.row.chips.includes(chip))
  if (!l) return otherHolders().find((h) => h.chip === chip) ?? null
  const who = l.row.group ?? l.row.name
  return { chip, port: null, name: who, model: l.row.bundle ?? l.row.model, container: l.row.container, kind: 'model', stop: renderRobotics('stop', [who]).command }
}

/** core's `_who`: a holder and what it is, as the card's detail names it */
const who = (h: PreflightHolder) => {
  const what: Record<string, string> = { model: h.model ?? 'a model container', claim: `a TT-Robotics run, pid ${h.pid}`, container: 'a container tt did not start', process: `pid ${h.pid}`, unknown: 'cannot tell' }
  return `${h.name} (${what[h.kind] ?? h.kind})`
}

/** core's `_free_actions`: the stop command of each holder, or a note that it is not TT-Robotics' to stop */
const freeActions = (holders: PreflightHolder[]) =>
  holders.map((h) => {
    const where = h.chip != null ? `chip ${h.chip}` : `port ${h.port}`
    return h.stop ? { label: `Free ${where}`, kind: 'command' as const, command: h.stop } : { label: `${where}: ${who(h)} is not TT-Robotics' to stop; free it where it was started`, kind: 'note' as const }
  })

/** core's serve preflight (D39): the chip and port serve would use, or what holds them and the command that frees it. */
export function preflight(id: string, chips?: number[] | null, port?: number | null): Preflight {
  const command = renderRobotics('serve', [id], { device_id: chips?.length ? chips.join(',') : null, port }).command
  const pick = renderRobotics('serve', [id], { port }).command
  const doc: Preflight = { model: id, ok: true, picked: false, chips: chips?.length ? chips : null, port: port ?? null, need: { chips: 1, ports: 1 }, summary: '', holders: [], reason: null, error: null, adds: [], command }
  const refuse = (reason: string, cause: string, detail: string, holders: PreflightHolder[], more: { label: string; kind: 'command'; command: string }[] = []): Preflight => ({
    ...doc,
    ok: false,
    reason,
    holders,
    summary: cause,
    error: { cause, detail, consequence: 'Nothing was started.', actions: [...freeActions(holders), ...more] },
  })
  let use: number[]
  if (chips?.length) {
    const unknown = chips.filter((c) => !CHIPS.includes(c))
    if (unknown.length) return refuse('no_such_chip', `There is no chip ${unknown.join(', ')} on this box`, `This box has chips ${CHIPS.join(', ')}.`, [], [{ label: 'Let serve pick a free chip', kind: 'command', command: pick }])
    const taken = chips.map(holderOf).filter((h): h is PreflightHolder => h !== null)
    if (taken.length)
      return refuse('chip_taken', `Chip ${taken[0].chip} is held by ${taken[0].name}`, `${taken.map((t) => `chip ${t.chip}: ${who(t)}`).join('; ')}.`, taken, [{ label: 'Or let serve pick a free chip', kind: 'command', command: pick }])
    use = chips
  } else {
    const held = CHIPS.map(holderOf).filter((h): h is PreflightHolder => h !== null)
    const free = CHIPS.filter((c) => !held.some((h) => h.chip === c))
    if (!free.length)
      return refuse('no_free_chip', `No free chip for ${id}`, `It needs 1 chip; ${held.map((h) => `chip ${h.chip}: ${who(h)}`).join('; ')}.`, held, [{ label: 'See what runs', kind: 'command', command: renderRobotics('status').command }])
    use = [free[0]]
    doc.picked = true
    // tt-model sees only containers: a run's claim or a process outside docker on its pick is passed on
    const ttModelPick = CHIPS.find((c) => !held.some((h) => h.chip === c && (h.kind === 'model' || h.kind === 'container')))
    if (ttModelPick !== use[0]) doc.adds = ['--device-id', String(use[0])]
  }
  doc.chips = use
  let chosen: number
  if (port != null) {
    if (portOpen(port)) {
      const l = [...live.values()].find((x) => portOf(x.row.endpoint) === port)!
      const h: PreflightHolder = { ...(holderOf(l.row.chips[0] ?? -1) ?? { chip: null, name: l.row.name, model: l.row.model, container: l.row.container, kind: l.row.container ? 'model' : 'process', stop: l.row.container ? renderRobotics('stop', [l.row.name]).command : null, pid: l.row.container ? undefined : 52201 }), port }
      let next = port + 1
      while (portOpen(next)) next++
      return refuse('port_taken', `Port ${port} is in use by ${h.name}`, `port ${port}: ${who(h)}.`, [h], [
        { label: 'Or use a free port', kind: 'command', command: renderRobotics('serve', [id], { device_id: chips?.length ? chips.join(',') : null, port: next }).command },
        { label: 'Or let serve pick one', kind: 'command', command: renderRobotics('serve', [id], { device_id: chips?.length ? chips.join(',') : null }).command },
      ])
    }
    chosen = port
  } else {
    chosen = DEFAULT_PORT
    while (portOpen(chosen)) chosen++
    doc.picked = true
  }
  doc.port = chosen
  const chipTxt = `chip ${use.join(',')}`
  doc.summary = doc.adds.length
    ? `tt serves it on ${chipTxt} (the first free one: a process outside docker holds the one tt-model would take, so ${doc.adds.join(' ')} is passed), port ${chosen}${port != null ? ' (as asked)' : ' (the first free one)'}`
    : !chips?.length && port == null
      ? `tt serves it on ${chipTxt}, port ${chosen} (picked: the first free chip and port)`
      : chips?.length && port != null
        ? `tt serves it on ${chipTxt}, port ${chosen} (as asked)`
        : `tt serves it on ${chipTxt} (${chips?.length ? 'as asked' : 'the first free one'}), port ${chosen} (${port != null ? 'as asked' : 'the first free one'})`
  return doc
}

function serveModel(id: string, yes: boolean, offline: boolean) {
  const s = byId(id)
  if (!s) throw new MockHttpError(404, 'not_found', `${id} is not in tt's catalog`)
  if (!s.runs_here) throw new MockHttpError(400, 'unsupported', `${s.name} needs ${s.hardware.join(' or ')}; this box has p300c (Blackhole)`)
  const already = running().find((r) => r.model === id)
  if (already) throw new MockHttpError(409, 'already_running', `${id} is already serving (${already.container ?? already.name}, chip ${already.chips.join(',')}).`, { container: already.container, chips: already.chips, next_step: `tt model stop ${id}` })
  if (!s.verified && !yes) throw new MockHttpError(409, 'confirm_required', `${id} is a community bundle Tenstorrent has not verified. Confirm to serve it (--yes).`)
  if (!s.cached && offline) throw new MockHttpError(400, 'not_cached', `${id} is not on disk and --offline forbids a download`)
  // job.cli is the command as a person types it, without --json (CONTRACT 3: the runner adds it)
  const cli = renderRobotics('serve', [id], { yes: !s.verified && yes, offline })
  // core's preflight decides before tt serve starts anything (D39): a refusal is the API's answer, no job
  const pf = preflight(id)
  // core's 409: the cause, and the document itself as the detail
  if (!pf.ok) throw new MockHttpError(409, 'preflight', pf.error?.cause ?? 'Serve would not start', pf as unknown as Record<string, unknown>)
  const chip = pf.chips![0]
  // tt names the instance after tt-model's name for the container, as status shows X-VLA: xvla-base-p150
  const name = s.id.split('/')[1].toLowerCase()
  const port = pf.port!
  const plan: StagePlan[] = [
    { name: 'resolve', label: 'Find the bundle', secs: 0.8, detail: `${s.id} · ${s.verified ? 'verified' : 'unverified, confirmed'}` },
    { name: 'chip', label: 'Pick a free chip', secs: 0.6, detail: chip != null ? `chip ${chip}` : undefined },
    s.cached
      ? { name: 'pull', label: 'Pull the bundle', secs: 0, skip: 'on disk' }
      : s.size_gb != null
        ? { name: 'pull', label: 'Pull the bundle', secs: 6, count: { total: Math.round(s.size_gb * 1000), unit: 'MB' }, detail: `${s.size_gb} GB` }
        : { name: 'pull', label: 'Pull the bundle', secs: 6, detail: 'from the Hub' },
    { name: 'start', label: 'Start the container', secs: 2, detail: `tt-model-${name}-default` },
    { name: 'health', label: 'Wait for /health', secs: 7, detail: 'answered' },
  ]
  return job('serve', plan, cli, {
    // as `tt robotics serve --json` prints it (core, cli/run.py)
    result: (_el, done) => (done ? { ok: true, name, model: id, chips: [chip], endpoint: `http://127.0.0.1:${port}`, container: `tt-model-${name}-default`, ready: true, command: cli.command, preflight: pf } : null),
    onDone: () =>
      add({ name, model: id, role: s.role, group: null, chips: [chip], endpoint: `http://127.0.0.1:${port}`, health: 'ready', container: `tt-model-${name}-default`, stack: null, started_by: 'tt-robotics', bundle: id }, 0),
  })
}

const MEMBER_MODEL: Record<string, string> = { hamer: 'HaMeR', gaze: 'Gaze-LLE', rfdetr: 'RF-DETR', vggt: 'VGGT-1B', whisper: 'Whisper large-v3', s2pro: 'S2 Pro', music3: 'MiniMax Music 3' }

const noStack = (ref: string) =>
  new MockHttpError(404, 'not_found', `No stack ${ref}.`, { next_step: `Stacks here: ${STACKS.map((x) => x.name).join(', ')}` })

/** As core's up(): a blocked instance refuses before anything starts; else start only the absent ones, reuse the rest. */
function serveStack(ref: string, yes: boolean) {
  const d = findStack(ref)
  if (!d) throw noStack(ref)
  const cli = renderRobotics('serve', [], { stack: ref, yes })
  const states = plan(d)
  // core asks once for the unverified bundles it would start, as tt asks for one (Nate #11)
  const ask = unverifiedOf(d).filter((u) => states.find((x) => x.name === u.name)?.state === 'absent')
  if (ask.length && !yes)
    throw new MockHttpError(409, 'confirm_required', `${ask.map((u) => u.model).join(', ')} ${ask.length === 1 ? 'is not a verified bundle' : 'are not verified bundles'}: serve anyway?`, {
      stack: ref,
      members: ask,
      next_step: renderRobotics('serve', [], { stack: ref, yes: true }).command,
    })
  const blocked = states.filter((i) => i.state === 'blocked')
  const absent = d.instances.filter((i) => states.find((x) => x.name === i.name)?.state === 'absent')
  const stages: StagePlan[] = [
    { name: 'read', label: `Read ${d.name}`, secs: 0.5, detail: `${d.instances.length} instances` },
    { name: 'chips', label: 'Check the chips', secs: 0.8, detail: `${states.length - absent.length - blocked.length} running, reused` },
    { name: 'start', label: 'Start what is not running', secs: absent.length ? 4 : 0.3, count: { total: Math.max(absent.length, 1), unit: 'instances' } },
    { name: 'health', label: 'Wait for every endpoint', secs: absent.length ? 6 : 0.3, count: { total: Math.max(absent.reduce((n, i) => n + i.members.length, 0), 1), unit: 'endpoints' } },
  ]
  if (blocked.length) {
    const b = blocked[0]
    const holder = running().find((r) => r.container === b.container)
    return job('serve', stages, cli, {
      fail: {
        stage: 'chips',
        atFrac: 0.6,
        card: {
          cause: `${b.name}: ${b.why}`,
          detail: blocked.slice(1).map((x) => `Also ${x.name}: ${x.why}`).join('; ') || `${d.name} needs ${chipsLabel(b.chips)} for ${b.name}.`,
          evidence: `tt robotics serve --stack ${d.name}: ${b.name} is blocked`,
          consequence: 'Nothing was started; what runs was left as it was.',
          actions: holder ? [{ label: `Stop ${holder.group ?? holder.name} to free ${chipsLabel(b.chips)}`, kind: 'command', command: renderRobotics('stop', [holder.group ?? holder.name]).command }] : [],
        },
      },
    })
  }
  return job('serve', stages, cli, {
    onDone: () => {
      const mine = startedBy.get(d.name) ?? new Set<string>()
      for (const i of absent) {
        mine.add(i.name)
        for (const [k, m] of i.members.entries())
          add({ name: m, model: MEMBER_MODEL[m] ?? i.model, role: i.role, group: i.group, chips: i.chips, endpoint: `http://127.0.0.1:${i.port + k}`, health: 'ready', why: 'answers', container: `tt-model-${i.name}-default`, stack: d.name, started_by: 'tt-robotics', bundle: i.model }, 0)
      }
      startedBy.set(d.name, mine)
    },
  })
}

/** As core's POST /stop: a co-host by its name stops with all its members; a member alone is refused (400). */
function stopModel(name: string) {
  const members = [...live.values()].filter((x) => x.row.group === name)
  const l = live.get(name) ?? members[0]
  if (!l) throw new MockHttpError(404, 'not_found', `Nothing called ${name} is running.`, { next_step: renderRobotics('status').command })
  if (l.row.group && l.row.group !== name) {
    const others = [...live.values()].filter((x) => x.row.group === l.row.group && x.row.name !== name).map((x) => x.row.name)
    throw new MockHttpError(400, 'cohost_member', `${name} runs in the co-host ${l.row.group} with ${others.join(', ')}; they stop together.`, { group: l.row.group, next_step: renderRobotics('stop', [l.row.group]).command })
  }
  const group = [...live.values()].filter((x) => (l.row.container ? x.row.container === l.row.container : x.row.name === name))
  const what = l.row.container ?? `${name} (process)`
  return job('stop', [{ name: 'stop', label: `Stop ${what}`, secs: 2.5, detail: `stopped ${group.map((g) => g.row.name).join(', ')}` }], renderRobotics('stop', [name]), {
    onDone: () => group.forEach((g) => live.delete(g.row.name)),
  })
}

/** As core's down(): stop only what this stack started; leave the rest. */
function stopStack(ref: string) {
  const d = findStack(ref)
  if (!d) throw noStack(ref)
  const mine = startedBy.get(d.name) ?? new Set<string>()
  const ours = plan(d).filter((i) => i.state === 'running' && mine.has(i.name))
  const rows = [...live.values()].filter((l) => ours.some((i) => l.row.container === i.container))
  return job('stop', [{ name: 'stop', label: 'Stop what this stack started', secs: ours.length ? 3 : 0.5, count: { total: Math.max(ours.length, 1), unit: 'instances' }, detail: ours.length ? `stopped ${ours.map((i) => i.name).join(', ')}` : 'this stack started nothing that runs; nothing was stopped' }], renderRobotics('stop', [], { stack: ref }), {
    onDone: () => {
      rows.forEach((r) => live.delete(r.row.name))
      ours.forEach((i) => mine.delete(i.name))
    },
  })
}

// -------------------------------------------------------------------------------------------- logs
function logLines(name: string): string[] {
  const l = live.get(name)
  if (!l) throw new MockHttpError(404, 'not_found', `nothing called ${name} runs here`)
  const s = snapshot(l)
  const port = s.endpoint?.split(':').pop() ?? '8000'
  const lines = [
    `INFO:     Started server process [${1000 + name.length * 37}]`,
    'INFO:     Waiting for application startup.',
    `Loading ${s.model} on ${s.chips.length ? `Blackhole device ${s.chips.join(',')}` : 'CPU'}`,
  ]
  if (s.health === 'starting') {
    lines.push('Compiling the model for the device (first boot takes several minutes)…', 'Warmup: 0/3 runs', 'Warmup: 1/3 runs')
    return lines
  }
  lines.push('Warmup: 3/3 runs', 'INFO:     Application startup complete.', `INFO:     Uvicorn running on http://0.0.0.0:${port} (Press CTRL+C to quit)`)
  const calls = Math.min(400, Math.floor((s.uptime_s ?? 0) / 20))
  const path = s.role === 'policy' ? 'POST /predict' : s.role === 'language' || s.role === 'speech' || s.role === 'music' ? 'GET /v1/models' : 'POST /infer'
  for (let i = 0; i < calls; i++) lines.push(`INFO:     127.0.0.1:${40000 + ((i * 7919) % 20000)} - "${i % 25 === 0 ? 'GET /health' : path} HTTP/1.1" 200 OK`)
  return lines
}

// ------------------------------------------------------------------------------------------ routes
type Route = [string, RegExp, (ctx: { m: RegExpMatchArray; url: URL; body: unknown }) => unknown]
const flag = (url: URL, k: string) => ['1', 'true'].includes(url.searchParams.get(k) ?? '')
const str = (b: unknown, k: string) => {
  const v = (b as Record<string, unknown> | undefined)?.[k]
  return typeof v === 'string' && v.trim() ? v.trim() : null
}
const bool = (b: unknown, k: string) => Boolean((b as Record<string, unknown> | undefined)?.[k])

export function roboticsRoutes(): Route[] {
  const started = (id: string) => ({ job: snapshot2(id) })
  // a build that has only the catalog: every other route is the catch-all's answer
  const built = (method: string, url: URL) => {
    if (setting('tt-robotics.mock.endpoints') !== 'models') return
    throw method === 'GET' ? new MockHttpError(404, 'not_found', url.pathname) : new MockHttpError(405, 'bad_request', 'Method Not Allowed')
  }
  // round 2's reads (core's preflight, onboard's first screen), absent from a backend before them
  const round2 = (url: URL) => {
    built('GET', url)
    if (setting('tt-robotics.mock.round2') === 'absent') throw new MockHttpError(404, 'not_found', url.pathname)
  }
  // the backend's own OpenAPI document: the Robotics paths this build serves (the pages ask before reading round 2's)
  const paths = () => {
    if (setting('tt-robotics.mock.endpoints') === 'models') return ['/api/robotics/models']
    const r2 = setting('tt-robotics.mock.round2') === 'absent' ? [] : ['/api/robotics/serve/preflight', '/api/robotics/first']
    return ['/api/robotics/models', '/api/robotics/status', '/api/robotics/stacks', '/api/robotics/serve', '/api/robotics/stop', ...r2]
  }
  return [
    ['GET', /^\/openapi\.json$/, () => ({ openapi: '3.1.0', info: { title: 'TT-Robotics (mock)' }, paths: Object.fromEntries(paths().map((x) => [x, {}])) })],
    ['GET', /^\/api\/robotics\/models$/, ({ url }) => {
      const all = flag(url, 'all')
      const cached = flag(url, 'cached')
      // core's Listing: the rows, and where and when they were read (tt's own command, CONTRACT 2); `cached` is
      // TT-Robotics' own filter on the same rows, so tt's command does not change with it
      const command = renderTt(['model', 'list'], { include_unverified: true, json: true, all, hw: all ? null : 'p300x2' }).command
      const mode = setting('tt-robotics.mock.catalog')
      const failed = 'tt model list timed out after 60 s'
      if (mode === 'down') throw new MockHttpError(502, 'catalog_unavailable', `tt's catalog could not be read: ${failed}`, { next_step: command })
      // a re-read (refresh=1) reaches tt this time
      const stale = mode === 'stale' && !flag(url, 'refresh')
      const age = stale ? 3 * 3600 + 120 : flag(url, 'refresh') ? 0 : 12
      const rows = CATALOG.filter((s) => !cached || s.cached).map(row)
      return { models: rows, catalog: { device: 'p300x2', command, fetched_at: Date.now() / 1000 - age, age_s: age, stale, error: stale ? failed : null, filter: 'known ids' } }
    }],
    ['GET', /^\/api\/robotics\/status$/, ({ url }) => (built('GET', url), { models: running(), app: app(), free_chips: CHIPS.filter((c) => !holders().has(c)), command: renderRobotics('status').command })],
    ['GET', /^\/api\/robotics\/stacks$/, ({ url }) => (built('GET', url), { stacks: STACKS.map(stackInfo) })],
    ['GET', /^\/api\/robotics\/serve\/preflight$/, ({ url }) => {
      round2(url)
      const id = url.searchParams.get('model') ?? ''
      if (!byId(id)) throw new MockHttpError(404, 'not_found', `${id} is not in tt's catalog`)
      const chips = url.searchParams.get('chips')
      const port = url.searchParams.get('port')
      return preflight(id, chips ? chips.split(',').map(Number) : null, port ? Number(port) : null)
    }],
    ['GET', /^\/api\/robotics\/first$/, ({ url }) => (round2(url), firstScreen())],
    ['POST', /^\/api\/robotics\/serve$/, ({ url, body }) => {
      built('POST', url)
      const stack = str(body, 'stack')
      const model = str(body, 'model')
      if (stack) {
        const id = serveStack(stack, bool(body, 'yes'))
        return started(id)
      }
      if (!model) throw new MockHttpError(400, 'bad_request', 'give a model or a stack')
      const id = serveModel(model, bool(body, 'yes'), bool(body, 'offline'))
      return started(id)
    }],
    ['POST', /^\/api\/robotics\/stop$/, ({ url, body }) => {
      built('POST', url)
      const stack = str(body, 'stack')
      const name = str(body, 'name')
      if (stack) return started(stopStack(stack))
      if (!name) throw new MockHttpError(400, 'bad_request', 'give a name or a stack')
      return started(stopModel(name))
    }],
    ['GET', /^\/api\/robotics\/logs\/([\w.-]+)$/, ({ m, url }) => {
      built('GET', url)
      const tail = Number(url.searchParams.get('tail') ?? 200)
      return { lines: logLines(m[1]).slice(-tail), command: renderRobotics('logs', [m[1]], { follow: true }).command }
    }],
  ]
}

/** Tests: back to the seeded box. */
export function resetRobotics() {
  startedBy.clear()
  seed()
}
