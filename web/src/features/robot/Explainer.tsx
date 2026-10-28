import type { ReactNode } from 'react'
import type { RobotAction, Skill } from '@/lib/api'
import type { RobotStatus } from '@/lib/api/robot'
import { cn } from '@/lib/cn'
import { fmtAgo, fmtPct } from '@/lib/format'
import type { LabMode } from './ModeList'
import type { TrainProgress } from './useLabJobs'

type NodeState = 'done' | 'active' | 'pending'

interface Node {
  key: string
  label: string
  value: ReactNode
  unit?: ReactNode
  sub: ReactNode
  state: NodeState
  mode?: LabMode
}

/** "pick vase → bench, pick bolt → tray" from the program's pick/place pairs. */
export function programTasks(program: RobotAction[]): string[] {
  const out: string[] = []
  let obj: string | null = null
  for (const a of program) {
    if (a.op === 'pick') {
      if (obj) out.push(obj)
      obj = a.object ?? 'object'
    } else if (a.op === 'place') {
      out.push(obj ? `${obj} → ${a.target ?? 'target'}` : `place in ${a.target ?? 'target'}`)
      obj = null
    }
  }
  if (obj) out.push(obj)
  return out
}

/** The same tasks with repeats folded: ["cup → bottle ×2", "bolt → tray"]. */
export function uniqueTasks(program: RobotAction[]): string[] {
  const counts = new Map<string, number>()
  for (const t of programTasks(program)) counts.set(t, (counts.get(t) ?? 0) + 1)
  return [...counts.entries()].map(([t, n]) => (n > 1 ? `${t} ×${n}` : t))
}

export function ExplainerStrip({
  skill,
  status,
  train,
  training,
  evaluating,
  evalLive,
  onMode,
}: {
  skill: Skill | undefined
  status: RobotStatus | undefined
  train: TrainProgress
  training: boolean
  evaluating: boolean
  evalLive: { ok: number; n: number } | null
  onMode: (m: LabMode) => void
}) {
  const policy = status?.policy
  const program = status?.program ?? []
  const tasks = uniqueTasks(program)
  const curve = train.lossCurve.length ? train.lossCurve : (policy?.loss_curve ?? [])
  const loss = curve.length ? curve[curve.length - 1][1] : null
  const demos = training ? (train.demosTotal ?? null) : (policy?.demos ?? null)
  const trained = policy?.status === 'trained'
  const rate = evalLive && evalLive.n ? evalLive.ok / evalLive.n : (policy?.success_rate ?? null)
  const nodes: Node[] = [
    {
      key: 'demo',
      label: 'Human demo',
      value: skill ? skill.steps.length : '–',
      unit: 'steps',
      sub: skill ? `${skill.source.duration.toFixed(0)} s by ${skill.expert.name.split(' ')[0]}` : '…',
      state: skill?.status === 'ready' ? 'done' : 'pending',
      mode: 'replay',
    },
    {
      key: 'program',
      label: 'Program',
      value: program.length || '–',
      unit: 'actions',
      sub: tasks.length ? tasks.join(' · ') : 'written when the skill is processed',
      state: program.length ? 'done' : 'pending',
    },
    {
      key: 'variations',
      label: 'Sim demos',
      value: training && train.demosDone != null && train.scriptedSuccess == null ? `${train.demosDone}` : (demos ?? 200),
      unit: training && train.demosDone != null && train.scriptedSuccess == null ? `/ ${train.demosTotal}` : 'demos',
      sub: train.scriptedSuccess != null ? `randomised · scripted ${fmtPct(train.scriptedSuccess)} success` : 'randomised start poses + noise',
      state: training && !train.scriptedSuccess ? 'active' : demos ? 'done' : 'pending',
      mode: 'train',
    },
    {
      key: 'policy',
      label: 'Policy',
      value: loss != null ? loss.toFixed(3) : '–',
      unit: 'loss',
      sub: training
        ? train.epoch != null
          ? `epoch ${train.epoch}/${train.epochs} on CPU`
          : 'waiting for the demos'
        : trained
          ? `${curve.length ? `${curve.length} epochs · ` : ''}trained ${fmtAgo(policy?.trained_at)}`
          : 'behaviour cloning on CPU',
      state: training && train.scriptedSuccess != null ? 'active' : trained ? 'done' : 'pending',
      mode: 'policy',
    },
    {
      key: 'trials',
      label: 'Trials',
      value: rate != null ? Math.round(rate * 100) : '–',
      unit: rate != null ? '% success' : undefined,
      sub: evalLive ? `${evalLive.ok}/${evalLive.n} so far` : policy?.trials ? `${Math.round((policy.success_rate ?? 0) * policy.trials)}/${policy.trials} randomised trials` : 'randomised scenes it never saw',
      state: evaluating ? 'active' : rate != null ? 'done' : 'pending',
      mode: 'evaluate',
    },
  ]
  return (
    <div data-testid="robot-explainer">
      <ol className="grid grid-cols-2 gap-x-6 gap-y-8 sm:grid-cols-3 lg:grid-cols-5">
        {nodes.map((n, i) => {
          const body = (
            <>
              <div className="flex items-center gap-2">
                <span className="eyebrow truncate">
                  <span className="text-fg-faint">{String(i + 1).padStart(2, '0')}</span> {n.label}
                </span>
                {n.state === 'active' && <span className="size-1.5 shrink-0 animate-pulse-dot rounded-full bg-fg" aria-label="in progress" />}
              </div>
              <div className={cn('mt-3 flex items-baseline gap-1.5', n.state === 'pending' ? 'text-fg-faint' : 'text-fg')}>
                <span className="telemetry text-[28px] leading-none font-medium tracking-[-0.03em]">{n.value}</span>
                {n.unit && n.value !== '–' && <span className="text-[12px] text-fg-subtle">{n.unit}</span>}
              </div>
              <div className="mt-2 line-clamp-2 text-[12px] leading-relaxed text-fg-subtle">{n.sub}</div>
            </>
          )
          return (
            <li
              key={n.key}
              className={cn(
                'relative border-l transition-colors',
                n.state === 'done' && 'border-line-bright',
                n.state === 'active' && 'border-fg',
                n.state === 'pending' && 'border-line',
              )}
              data-testid={`explainer-${n.key}`}
              data-state={n.state}
            >
              {n.mode ? (
                <button type="button" onClick={() => onMode(n.mode!)} className="group block h-full w-full py-1 pr-2 pl-5 text-left [&_.eyebrow]:transition-colors hover:[&_.eyebrow]:text-fg-muted">
                  {body}
                </button>
              ) : (
                <div className="py-1 pr-2 pl-5">{body}</div>
              )}
            </li>
          )
        })}
      </ol>
    </div>
  )
}
