// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

// Mock mode: the robot v2 API (CONTRACT 3) and the robot steps of a skill's pipeline (CONTRACT 2c).
// Every rate carries a Wilson 95% interval, as the real one does. History is seeded so the pipeline,
// Runs and the result views have something real-looking to show.
import type { DatasetManifest, DeployInfo, EvalInfo, EvalSplit, ExportInfo, Rate, RobotAction, TrainMetricRow, TrainRunInfo } from '../api/types'
import { render, type Rendered } from './commands'
import { MockHttpError, unsupported } from './errors'
import { parseEpisodes, type Episode } from '../episodes'
import { latest2, snapshot2, startJob2, type StagePlan } from './jobs2'

/** Wilson score interval, 95%. */
export function wilson(k: number, n: number): [number, number] {
  if (n === 0) return [0, 1]
  const z = 1.959964
  const p = k / n
  const d = 1 + (z * z) / n
  const c = (p + (z * z) / (2 * n)) / d
  const h = (z * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n))) / d
  return [Math.max(0, Math.round((c - h) * 1000) / 1000), Math.min(1, Math.round((c + h) * 1000) / 1000)]
}

export const rate = (k: number, n: number): Rate => ({ k, n, rate: n ? Math.round((k / n) * 1000) / 1000 : 0, ci: wilson(k, n) })
/** tt_robotics_sim.stats.fmt_rate: '93/100 = 93% (95% CI 86.3-96.6)' */
const fmtRate = (r: Rate) => `${r.k}/${r.n} = ${Math.round(r.rate * 100)}% (95% CI ${(r.ci[0] * 100).toFixed(1)}-${(r.ci[1] * 100).toFixed(1)})`

// realistic preset; this build evaluates test_id only (test_ood needs held-out variation, M2)
const PRESET = { episodes: 1000, steps: 20000, seeds: 3, evalEpisodes: 100, splits: ['test_id'] }
const isoAgo = (secs: number) => new Date(Date.now() - secs * 1000).toISOString().replace(/\.\d{3}Z$/, 'Z')
const sha = (seed: string) => {
  let h = 2166136261
  let out = ''
  for (let i = 0; out.length < 64; i++) {
    h = Math.imul(h ^ (seed.charCodeAt(i % seed.length) + i), 16777619) >>> 0
    out += h.toString(16).padStart(8, '0')
  }
  return out.slice(0, 64)
}
const shortId = (p: string) => `${p}_${Math.random().toString(36).slice(2, 6)}`

interface RobotState {
  check: { ok: boolean; splits: Record<string, Rate>; job_id: string | null; task_hash: string; reason: string | null } | null
  datasets: DatasetManifest[]
  runs: (TrainRunInfo & { metrics: TrainMetricRow[] })[]
  evals: EvalInfo[]
  exports: ExportInfo[]
  deploy: (DeployInfo & { skill_id: string }) | null
}

const robots = new Map<string, RobotState>()
export function robotOf(skillId: string): RobotState {
  let r = robots.get(skillId)
  if (!r) robots.set(skillId, (r = { check: null, datasets: [], runs: [], evals: [], exports: [], deploy: null }))
  return r
}

function datasetDone(id: string, skillId: string, episodes: number, jobId: string | null, ageSecs: number): DatasetManifest {
  const kept = Math.round(episodes * 0.869)
  return {
    id,
    skill_id: skillId,
    task_hash: sha(skillId).slice(0, 12),
    source: 'scripted',
    observation: 'privileged',
    episodes,
    kept,
    generator: rate(kept, episodes),
    frames: kept * 475,
    frames_all: episodes * 468,
    robot_hours: Math.round(((kept * 475) / 30 / 3600) * 100) / 100,
    episode_length: { min: 301, median: 471, max: 449 + 201 },
    seed: 0,
    size_bytes: kept * 1_212_000,
    formats: ['npz', 'lerobot-v3'],
    lerobot_validated: true,
    validation: { lerobot: { ok: true, version: 'v3.0', episodes: kept, frames: kept * 475, errors: [] } },
    path: `~/.tt-robotics/data/skills/${skillId}/robot/datasets/${id}`,
    created_at: isoAgo(ageSecs),
    status: 'done',
    job_id: jobId,
  }
}

function metricsFor(seeds: number, steps: number): TrainMetricRow[] {
  const rows: TrainMetricRow[] = []
  for (let seed = 0; seed < seeds; seed++) {
    for (let step = 500; step <= steps; step += 500) {
      const noise = 0.004 * Math.sin(step / 700 + seed * 1.9)
      const loss = 0.028 + 0.62 * Math.exp(-step / 2600) + noise + seed * 0.0015
      const warm = Math.min(1, step / 1000)
      const lr = Math.round(3e-4 * warm * 0.5 * (1 + Math.cos((Math.PI * step) / steps)) * 1e7) / 1e7
      const val = step % (steps >= 20000 ? 5000 : 2500) === 0
      const simK = val ? Math.min(50, Math.round(50 * (1 - Math.exp(-step / 4200)) + (seed === 1 ? 1 : 0))) : null
      rows.push({
        seed,
        step,
        loss: Math.round(loss * 10000) / 10000,
        val_loss: Math.round((loss * 1.12 + 0.004) * 10000) / 10000,
        lr,
        sim_val_k: simK,
        sim_val_n: val ? 50 : null,
        samples_per_s: 4100 + Math.round(180 * Math.sin(step / 1300 + seed)),
      })
    }
  }
  return rows
}

function trainDone(id: string, ds: DatasetManifest, jobId: string | null, ageSecs: number, steps = PRESET.steps, seeds = PRESET.seeds) {
  const metrics = metricsFor(seeds, steps)
  const best = metrics.filter((m) => m.sim_val_k != null).sort((a, b) => b.sim_val_k! - a.sim_val_k! || a.loss - b.loss)[0]
  const ids = Array.from({ length: seeds }, (_, i) => i)
  return {
    id,
    dataset_id: ds.id,
    policy: 'bc-mlp',
    config: { policy: 'bc-mlp', steps, seeds: ids, batch: 512, lr: 0.001, warmup: 500, ema: 0.999, device: 'cpu' },
    device: 'cpu',
    seeds: ids,
    best: { seed: best.seed, step: best.step, sim_val: rate(best.sim_val_k!, best.sim_val_n!), val_loss: best.val_loss, path: `runs/${id}/seed${best.seed}/best.pt` },
    seeds_summary: Array.from({ length: seeds }, (_, seed) => {
      const rows = metrics.filter((m) => m.seed === seed)
      const sv = rows.filter((m) => m.sim_val_k != null).sort((a, b) => b.sim_val_k! - a.sim_val_k! || a.loss - b.loss)[0]
      const last = rows[rows.length - 1]
      return { seed, best_step: sv?.step ?? null, best_sim_val: sv ? rate(sv.sim_val_k!, sv.sim_val_n!) : null, best_val_loss: sv?.val_loss ?? null, final_loss: last?.loss ?? null, final_val_loss: last?.val_loss ?? null, checkpoints: rows.filter((m) => m.sim_val_k != null).map((m) => ({ step: m.step, sim_val: rate(m.sim_val_k!, m.sim_val_n!), val_loss: m.val_loss })) }
    }),
    data: { train_episodes: Math.round(ds.kept * 0.9), val_episodes: ds.kept - Math.round(ds.kept * 0.9), train_frames: Math.round(ds.frames * 0.9) },
    files: ['best.pt', 'config.json', 'manifest.json', 'metrics.csv', 'model_card.md'],
    status: 'done',
    created_at: isoAgo(ageSecs),
    job_id: jobId,
    metrics,
  }
}

function tts(n: number, base: number) {
  return Array.from({ length: n }, (_, i) => Math.round((base + 2.4 * Math.sin(i * 1.7) + (i % 5) * 0.3) * 10) / 10)
}

function split(name: string, k: number, n: number, baseK: number, failures: Record<string, number>, reasons: [string, number][]): EvalSplit {
  const r = rate(k, n)
  const diff = (k - baseK) / n
  // a: both succeed, b: policy only, c: baseline only, d: neither
  const b = 1
  const c = baseK - k + b
  return {
    name,
    ...r,
    baseline: rate(baseK, n),
    paired: { diff: Math.round(diff * 1e6) / 1e6, ci: [Math.round((diff - 0.0566) * 1e6) / 1e6, Math.round((diff + 0.0221) * 1e6) / 1e6], mcnemar_p: 0.375, table: { a: k - b, b, c, d: n - k - c } },
    failures,
    top_reasons: reasons,
    failed_seeds: [3000006, 3000041, 3000077],
    time_to_success_s: tts(k, 11.8),
    tasks_completed: k * 6 + 7,
  }
}

function evalDone(id: string, target: string, jobId: string | null, ageSecs: number): EvalInfo {
  return {
    id,
    target,
    baseline: 'scripted',
    task_hash: sha('sk').slice(0, 12),
    splits: [split('test_id', 97, 100, 99, { dropped: 2, timeout_place: 1 }, [['bracket slipped from the gripper on transfer', 2], ['ran out of time placing the last bolt', 1]])],
    seconds: 214,
    workers: 6,
    episodes_url: `/api/v2/robot/artifacts/${id}/download?file=episodes.csv`,
    failure_media: [],
    status: 'done',
    created_at: isoAgo(ageSecs),
    job_id: jobId,
  }
}

/** ROS 2 topics an MCAP export writes (sim/tt_robotics_sim/datasets/ros2.py). */
const MCAP_TOPICS: [string, string, number][] = [
  ['/joint_states', 'sensor_msgs/msg/JointState', 30],
  ['/tf', 'tf2_msgs/msg/TFMessage', 30],
  ['/tf_static', 'tf2_msgs/msg/TFMessage', 0],
  ['/tt_robotics/joint_command', 'std_msgs/msg/Float64MultiArray', 30],
  ['/tt_robotics/gripper_command', 'std_msgs/msg/Float64', 30],
  ['/tt_robotics/phase', 'std_msgs/msg/String', 0],
  ['/tt_robotics/task', 'std_msgs/msg/String', 0],
  ['/tt_robotics/episode', 'std_msgs/msg/String', 0],
]

function exportDone(id: string, source: string, format: string, jobId: string | null, ageSecs: number): ExportInfo {
  const episodes = 869
  const frames = 412_775
  const lerobot = [
    { path: 'meta/info.json', bytes: 3_112, sha256: sha(id + 'info') },
    { path: 'meta/stats.json', bytes: 18_204, sha256: sha(id + 'stats') },
    { path: 'meta/tasks.jsonl', bytes: 211, sha256: sha(id + 'tasks') },
    { path: 'data/chunk-000/file-000.parquet', bytes: 1_048_576_000, sha256: sha(id + 'pq') },
    { path: 'consent.json', bytes: 402, sha256: sha(id + 'consent') },
  ]
  const files =
    format === 'npz'
      ? [
          { path: 'episodes.npz', bytes: 21_328_993, sha256: sha(id + 'npz') },
          { path: 'meta.json', bytes: 2_210, sha256: sha(id + 'meta') },
          { path: 'task.json', bytes: 1_804, sha256: sha(id + 'task') },
        ]
      : format === 'mcap'
        ? Array.from({ length: episodes }, (_, i) => ({ path: `episode_${String(i).padStart(6, '0')}.mcap`, bytes: 1_180_000 + ((i * 7919) % 90_000), sha256: sha(`${id}mcap${i}`) }))
        : format === 'onnx'
          ? [
              { path: 'policy.onnx', bytes: 2_271_904, sha256: sha(id + 'onnx') },
              { path: 'policy.onnx.json', bytes: 1_533, sha256: sha(id + 'onnxjson') },
            ]
          : lerobot
  // as the backend: a sentence for npz, the check's report otherwise
  const validation: ExportInfo['validation'] =
    format === 'npz'
      ? { ok: true, detail: 'episodes.npz with every episode and the TCP-chunk labels' }
      : format === 'mcap'
        ? { ok: true, detail: { episodes, files_read_back: episodes, failed: [] } }
        : format === 'onnx'
          ? { ok: true, detail: { max_abs_err: 2.4e-7, tolerance: 1e-4, samples: 8, runtime: 'onnxruntime' } }
          : { ok: true, detail: { ok: true, version: format === 'lerobot-v21' ? 'v2.1' : 'v3.0', episodes, frames, errors: [], checks: ['info', 'stats', 'tasks', 'episodes', 'data', 'frames'] } }
  return {
    id,
    source,
    format,
    files,
    validation,
    ...(format === 'mcap' ? { topics: MCAP_TOPICS.map(([topic, type, perFrame]) => ({ topic, type, messages: perFrame ? frames : episodes })) } : {}),
    status: 'done',
    created_at: isoAgo(ageSecs),
    job_id: jobId,
  }
}

function localStorageFlag(key: string) {
  try {
    return localStorage.getItem(key) === '1'
  } catch {
    return false
  }
}

// ------------------------------------------------------------------------------------- the jobs
const PLANS: Record<string, (p: Record<string, unknown>) => StagePlan[]> = {
  task_check: (p) => [
    { name: 'load', label: 'Load the task', secs: 0.5, detail: 'kit 6 parts, 4 splits' },
    { name: 'check', label: 'Run the scripted expert', secs: 2.5, detail: 'train 20/20, val 20/20, test_id 19/20', count: { total: Number(p.episodes ?? 20) * 3, unit: 'episodes' }, models: ['MuJoCo@cpu'] },
  ],
  dataset: (p) => [
    { name: 'program', label: 'Read the robot program', secs: 0.5, detail: '6 picks, 6 places' },
    { name: 'generate', label: 'Generate episodes', secs: 6, detail: `${Math.round(Number(p.episodes ?? PRESET.episodes) * 0.869)} kept`, count: { total: Number(p.episodes ?? PRESET.episodes), unit: 'episodes' }, models: ['MuJoCo@cpu'] },
    { name: 'write', label: 'Write LeRobot v3', secs: 1.2, detail: '1.05 GB' },
    { name: 'validate', label: 'Validate', secs: 0.6, detail: 'schema valid' },
  ],
  train_v2: (p) => [
    { name: 'load', label: 'Load the dataset', secs: 0.6, detail: '869 episodes, split by episode' },
    { name: 'fit', label: `Train ${p.seeds ?? PRESET.seeds} seeds`, secs: 9, detail: 'loss 0.029', count: { total: Number(p.steps ?? PRESET.steps), unit: 'steps' }, models: ['PyTorch@cpu'] },
    { name: 'simval', label: 'Simulated validation', secs: 1.5, detail: 'best: seed 1, step 17500, 50/50', models: ['MuJoCo@cpu'] },
    { name: 'save', label: 'Save checkpoints', secs: 0.4, detail: '3 checkpoints' },
  ],
  eval: (p) => [
    { name: 'start', label: 'Start the simulator', secs: 0.6, detail: '6 workers' },
    { name: 'episodes', label: 'Run episodes', secs: 5, detail: 'test_id 97/100 against scripted 99/100', count: { total: Number(p.episodes ?? PRESET.evalEpisodes) * ((p.splits as string[] | undefined)?.length ?? 1) * 2, unit: 'episodes' }, models: ['MuJoCo@cpu'] },
    { name: 'summarise', label: 'Summarise', secs: 0.4, detail: 'Wilson intervals, paired against scripted' },
  ],
  export: () => [
    { name: 'collect', label: 'Collect', secs: 0.6, detail: '869 episodes' },
    { name: 'write', label: 'Write', secs: 1.5, detail: '5 files, 1.05 GB' },
    { name: 'validate', label: 'Validate', secs: 0.8, detail: 'schema valid' },
  ],
  soak: (p) => [{ name: 'soak', label: 'Closed-loop soak against the server', secs: 3, detail: `${Number(p.minutes ?? 30)} min of test_id episodes`, count: { total: Math.max(1, Math.round(Number(p.minutes ?? 30) * 3)), unit: 'episodes' }, models: ['MuJoCo@cpu', 'ONNX Runtime@cpu'] }],
  deploy: () => [
    { name: 'start', label: 'Start the policy server', secs: 1, detail: 'http://127.0.0.1:21031' },
    { name: 'parity', label: 'Check parity', secs: 1.5, detail: 'max |Δ| 2.1e-6 over 200 observations' },
    { name: 'latency', label: 'Measure latency', secs: 1, detail: 'p50 1.8 ms, p99 4.6 ms' },
  ],
}

function start(kind: string, skillId: string, params: Record<string, unknown>, cli: Rendered | null, extra: Partial<Parameters<typeof startJob2>[0]> = {}) {
  return startJob2({ kind, skillId, plan: PLANS[kind](params), cli, queuedSecs: Number(params.__queued ?? 0.5), ...extra })
}

/** How long a step's job takes in the mock (for a run job to chain them). */
export function stepSecs(kind: string, params: Record<string, unknown> = {}) {
  return PLANS[kind](params).reduce((a, p) => a + p.secs, 0)
}

const INTERRUPTED = {
  stage: 'episodes',
  atFrac: 0.4,
  card: {
    cause: 'The app stopped while this job ran',
    detail: 'TT-Robotics was restarted or stopped mid-job.',
    evidence: 'last stage: Run episodes',
    consequence: 'The job did not finish; nothing after its last stage ran.',
  },
}

export function startTaskCheck(skillId: string, body: Record<string, unknown>) {
  const r = robotOf(skillId)
  const job_id = start('task_check', skillId, body, render('task check', [skillId]), {
    onDone: () => {
      r.check = { ok: true, job_id, task_hash: sha(skillId).slice(0, 12), reason: null, splits: { train: rate(20, 20), val: rate(20, 20), test_id: rate(19, 20) } }
    },
  })
  return { job_id }
}

export function startDataset(skillId: string, body: Record<string, unknown>) {
  const r = robotOf(skillId)
  const id = shortId('ds')
  const episodes = Number(body.episodes ?? PRESET.episodes)
  const job_id = start('dataset', skillId, body, render('dataset build', [skillId], { preset: String(body.preset ?? 'realistic'), episodes }), {
    onDone: () => Object.assign(r.datasets.find((d) => d.id === id)!, datasetDone(id, skillId, episodes, job_id, 0)),
    onFail: () => (r.datasets.find((d) => d.id === id)!.status = 'failed'),
    onCancel: () => (r.datasets.find((d) => d.id === id)!.status = 'cancelled'),
  })
  r.datasets.unshift({ ...datasetDone(id, skillId, episodes, job_id, 0), kept: 0, frames: 0, status: 'running', lerobot_validated: false })
  return { job_id, dataset_id: id }
}

export function findDataset(id: string) {
  for (const [skillId, r] of robots) {
    const d = r.datasets.find((x) => x.id === id)
    if (d) return { skillId, r, d }
  }
  return null
}

export function startTrain(datasetId: string, body: Record<string, unknown>) {
  const found = findDataset(datasetId)
  if (!found) return null
  const { skillId, r, d } = found
  const id = shortId('tr')
  const steps = Number(body.steps ?? PRESET.steps)
  const seeds = Number(body.seeds ?? PRESET.seeds)
  const job_id = start('train_v2', skillId, body, render('train', [datasetId], { steps, seeds, preset: body.preset === 'realistic' ? null : (body.preset as string) }), {
    onDone: () => Object.assign(r.runs.find((x) => x.id === id)!, trainDone(id, d, job_id, 0, steps, seeds)),
    onFail: () => (r.runs.find((x) => x.id === id)!.status = 'failed'),
    onCancel: () => (r.runs.find((x) => x.id === id)!.status = 'cancelled'),
  })
  r.runs.unshift({ ...trainDone(id, d, job_id, 0, steps, seeds), best: null, status: 'running', metrics: [] })
  return { job_id, run_id: id }
}

export function findRun(id: string) {
  for (const [skillId, r] of robots) {
    const t = r.runs.find((x) => x.id === id)
    if (t) return { skillId, r, t }
  }
  return null
}

export function startEval(body: Record<string, unknown>) {
  const skillId = String(body.skill_id ?? '')
  const r = robotOf(skillId)
  const target = String(body.target ?? '')
  if (target === 'gr00t' || target === 'replay') throw unsupported(`Evaluating ${target} is not in this build yet.`, 'Evaluate a trained run or the scripted expert.')
  const splits0 = (body.splits as string[] | undefined) ?? PRESET.splits
  if (splits0.some((x) => x.replace('-', '_') === 'test_ood')) throw unsupported('test_ood needs held-out variation, which this task does not have yet.', 'Evaluate on test_id.')
  const id = shortId('ev')
  const splits = (body.splits as string[] | undefined) ?? PRESET.splits
  const episodes = Number(body.episodes ?? PRESET.evalEpisodes)
  const job_id = start('eval', skillId, body, render('eval', [target], { skill: skillId, split: splits.map((s) => s.replace('_', '-')), episodes, baseline: (body.baseline as string) ?? null }), {
    onDone: () => Object.assign(r.evals.find((x) => x.id === id)!, evalDone(id, target, job_id, 0)),
    onFail: () => (r.evals.find((x) => x.id === id)!.status = 'failed'),
    onCancel: () => (r.evals.find((x) => x.id === id)!.status = 'cancelled'),
  })
  r.evals.unshift({ ...evalDone(id, target, job_id, 0), splits: [], status: 'running' })
  return { job_id, eval_id: id }
}

export function startExport(body: Record<string, unknown>) {
  const source = String(body.source ?? '')
  const format = String(body.format ?? 'lerobot')
  // as the app (robot M2): GR00T is not available; MCAP and ONNX need the robot extra
  if (format === 'gr00t') throw unsupported('--format gr00t is not available yet (DECISIONS 37)', 'export lerobot (v3.0), lerobot-v21, mcap or npz')
  if ((format === 'mcap' || format === 'onnx') && localStorageFlag('tt-robotics.mock.noextra')) {
    const need = format === 'onnx' ? 'onnx' : 'mcap_ros2'
    throw unsupported(`--format ${format} needs the ${need} package, which is not installed here`, "install TT-Robotics' robot extra, or export lerobot (v3.0), lerobot-v21 or npz")
  }
  // onnx exports a training run, the others a dataset
  const wantRun = format === 'onnx'
  if (wantRun !== source.startsWith('tr_')) throw new MockHttpError(400, 'bad_request', `--format ${format} exports a ${wantRun ? 'training run (tr_...)' : 'dataset (ds_...)'}`)
  const found = wantRun
    ? (() => {
        const t = findRun(source)
        return t ? { skillId: t.skillId, r: t.r } : null
      })()
    : findDataset(source)
  if (!found) return null
  const { skillId, r } = found
  const id = shortId('ex')
  const job_id = start('export', skillId, body, render('export', [source], { format }), {
    onDone: () => Object.assign(r.exports.find((x) => x.id === id)!, exportDone(id, source, format, job_id, 0)),
    onFail: () => (r.exports.find((x) => x.id === id)!.status = 'failed'),
  })
  r.exports.unshift({ ...exportDone(id, source, format, job_id, 0), files: [], validation: null, status: 'running' })
  return { job_id, export_id: id }
}

export function startDeploy(body: Record<string, unknown>): { job_id: string; id: string } | null {
  const runId = String(body.run_id ?? '')
  const found = findRun(runId)
  if (!found) return null
  const { skillId, r } = found
  const id = shortId('dp')
  const port = Number(body.port ?? 21031)
  const job_id = start('deploy', skillId, body, render('deploy', [runId]), {
    onDone: () => {
      // one server per box, as the app: a new deploy replaces the last
      for (const other of robots.values()) other.deploy = null
      r.deploy = {
        id, skill_id: skillId, run_id: runId, target: 'cpu', url: `http://127.0.0.1:${port}`, port, healthy: true, running: true,
        parity: { ok: true, max_abs_err: 2.1e-6, tolerance: 1e-4, samples: 8, backend: 'onnxruntime' },
        latency_ms: { p50: 1.8, p99: 4.6 }, ready_s: 2.4, started_at: isoAgo(0), stopped_at: null, soak: null,
      }
    },
  })
  return { job_id, id }
}

/** `POST /api/v2/robot/deploy/soak`: closed-loop episodes against the deployed server, as a `soak` job. */
export function startSoak(body: Record<string, unknown>) {
  const found = [...robots.entries()].find(([, r]) => r.deploy?.running && r.deploy.healthy)
  if (!found) throw new MockHttpError(409, 'not_ready', 'nothing healthy is deployed; deploy a run first')
  const minutes = Number(body.minutes ?? 30)
  if (!(minutes >= 0.05 && minutes <= 1440)) throw new MockHttpError(400, 'bad_request', 'minutes must be between 0.05 and 1440')
  const [skillId, r] = found
  const dep = r.deploy!
  const episodes = Math.max(1, Math.round(minutes * 3))
  const job_id = start('soak', skillId, { minutes }, render('deploy', [dep.run_id], { soak: `${minutes}m` }), {
    onDone: () => {
      if (r.deploy) r.deploy.soak = { seconds: minutes * 60, episodes, success: rate(episodes - 1, episodes), queries: episodes * 410, errors: 0, timeouts: 0, late: 2, latency_ms: { p50: 2.1, p99: 5.8, max: 9.4 }, fallbacks: 0, holds: 3, lost: 0 }
    },
  })
  return { job_id }
}

/** `DELETE /api/v2/robot/deploy`: the server stops; its record stays, stopped. */
export function stopDeploy() {
  for (const r of robots.values()) if (r.deploy) Object.assign(r.deploy, { running: false, healthy: false, stopped_at: isoAgo(0) })
}

export function currentDeploy() {
  for (const r of robots.values()) if (r.deploy) return r.deploy
  return null
}

// ------------------------------------------------------------------------------------- history
/** sk_sort has been through task, dataset, train and eval; its export is next. sk_bearing has a
 *  dataset and a GR00T baseline that failed (GR00T is not serving). */
export function seedRobot() {
  const sort = robotOf('sk_sort')
  const check = startJob2({ kind: 'task_check', skillId: 'sk_sort', plan: PLANS.task_check({}), cli: render('task check', ['sk_sort']), ageSecs: 7200 })
  sort.check = { ok: true, job_id: check, task_hash: sha('sk_sort').slice(0, 12), reason: null, splits: { train: rate(20, 20), val: rate(20, 20), test_id: rate(19, 20) } }
  const dsJob = startJob2({ kind: 'dataset', skillId: 'sk_sort', plan: PLANS.dataset({}), cli: render('dataset build', ['sk_sort'], { preset: 'realistic', episodes: 1000 }), ageSecs: 6900 })
  const ds = datasetDone('ds_8k2m', 'sk_sort', 1000, dsJob, 6900)
  sort.datasets.push(ds)
  const trJob = startJob2({ kind: 'train_v2', skillId: 'sk_sort', plan: PLANS.train_v2({}), cli: render('train', ['ds_8k2m'], { steps: 20000, seeds: 3 }), ageSecs: 6400 })
  sort.runs.push(trainDone('tr_5q1x', ds, trJob, 6400))
  const evJob = startJob2({ kind: 'eval', skillId: 'sk_sort', plan: PLANS.eval({}), cli: render('eval', ['tr_5q1x'], { skill: 'sk_sort', split: ['test-id'], episodes: 100, baseline: 'scripted' }), ageSecs: 5200 })
  sort.evals.push(evalDone('ev_3m9c', 'tr_5q1x', evJob, 5200))

  const bearing = robotOf('sk_bearing')
  const dsJob2 = startJob2({ kind: 'dataset', skillId: 'sk_bearing', plan: PLANS.dataset({ episodes: 200 }), cli: render('dataset build', ['sk_bearing'], { preset: 'quick', episodes: 200 }), ageSecs: 3000 })
  const ds2 = datasetDone('ds_2h7p', 'sk_bearing', 200, dsJob2, 3000)
  bearing.datasets.push(ds2)
  const trJob2 = startJob2({ kind: 'train_v2', skillId: 'sk_bearing', plan: PLANS.train_v2({ steps: 5000, seeds: 1 }), cli: render('train', ['ds_2h7p'], { steps: 5000, seeds: 1, preset: 'quick' }), ageSecs: 2700 })
  bearing.runs.push(trainDone('tr_9b2d', ds2, trJob2, 2700, 5000, 1))
  const evJob2 = startJob2({
    kind: 'eval',
    skillId: 'sk_bearing',
    plan: PLANS.eval({}),
    cli: render('eval', ['tr_9b2d'], { skill: 'sk_bearing', split: ['test-id'], episodes: 100, baseline: 'scripted' }),
    // what the app records for a job a restart cut short (failures.interrupted)
    fail: INTERRUPTED,
    ageSecs: 900,
  })
  bearing.evals.push({ ...evalDone('ev_7t4k', 'tr_9b2d', evJob2, 900), splits: [], status: 'failed' })
  // finish the seeded jobs now, so they read as history
  for (const id of [check, dsJob, trJob, evJob, dsJob2, trJob2, evJob2]) snapshot2(id)
}

// --------------------------------------------------------------------- the skill's robot steps
type St = { status: string; job_id: string | null; summary: string; runs_on: string; cli: { verb: string; args: string[]; opts?: Record<string, unknown> } | null; run: { method: string; path: string; params: Record<string, unknown> } | null }

const statusOf = (m: { status?: string } | undefined | null) => (m?.status === 'done' ? 'done' : m?.status === 'failed' ? 'failed' : m?.status === 'cancelled' ? 'cancelled' : m?.status === 'running' ? 'running' : 'idle')

/** A port of `tt-robotics.robot.api.pipeline_state` (CONTRACT 2c). */
export function pipelineState(skillId: string): Record<string, St> {
  const r = robotOf(skillId)
  const ds = r.datasets[0]
  const dsDone = r.datasets.find((d) => d.status === 'done')
  const tr = r.runs[0]
  const trDone = r.runs.find((t) => t.status === 'done')
  const ev = r.evals[0]
  const ex = r.exports[0]
  const activeCheck = latest2(skillId, 'task_check')
  const checking = activeCheck && (activeCheck.status === 'running' || activeCheck.status === 'queued' || activeCheck.status === 'cancelling')
  const live = (jobId: string | null | undefined, fallback: string) => {
    const j = jobId ? snapshot2(jobId, false) : null
    if (j && (j.status === 'queued' || j.status === 'running' || j.status === 'cancelling')) return j.status === 'cancelling' ? 'running' : j.status
    return fallback
  }
  const out: Record<string, St> = {}
  out.task = {
    status: checking ? activeCheck!.status : r.check ? (r.check.ok ? 'done' : 'failed') : 'idle',
    job_id: checking ? activeCheck!.id : (r.check?.job_id ?? null),
    summary: r.check ? `expert on train ${fmtRate(r.check.splits.train)}` : '',
    runs_on: 'cpu',
    cli: { verb: 'task check', args: [skillId], opts: {} },
    run: { method: 'POST', path: `/api/v2/robot/${skillId}/task/check`, params: { episodes: 20 } },
  }
  out.dataset = {
    status: live(ds?.job_id, statusOf(ds)),
    job_id: ds?.job_id ?? null,
    summary: ds && ds.status === 'done' ? `${ds.kept}/${ds.episodes} episodes kept, ${ds.frames.toLocaleString('en-US')} frames, LeRobot v3 ${ds.lerobot_validated ? 'validated' : 'not validated'}` : '',
    runs_on: 'cpu',
    cli: { verb: 'dataset build', args: [skillId], opts: { preset: 'realistic' } },
    run: { method: 'POST', path: `/api/v2/robot/${skillId}/datasets`, params: { preset: 'realistic', episodes: PRESET.episodes, source: 'scripted', workers: 6, seed: 0 } },
  }
  out.train = {
    status: live(tr?.job_id, statusOf(tr)),
    job_id: tr?.job_id ?? null,
    summary: tr?.best ? `best seed ${tr.best.seed} @ step ${tr.best.step}${tr.best.sim_val ? `, sim-val ${fmtRate(tr.best.sim_val)}` : ''}` : dsDone ? '' : 'Build a dataset first',
    runs_on: 'cpu',
    cli: dsDone ? { verb: 'train', args: [dsDone.id], opts: { steps: PRESET.steps, seeds: PRESET.seeds } } : null,
    run: dsDone ? { method: 'POST', path: `/api/v2/robot/datasets/${dsDone.id}/train`, params: { preset: 'realistic', steps: PRESET.steps, seeds: PRESET.seeds, policy: 'bc-mlp', device: 'cpu' } } : null,
  }
  out.eval = {
    status: live(ev?.job_id, statusOf(ev)),
    job_id: ev?.job_id ?? null,
    summary: ev?.splits.length ? ev.splits.map((s) => `${s.name} ${fmtRate(s)}`).join('; ') : ev?.status === 'failed' ? 'The app stopped while this job ran' : trDone ? '' : 'Train a policy first',
    runs_on: 'cpu',
    cli: trDone ? { verb: 'eval', args: [trDone.id], opts: { skill: skillId, split: PRESET.splits.map((x) => x.replace('_', '-')), episodes: PRESET.evalEpisodes, baseline: 'scripted' } } : null,
    run: trDone ? { method: 'POST', path: '/api/v2/robot/evals', params: { skill_id: skillId, target: trDone.id, splits: PRESET.splits, episodes: PRESET.evalEpisodes, workers: 6, baseline: 'scripted' } } : null,
  }
  out.export = {
    status: live(ex?.job_id, statusOf(ex)),
    job_id: ex?.job_id ?? null,
    summary: ex && ex.status === 'done' ? `${ex.format}: ${ex.files.length} files, ${ex.validation?.ok ? 'valid' : 'not validated'}` : dsDone ? '' : 'Build a dataset first',
    runs_on: 'cpu',
    cli: dsDone ? { verb: 'export', args: [dsDone.id], opts: { format: 'lerobot' } } : null,
    run: dsDone ? { method: 'POST', path: '/api/v2/robot/exports', params: { source: dsDone.id, format: 'lerobot' } } : null,
  }
  const dep = r.deploy
  // as the app: a running soak is the deploy step's job
  const soakJob = latest2(skillId, 'soak')
  const depJob = soakJob && (soakJob.status === 'running' || soakJob.status === 'queued') ? soakJob : latest2(skillId, 'deploy')
  const depActive = depJob && (depJob.status === 'running' || depJob.status === 'queued')
  out.deploy = {
    status: depActive ? depJob!.status : dep?.healthy ? 'done' : depJob?.status === 'failed' ? 'failed' : 'idle',
    job_id: depJob?.id ?? null,
    summary: dep?.running ? `serving ${dep.run_id} at ${dep.url}, parity ok, p50 ${dep.latency_ms?.p50} ms` : dep ? `stopped ${dep.run_id}` : trDone ? '' : 'Train a policy first',
    runs_on: 'cpu',
    cli: trDone ? { verb: 'deploy', args: [trDone.id], opts: {} } : null,
    run: trDone ? { method: 'POST', path: '/api/v2/robot/deploy', params: { run_id: trDone.id, target: 'cpu', port: 21031 } } : null,
  }
  return out
}

export function overview(skillId: string, program: RobotAction[] | null = null) {
  const r = robotOf(skillId)
  // as the app: the task's objects and bins from the program, the spawn region and horizon of the spec
  const objects = [...new Set((program ?? []).filter((a) => a.object).map((a) => a.object!))]
  const bins = [...new Set((program ?? []).filter((a) => a.target).map((a) => a.target!))]
  const tasks = (program ?? []).flatMap((a, i, all) => (a.op === 'pick' && all[i + 1]?.op === 'place' ? [`${a.object} -> ${all[i + 1].target}`] : []))
  return {
    skill_id: skillId,
    program,
    task: {
      check: r.check,
      hash: program ? sha(skillId).slice(0, 12) : undefined,
      summary: program ? { task_hash: sha(skillId).slice(0, 12), tasks, objects: objects.map((o) => `${o} (box)`), bins, spawn: { x: [0.32, 0.5] as [number, number], y: [-0.24, 0.24] as [number, number] }, observation: 'privileged', horizon_s: 15 * Math.max(1, tasks.length) } : null,
      saved: Boolean(program),
    },
    datasets: r.datasets,
    runs: r.runs.map(({ metrics: _m, ...rest }) => rest),
    evals: r.evals,
    exports: r.exports,
    deploy: r.deploy,
    presets: { quick: { dataset: { episodes: 200 }, train: { steps: 5000, seeds: 1 } }, realistic: { dataset: { episodes: 1000 }, train: { steps: 20000, seeds: 3 }, eval: { episodes: 100, splits: PRESET.splits } } },
  }
}

/** First seed of each split (the task spec's `splits`). */
const SPLIT_SEED: Record<string, number> = { train: 1_000_000, val: 2_000_000, test_id: 3_000_000, test_ood: 4_000_000 }

const csvField = (v: string | number | boolean | null) => {
  const t = v == null ? '' : typeof v === 'boolean' ? (v ? 'True' : 'False') : String(v)
  return /[",\n]/.test(t) ? `"${t.replace(/"/g, '""')}"` : t
}

/**
 * An eval's `episodes.csv`, as the app writes it, consistent with its splits: the policy fails on
 * `failed_seeds`, the baseline on the seeds the paired table implies.
 */
export function episodesCsv(id: string): string | null {
  const ev = findEval(id)
  if (!ev || ev.status !== 'done') return null
  const rows = ['split,arm,seed,success,steps,seconds,tasks_done,regrasps,category,reason']
  const row = (split: string, arm: string, seed: number, ok: boolean, category: string | null, reason: string | null) => {
    const steps = 270 + ((seed * 37) % 120) + (ok ? 0 : 150)
    rows.push([split, arm, seed, ok, steps, Math.round((steps / 30) * 1000) / 1000, ok ? 1 : 0, ok ? 0 : 1, category, reason].map(csvField).join(','))
  }
  for (const s of ev.splits) {
    const first = SPLIT_SEED[s.name] ?? 3_000_000
    const seeds = Array.from({ length: s.n }, (_, i) => first + i)
    const failed = s.failed_seeds?.length === s.n - s.k ? s.failed_seeds : seeds.filter((_, i) => i % Math.max(1, Math.floor(s.n / Math.max(1, s.n - s.k))) === 6).slice(0, s.n - s.k)
    const cats = Object.entries(s.failures).flatMap(([c, n]) => Array<string>(n).fill(c))
    const reasons = (s.top_reasons ?? []).flatMap(([r, n]) => Array<string>(n).fill(r))
    failed.forEach((seed, i) => row(s.name, 'target', seed, false, cats[i] ?? 'other', reasons[i] ?? null))
    for (const seed of seeds) if (!failed.includes(seed)) row(s.name, 'target', seed, true, null, null)
    if (!s.baseline) continue
    // the baseline fails on d seeds the policy also failed and on b seeds where only the policy succeeded
    const both = s.paired?.table?.d ?? 0
    const baseFails = [...failed.slice(0, both), ...seeds.filter((x) => !failed.includes(x)).filter((_, i) => i % 37 === 20)].slice(0, s.n - s.baseline.k)
    for (const seed of seeds) {
      const ok = !baseFails.includes(seed)
      row(s.name, 'baseline', seed, ok, ok ? null : 'timeout_pick', ok ? null : 'ran out of time picking the bracket')
    }
  }
  return rows.join('\n') + '\n'
}

/** Watched episodes (DECISIONS 38), by run id: the robot socket replays them and checks the row. */
const watches = new Map<string, { eval_id: string; split: string; seed: number; arm: string; row: Episode }>()

export function watchOf(runId: string) {
  return watches.get(runId) ?? null
}

/** `POST /api/v2/robot/evals/{id}/watch`: one evaluated episode, re-run for the arm viewer. */
export function startWatch(evalId: string, body: Record<string, unknown>) {
  const ev = findEval(evalId)
  if (!ev) throw new MockHttpError(404, 'not_found', `no eval ${evalId}`)
  const csv = episodesCsv(evalId)
  if (ev.status !== 'done' || !csv) throw new MockHttpError(409, 'not_ready', `${evalId} is not done`)
  const split = String(body.split ?? 'test_id').replace('-', '_')
  const arm = String(body.arm ?? 'target')
  const seed = Number(body.seed)
  if (!Number.isInteger(seed)) throw new MockHttpError(400, 'bad_request', 'seed must be the episode\'s seed (a whole number, from episodes.csv)')
  const row = parseEpisodes(csv).find((e) => e.split === split && e.arm === arm && e.seed === seed)
  if (!row) throw new MockHttpError(400, 'bad_request', `${evalId} has no ${arm} episode on ${split} with seed ${seed}`)
  const run_id = shortId('rr')
  watches.set(run_id, { eval_id: evalId, split, seed, arm, row })
  return { run_id, ws: `/ws/robot/${run_id}`, episode: row }
}

export function findEval(id: string) {
  for (const r of robots.values()) {
    const e = r.evals.find((x) => x.id === id)
    if (e) return e
  }
  return null
}

export function findExport(id: string) {
  for (const r of robots.values()) {
    const e = r.exports.find((x) => x.id === id)
    if (e) return e
  }
  return null
}
