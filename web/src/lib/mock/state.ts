// In-memory state for mock mode. Jobs advance with wall-clock time (jobs2.ts), so polling and sockets agree.
import type { EvalTrial, Job, LibraryItem, Listing, RobotRun, Skill } from '../api/types'
import { render } from './commands'
import { seedEarnings, seedListings, seedSkills } from './data'
import { PROCESS_LOG, PROCESS_STAGES } from './fixtures/process-job'
import { snapshot2, startJob2, type StagePlan } from './jobs2'

export const db = {
  skills: new Map<string, Skill>(seedSkills().map((s) => [s.id, s])),
  listings: new Map<string, Listing>(seedListings().map((l) => [l.id, l])),
  library: new Map<string, LibraryItem[]>([
    [
      'u_atlas',
      [
        {
          license: { id: 'lic_seed1', listing_id: 'lst_valve', license_type: 'robot_deploy', buyer_id: 'u_atlas', amount: 349, currency: 'USD', created_at: '2026-08-01T10:00:00Z', download: '/api/exchange/licenses/lic_seed1/pack.zip' },
          listing: seedListings().find((l) => l.id === 'lst_valve')!,
        },
      ],
    ],
  ]),
  earnings: seedEarnings(),
  runs: new Map<string, RobotRun[]>([
    ['sk_sort', [
      { id: 'rr_seed3', mode: 'gr00t', success: true, at: '2026-10-19T12:20:00Z' },
      { id: 'rr_seed2', mode: 'policy', success: true, at: '2026-10-19T11:40:00Z' },
      { id: 'rr_seed1', mode: 'replay', success: true, at: '2026-10-19T11:02:00Z' },
    ]],
  ]),
  sessions: new Map<string, { skill_id: string; lang: string; trainee?: string }>(),
  /** Quiz results finished in this tab, by trainee name and lesson (the seeded rows stay as they are). */
  progress: [] as import('../api/learn').ProgressEntry[],
  audits: new Map<string, import('../api/types').Audit[]>(),
}

export function rid(prefix: string) {
  return `${prefix}_${Math.random().toString(36).slice(2, 8)}`
}

/** Mock jobs run on the v2 engine (jobs2.ts): v2 snapshots, logs and events for every kind. */
const PLANS: Record<string, StagePlan[]> = {
  verify: [
    { name: 'sample', label: 'Sample views', secs: 0.6, detail: '4 views across the clip' },
    { name: 'rebuild', label: 'Rebuild in 3D', secs: 2.6, detail: 'multi-view reconstruction', models: ['VGGT-1B@0'] },
    { name: 'score', label: 'Score', secs: 0.5, detail: 'reprojection and depth stability' },
  ],
  train: [
    { name: 'demos', label: 'Simulated demonstrations', secs: 3, detail: '200 randomised sim demonstrations', models: ['MuJoCo@cpu'] },
    { name: 'train', label: 'Train', secs: 9, detail: '30 epochs, behaviour cloning', models: ['PyTorch@cpu'] },
    { name: 'save', label: 'Save the policy', secs: 0.5, detail: 'policy stored with the skill' },
  ],
  audit: [
    { name: 'decode', label: 'Decode the video', secs: 0.8, detail: '312 frames at 10 fps' },
    { name: 'perceive', label: 'Hands, gaze and parts', secs: 3.5, detail: 'hands, gaze and parts per frame', models: ['MediaPipe@cpu', 'HaMeR@0', 'Gaze-LLE@0', 'RF-DETR@0'] },
    { name: 'align', label: 'Align with the expert', secs: 1.4, detail: 'dynamic time warping against the expert' },
    { name: 'report', label: 'Write the report', secs: 2.2, detail: 'step table and narrative', models: ['gpt-oss-20b@2'] },
  ],
  evaluate: [
    { name: 'trials', label: 'Trials', secs: 8, detail: '20 randomised trials', models: ['MuJoCo@cpu'] },
    { name: 'report', label: 'Report', secs: 0.4, detail: 'success rate and failure reasons' },
  ],
}

/** The captured processing run, replayed at this fraction of its real time (102 s becomes 13 s). */
const PROCESS_SPEED = 1 / 8
const PROCESS_PLAN: StagePlan[] = PROCESS_STAGES.map((st) => ({
  name: st.name,
  label: st.label,
  secs: (st.ms / 1000) * PROCESS_SPEED,
  detail: st.detail,
  models: st.models,
}))

function lossCurve(epochs: number, upTo: number): [number, number][] {
  const out: [number, number][] = []
  for (let e = 1; e <= Math.min(epochs, upTo); e++) {
    const noise = 0.012 * Math.sin(e * 2.7)
    out.push([e, Math.round((0.045 + 0.9 * Math.exp(-e / 5.5) + noise) * 1000) / 1000])
  }
  return out
}

const FAIL_REASONS = ['dropped bolt on transfer', 'grasp missed bracket edge']

export function evalTrials(n = 20): EvalTrial[] {
  return Array.from({ length: n }, (_, i) => {
    const fail = i === 6 || i === 15
    return { seed: i, success: !fail, steps: 380 + ((i * 37) % 90), reason: fail ? FAIL_REASONS[i === 6 ? 0 : 1] : null }
  })
}

export function getJob(id: string): Job | null {
  return snapshot2(id) as unknown as Job | null
}

export function startJob(kind: string, skillId: string, onDone?: () => void, interrupt?: { failAt: string; onFail: () => void }, command?: ReturnType<typeof render>): string {
  const isProcess = kind === 'process'
  const plan = isProcess ? PROCESS_PLAN : (PLANS[kind] ?? PROCESS_PLAN)
  // `command`: what the backend renders from the request (an audit's file name and worker)
  const cli =
    command ?? kind === 'process' ? render('skill process', [skillId]) : kind === 'verify' ? render('skill verify', [skillId]) : kind === 'audit' ? render('audit run', [skillId, 'run.mp4']) : null
  return startJob2({
    kind,
    skillId,
    plan,
    cli,
    replay: isProcess ? PROCESS_LOG.map((l) => ({ ...l, at: l.at * PROCESS_SPEED })) : undefined,
    legacyFailAt: interrupt?.failAt,
    onFail: interrupt?.onFail,
    onDone,
    result: (el, done) => legacyResult(kind, skillId, plan, el, done),
  })
}

function legacyResult(kind: string, skillId: string, plan: StagePlan[], el: number, done: boolean): Record<string, unknown> | null {
  if (kind === 'train') {
    const ep = Math.floor(Math.max(0, el - plan[0].secs) / (plan[1].secs / 30))
    return { loss_curve: lossCurve(30, done ? 30 : ep), policy_path: done ? `skills/${skillId}/policy.pt` : undefined }
  }
  if (kind === 'evaluate') {
    const all = evalTrials()
    const k = done ? all.length : Math.floor((el / plan[0].secs) * all.length)
    const tr = all.slice(0, Math.min(k, all.length))
    return { success_rate: tr.length ? tr.filter((t) => t.success).length / tr.length : 0, trials: tr }
  }
  return done ? { skill_id: skillId } : null
}
