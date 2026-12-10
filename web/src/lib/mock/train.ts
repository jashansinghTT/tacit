// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

// Mock mode: the Train and playback APIs (v3 CONTRACT 2-3, train card: GET /chips, /train/tasks, /train/runs, POST
// /train, POST /sim with a checkpoint) plus the proposed GET /train/runs/{id}/metrics. The tasks are train's own (text
// and references from tt_rsl_rl 69b06dc), the two runs are the ones train made on this box's CPU (their reward curves
// are the real metrics.csv), and the chips are held by whatever the Models mock has running, so stopping a model
// there frees its chip here. A new run of cartpole or pendulum replays the real curve; the other tasks have no run
// on this box to replay, so theirs is a smooth curve towards the task's reference, and says so in the log.
import type { RunningModel } from '../robotics'
import type { Chip, MetricRow, Task, Tool, TrainRun } from '../train'
import { MockHttpError } from './errors'
import { renderRobotics } from './commands'
import { snapshot2, startJob2, type ReplayLine, type StagePlan } from './jobs2'
import { giveBack, runningModels, takeModels } from './robotics'
import { CARTPOLE_181611, PENDULUM_181702 } from './train-curves'

const HOME = '/home/tt-robotics/.tt-robotics'

const TASKS: Task[] = [
  { name: 'cartpole', title: 'Cart-pole', env: 'cartpole', about: 'Keep a pole upright on a cart by pushing the cart (continuous force); up to 500 steps per episode, the return is the number of steps the pole stayed up.', num_envs: 1024, num_steps: 24, iterations: 100, save_every: 25, needs: ['base'], reference: 'return 500 (the maximum); upstream PPO on the CPU: about 20 s' },
  { name: 'pendulum', title: 'Pendulum swing-up', env: 'pendulum', about: "Swing a pendulum up and hold it upright with a weak motor (gym's Pendulum); 200-step episodes, return = minus the cost (a random policy scores about -1224).", num_envs: 1024, num_steps: 32, iterations: 200, save_every: 50, needs: ['base'], reference: 'return about -152; upstream PPO on the CPU: about 50 s' },
  { name: 'tracking12', title: '12-joint tracking', env: 'tracking12', about: 'Twelve actuators follow position commands under randomised mass, damping and gain; the critic also sees the randomisation (the shape of an Isaac Lab locomotion task, without a robot).', num_envs: 2048, num_steps: 24, iterations: 300, save_every: 50, needs: ['base'], reference: 'return about 191; upstream PPO on the CPU: about 230 s' },
  { name: 'g1-walk', title: 'Unitree G1 walks on command', env: 'g1', about: 'A Unitree G1 humanoid (MuJoCo Menagerie) learns to follow forward and turning speed commands; MuJoCo runs on the CPU, the policy update on the chips.', num_envs: 4096, num_steps: 24, iterations: 1500, save_every: 100, needs: ['base', 'sim', 'g1'], reference: "walks at 0.39 and 0.78 m/s when asked for 0.4 and 0.8; 1.35 s per iteration on one chip, 3.9 s with upstream PPO on the CPU (tt_rsl_rl's run: 28 min on 8 chips)" },
  { name: 'remote', title: "An environment served over tt_rsl_rl's bridge", env: 'remote', about: "An Isaac Lab task (or any rsl_rl environment) served on another machine, e.g. a GPU host, by tt_rsl_rl's isaac_env_server.py (--env tcp://HOST:5555); its size and training configuration come from the server, PPO runs here.", num_envs: 0, num_steps: 0, iterations: 100, save_every: 50, needs: ['base', 'sim'], reference: "tt_rsl_rl's loopback check: tracking12 over the bridge trains exactly as in process (83 s vs 77 s for 300 iterations on one chip)" },
]

const TOOL: Tool = { framework: 'tt_rsl_rl', repo: 'https://github.com/changh95/tt_rsl_rl', commit: '69b06dc8c13a3483ca61c3bb7bdecf2c2236dd8b', path: `${HOME}/tools/tt_rsl_rl`, components: { base: true, tt: true, sim: true, g1: true } }

const CPU_WHERE = 'the CPU (upstream rsl_rl PPO, 8 threads)'
// metrics.csv counts iterations from 0; the API, like the command, from 1
const toRows = (curve: number[][]): MetricRow[] => curve.map(([iteration, wall_s, reward, episode_length]) => ({ iteration: iteration + 1, wall_s, reward, episode_length }))

interface Entry {
  run: TrainRun
  rows: MetricRow[]
  /** a run the mock is playing: performance.now() at its start and how long it lasts */
  live?: { since: number; secs: number }
  /** --take-chips: the models it stopped, served again once the run is done */
  took?: ReturnType<typeof takeModels>
  restored?: boolean
}
const runs = new Map<string, Entry>()

function base(id: string, task: string, extra: Partial<TrainRun>): TrainRun {
  const t = TASKS.find((x) => x.name === task)!
  const dir = `${HOME}/data/train/${id}`
  return {
    id, task, framework: 'tt_rsl_rl', commit: '69b06dc', backend: 'cpu', chips: [], mesh: null, where: CPU_WHERE, state: 'done',
    iteration: t.iterations, iterations: t.iterations, reward: null, episode_length: null, elapsed_s: null,
    checkpoint: `${dir}/model_${t.iterations - 1}.pt`, num_envs: t.num_envs, num_steps: t.num_steps, seed: 0, dir, log: `${dir}/train.log`,
    started_at: null, finished_at: null, error: null, ...extra,
  }
}

function seed() {
  runs.clear()
  const cart = toRows(CARTPOLE_181611)
  runs.set('tr_20261210-181611-cartpole', { run: base('tr_20261210-181611-cartpole', 'cartpole', { reward: 500, episode_length: 500, elapsed_s: 21.2, started_at: '2026-12-10T18:16:11Z', finished_at: '2026-12-10T18:16:33Z' }), rows: cart })
  const pend = toRows(PENDULUM_181702)
  runs.set('tr_20261210-181702-pendulum', {
    // Ctrl-C at 18:17:31: it finished the iteration, saved, and stopped
    run: base('tr_20261210-181702-pendulum', 'pendulum', { state: 'stopped', iteration: 178, reward: -147.0, episode_length: 200, elapsed_s: 28.4, checkpoint: `${HOME}/data/train/tr_20261210-181702-pendulum/model_177.pt`, started_at: '2026-12-10T18:17:02Z', finished_at: '2026-12-10T18:17:31Z' }),
    rows: pend,
  })
}
seed()

/** A run being played: how far it is now. */
function view(e: Entry): { run: TrainRun; rows: MetricRow[] } {
  if (!e.live) return e
  const frac = Math.min(1, (performance.now() - e.live.since) / 1000 / e.live.secs)
  const n = Math.max(1, Math.round(frac * e.rows.length))
  const rows = e.rows.slice(0, n)
  const last = rows[rows.length - 1]
  const done = frac >= 1
  // the models a run took come back when it ends, on the same chips and ports (train's take.restore)
  if (done && e.took && !e.restored) {
    giveBack(e.took)
    e.restored = true
  }
  const taken = e.run.taken?.map((t) => ({ ...t, state: done ? 'restored' : 'stopped' }))
  return {
    rows,
    run: { ...e.run, ...(taken ? { taken } : {}), state: done ? 'done' : 'running', iteration: done ? e.run.iterations : last.iteration, reward: last.reward, episode_length: last.episode_length, elapsed_s: Math.round(last.wall_s * 10) / 10, finished_at: done ? e.run.finished_at : null },
  }
}

// ------------------------------------------------------------------------------------------------ chips
const GROUP_MODEL: Record<string, string> = { vision: 'cohost-vision', speech: 'cohost-speech-blackhole', llm: 'gpt-oss-20b-blackhole-fast' }

function chips(): Chip[] {
  const held = new Map<number, RunningModel>()
  for (const m of runningModels()) for (const c of m.chips) if (!held.has(c)) held.set(c, m)
  const claims = new Map<number, TrainRun>()
  for (const e of runs.values()) {
    const v = view(e).run
    if (v.state === 'running') for (const c of v.chips) claims.set(c, v)
  }
  return [0, 1, 2, 3].map((id) => {
    const m = held.get(id)
    const claim = claims.get(id)
    const holder = claim
      ? { chip: id, kind: 'claim' as const, name: claim.id, pid: 41000 + id, since: claim.started_at, ours: true, model: null }
      : m
        ? { chip: id, kind: 'model' as const, name: m.container ?? m.name, pid: 4180684 + id, since: '2026-12-10T02:22:15Z', ours: false, model: (m.group && GROUP_MODEL[m.group]) ?? (m.name === 'llm' ? GROUP_MODEL.llm : m.model) }
        : null
    return { id, free: holder === null, holder, watchers: ['tt_telemetry_server'], card: 'p300c', firmware: '19.17.1.0', temp_c: [47, 45, 52, 41][id], power_w: holder ? [38, 33, 61, 30][id] : 18 }
  })
}

// ------------------------------------------------------------------------------------------------ train
const refuse = (status: number, code: string, cause: string, detail: string, actions: { label: string; command?: string }[] = []) =>
  new MockHttpError(status, code, cause, { detail, actions })

/** A smooth curve towards a target, for a task with no recorded run on this box. */
function smooth(iterations: number, start: number, target: number, secsPerIt: number): MetricRow[] {
  return Array.from({ length: iterations }, (_, i) => ({ iteration: i + 1, wall_s: Math.round((i + 1) * secsPerIt * 100) / 100, reward: Math.round((target - (target - start) * Math.exp(-i / (iterations / 4))) * 10) / 10, episode_length: null }))
}

function curveFor(task: string, iterations: number): { rows: MetricRow[]; recorded: boolean } {
  const recorded = task === 'cartpole' ? toRows(CARTPOLE_181611) : task === 'pendulum' ? toRows(PENDULUM_181702) : null
  if (recorded && iterations <= recorded.length) return { rows: recorded.slice(0, iterations), recorded: true }
  const targets: Record<string, [number, number, number]> = { tracking12: [12, 191, 0.77], 'g1-walk': [0.5, 24, 1.35], remote: [12, 191, 0.83], cartpole: [22, 500, 0.21], pendulum: [-1224, -152, 0.25] }
  const [s, t, k] = targets[task] ?? [0, 1, 0.5]
  return { rows: smooth(iterations, s, t, k), recorded: false }
}

function startTrain(body: Record<string, unknown>) {
  const task = TASKS.find((t) => t.name === body.task)
  if (!task) throw refuse(400, 'bad_request', `No task called ${String(body.task ?? '')}`, `Tasks: ${TASKS.map((t) => t.name).join(', ')}.`, [{ label: 'List them', command: renderRobotics('train', [], { list: true }).command }])
  const backend = body.backend === 'tt' ? 'tt' : 'cpu'
  const iterations = typeof body.iterations === 'number' && body.iterations > 0 ? Math.round(body.iterations) : task.iterations
  const envs = typeof body.envs === 'number' && body.envs > 0 ? Math.round(body.envs) : null
  const seed = typeof body.seed === 'number' ? Math.round(body.seed) : null
  if (task.name === 'remote') throw refuse(400, 'bad_request', 'The remote task needs an environment server', 'Start isaac_env_server.py on the GPU host, then pass --env tcp://HOST:5555 (from a terminal).', [{ label: 'See how', command: renderRobotics('train', ['remote'], { help: true }).command }])
  if (task.name === 'g1-walk' && backend === 'cpu') throw refuse(400, 'bad_request', 'G1 walking trains on the chips', 'Its policy update runs on Blackhole; choose a chip (MuJoCo itself runs on the CPU).')
  let picked: number[] = []
  const take = body.take_chips === true && takesChips()
  let takenChips: number[] = []
  if (backend === 'tt') {
    const board = chips()
    const asked = Array.isArray(body.chips) ? (body.chips as number[]) : null
    const free = board.filter((c) => c.free).map((c) => c.id)
    picked = asked ?? (free.length ? [free[free.length - 1]] : [])
    const busy = board.filter((c) => picked.includes(c.id) && !c.free)
    // --take-chips (when this build's API takes it): only models served through tt can be taken; a chip another run
    // claims is refused by name before anything stops (train's take.py)
    if (take && asked && busy.length) {
      const claimed = busy.filter((c) => c.holder?.kind !== 'model')
      if (claimed.length)
        throw refuse(409, 'chips_busy', `Chip${claimed.length > 1 ? 's' : ''} ${claimed.map((c) => c.id).join(', ')} cannot be taken`, `${claimed.map((c) => `chip ${c.id}: ${c.holder!.name}`).join('; ')}: only models served through tt can be taken. Nothing was stopped.`)
      takenChips = busy.map((c) => c.id)
    } else if (picked.length === 0 || busy.length) {
      const holders = (busy.length ? busy : board).filter((c) => c.holder)
      const h = holders[holders.length - 1]
      throw refuse(409, 'chips_busy', picked.length === 0 ? 'No free chip' : `${busy.map((c) => `Chip ${c.id}`).join(' and ')} ${busy.length === 1 ? 'is' : 'are'} in use`,
        `${holders.map((c) => `chip ${c.id}: ${c.holder!.model ?? c.holder!.name}`).join('; ')}. A run uses only free chips and never opens a held one.`,
        h ? [{ label: `Stop what holds chip ${h.id}, then train`, command: renderRobotics('stop', [runningModels().find((m) => m.chips.includes(h.id))?.name ?? h.holder!.name]).command }] : [])
    }
  }
  // train names a run by its start: tr_YYYYMMDD-HHMMSS-task (UTC)
  const id = `tr_${new Date().toISOString().replace(/[-:]/g, '').replace(/\..*$/, '').replace('T', '-')}-${task.name}`
  const { rows, recorded } = curveFor(task.name, iterations)
  // the mock plays the run in about a tenth of its real time (12 s at most)
  const realSecs = rows[rows.length - 1].wall_s
  const secs = Math.min(12, Math.max(4, realSecs / 10))
  const where = backend === 'cpu' ? CPU_WHERE : `${picked.length} Blackhole chip${picked.length === 1 ? '' : 's'} (${picked.join(', ')}; tt_rsl_rl TTPPO, mesh 1x${picked.length})`
  const dir = `${HOME}/data/train/${id}`
  const run: TrainRun = { ...base(id, task.name, {}), backend, chips: picked, mesh: backend === 'tt' ? `1x${picked.length}` : null, where, state: 'running', iteration: 0, iterations, num_envs: envs ?? task.num_envs, seed: seed ?? 0, checkpoint: `${dir}/model_${iterations - 1}.pt`, started_at: new Date().toISOString().replace(/\.\d+Z$/, 'Z') }
  const cli = renderRobotics('train', [task.name], { backend: body.backend ? backend : null, chips: backend === 'tt' ? picked : null, iterations: body.iterations ? iterations : null, envs, seed, take_chips: takenChips.length > 0 })
  // stop what holds the taken chips (once per container: a co-host's members go together), before the run claims them
  const took = takenChips.length ? takeModels(takenChips) : undefined
  const byContainer = new Map<string, { name: string; chips: number[]; port: number | null }>()
  for (const t of took ?? []) {
    const key = t.row.container ?? t.row.name
    if (!byContainer.has(key)) byContainer.set(key, { name: t.row.group ?? t.row.name, chips: t.row.chips, port: Number(t.row.endpoint?.split(':').pop()?.split('/')[0]) || null })
  }
  if (took) run.taken = [...byContainer.values()].map((t) => ({ ...t, state: 'stopped', error: null }))
  const k = secs / realSecs
  const every = Math.max(1, Math.round(rows.length / 10))
  const replay: ReplayLine[] = [
    ...(run.taken ?? []).map((t) => ({ at: 0, level: 'info', text: ` ✓ Stopped ${t.name} on chip ${t.chips.join(', ')} through tt (served again when the run ends)` })),
    { at: 0, level: 'info', text: `Training ${task.name} on ${where}: ${run.num_envs} envs × ${task.num_steps} steps × ${iterations} iterations, seed ${run.seed}` },
    { at: 0, level: 'info', text: `   run ${id} · ${dir}` },
    ...(recorded ? [] : [{ at: 0, level: 'info', text: '   (mock: no run of this task on this box to replay; a smooth curve towards its reference)' }]),
    ...rows.filter((_, i) => i % every === every - 1 || i === 0).map((r) => ({ at: Math.min(secs - 0.4, r.wall_s * k), level: 'info', text: `  (live) iteration ${r.iteration}/${iterations} · reward ${r.reward.toFixed(1)} · ${r.wall_s.toFixed(1)}s` })),
    { at: secs - 0.2, level: 'info', text: ` ✓ Trained ${task.name}  ${iterations}/${iterations} iterations · reward ${rows[rows.length - 1].reward.toFixed(1)}  ${realSecs.toFixed(1)}s` },
    { at: secs - 0.1, level: 'info', text: `   checkpoint  ${run.checkpoint}` },
    ...(run.taken ?? []).map((t) => ({ at: secs - 0.05, level: 'info', text: ` ✓ Served ${t.name} again on chip ${t.chips.join(', ')}${t.port ? `, port ${t.port}` : ''}` })),
  ]
  const plan: StagePlan[] = [{ name: 'train', label: `Train ${task.title}`, secs, count: { total: iterations, unit: 'iterations' } }]
  runs.set(id, { run: { ...run, finished_at: null }, rows, live: { since: performance.now(), secs }, took })
  const result = () => ({ ...view(runs.get(id)!).run }) as unknown as Record<string, unknown>
  return startJob2({ kind: 'train', skillId: null, plan, cli, replay, result: (el) => (el >= secs ? result() : null) })
}

// ------------------------------------------------------------------------------------------------- play
function startPlay(body: Record<string, unknown>) {
  const ref = typeof body.checkpoint === 'string' ? body.checkpoint : ''
  const e = runs.get(ref) ?? [...runs.values()].find((x) => x.run.checkpoint === ref || x.run.dir === ref)
  if (!e) throw refuse(404, 'not_found', `No checkpoint ${ref}`, 'Name a run id, a run directory or a .pt file.')
  const r = view(e).run
  if (r.state === 'running') throw refuse(409, 'bad_request', `${r.id} is still training`, 'Play it when it has saved its last checkpoint.')
  const episodes = typeof body.episodes === 'number' ? body.episodes : 64
  const cli = renderRobotics('sim', [], { checkpoint: r.id, episodes: body.episodes ? episodes : null })
  // train names a playback by its start: sim_YYYYMMDD-HHMMSS-task (UTC)
  const id = `sim_${new Date().toISOString().replace(/[-:]/g, '').replace(/\..*$/, '').replace('T', '-')}-${r.task}`
  const cart = r.task === 'cartpole'
  const dir = `${HOME}/data/sim/${id}`
  const result = {
    id, kind: 'checkpoint', task: r.task, checkpoint: r.checkpoint, run: r.id, trained_on: r.where,
    where: `the CPU: the policy with torch, in tt_rsl_rl's ${r.task} environment`, episodes, seed: 0, state: 'done',
    metrics: cart
      ? { episodes, steps_per_episode: 500, mean_return: 500, min_return: 500, max_return: 500, mean_length: 500, failed: 0 }
      : { episodes, mean_return: r.reward ?? 0 },
    check: cart ? { rule: 'the pole stays up for the whole 500-step episode', passed: episodes, of: episodes } : null,
    // `video` is where the command wrote it on the box; the API serves it at /api/robotics/sim/{id}/video. A <video>
    // element does not go through the mock's fetch, so the mock's URL is a copy of a real cart-pole playback from
    // train (sim_20261210-194443-cartpole, 64 of 64). It has no film of the other tasks: those show the path only.
    video: `${dir}/${r.task}.mp4`, video_url: cart ? '/mock/sim/cartpole.mp4' : null,
    dir, log: `${dir}/sim.log`, elapsed_s: 2.2, error: null,
  }
  const plan: StagePlan[] = [
    { name: 'load', label: 'Load the checkpoint', secs: 0.8, detail: r.checkpoint?.split('/').pop() },
    { name: 'episodes', label: `Play ${episodes} episodes`, secs: 4, count: { total: episodes, unit: 'episodes' } },
    { name: 'video', label: 'Write the video', secs: 1, detail: `${r.task}.mp4` },
  ]
  const total = plan.reduce((s, p) => s + p.secs, 0)
  return startJob2({ kind: 'sim', skillId: null, plan, cli, result: (el) => (el >= total ? (result as Record<string, unknown>) : null) })
}

// ----------------------------------------------------------------------------------------------- routes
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

/** `tt-robotics.mock.take-chips = 'unbuilt'`: a POST /train without take_chips, as main's before its field. */
function takesChips(): boolean {
  try {
    return localStorage.getItem('tt-robotics.mock.take-chips') !== 'unbuilt'
  } catch {
    return true
  }
}

export function trainRoutes(): Route[] {
  return [
    // FastAPI's own schema, read by the Train page to know whether POST /train takes `take_chips`
    ['GET', /^\/openapi\.json$/, () => ({ components: { schemas: { TrainBody: { properties: Object.fromEntries(['task', 'backend', 'chips', 'iterations', 'envs', 'seed', 'env', ...(takesChips() ? ['take_chips'] : [])].map((k) => [k, {}])) } } } })],
    ['GET', /^\/api\/robotics\/chips$/, ({ url }) => (built('GET', url), { chips: chips() })],
    ['GET', /^\/api\/robotics\/train\/tasks$/, ({ url }) => (built('GET', url), { tasks: TASKS, tool: TOOL })],
    ['GET', /^\/api\/robotics\/train\/runs$/, ({ url }) => (built('GET', url), { runs: [...runs.values()].map((e) => view(e).run).sort((a, b) => String(b.started_at).localeCompare(String(a.started_at))) })],
    ['GET', /^\/api\/robotics\/train\/runs\/([\w.-]+)\/metrics$/, ({ m, url }) => {
      built('GET', url)
      const e = runs.get(m[1])
      if (!e) throw new MockHttpError(404, 'not_found', `no run ${m[1]}`)
      return { rows: view(e).rows }
    }],
    ['POST', /^\/api\/robotics\/train$/, ({ url, body }) => {
      built('POST', url)
      const id = startTrain(asBody(body))
      return { job: snapshot2(id)! }
    }],
  ]
}

/** POST /sim with a checkpoint (the integrate mock answers POST /sim with a served model). */
export function playCheckpoint(body: Record<string, unknown>) {
  const id = startPlay(body)
  return { job: snapshot2(id)! }
}

/** Tests: back to the seeded runs. */
export function resetTrain() {
  seed()
}
