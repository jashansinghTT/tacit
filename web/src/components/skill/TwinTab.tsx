import { lazy, Suspense, useState } from 'react'
import { Box as BoxIcon, Eye, Hand, Shapes, User } from 'lucide-react'
import { cn } from '@/lib/cn'
import type { Skill, Tracks, Twin } from '@/lib/api'
import { usePointcloud } from '@/lib/api/queries'
import type { Playback } from '@/lib/playback'
import { EmptyState, Skeleton, Timeline } from '@/components/ui'
import { TWIN_LAYERS, type TwinLayers } from './TwinViewer'
import { SkillPlayer, stepAt } from './SkillPlayer'
import { Section, toggleClass } from './Section'

const TwinViewer = lazy(() => import('./TwinViewer').then((m) => ({ default: m.TwinViewer })))

const TOGGLES: { key: keyof TwinLayers; label: string; icon: typeof Hand }[] = [
  { key: 'body', label: 'Body', icon: User },
  { key: 'hands', label: 'Hands', icon: Hand },
  { key: 'gaze', label: 'Gaze', icon: Eye },
  { key: 'objects', label: 'Objects', icon: Shapes },
  { key: 'cloud', label: 'Point cloud', icon: BoxIcon },
]

const LEGEND = [
  { label: 'left hand', dot: 'bg-data-left' },
  { label: 'right hand', dot: 'bg-data-right' },
  { label: 'gaze', dot: 'bg-data-gaze' },
]

export function TwinTab({ skill, twin, tracks, pb, loading }: { skill: Skill; twin: Twin | undefined; tracks: Tracks | undefined; pb: Playback; loading: boolean }) {
  const [layers, setLayers] = useState<TwinLayers>(TWIN_LAYERS)
  const cloud = usePointcloud(layers.cloud ? skill.verification.pointcloud : null)
  const step = stepAt(skill, pb.time)
  return (
    <div className="grid gap-x-12 gap-y-14 xl:grid-cols-[minmax(0,8fr)_minmax(0,4fr)]">
      <Section
        title="Digital twin"
        meta="3D · metres · drag to orbit"
        actions={
          <div className="flex flex-wrap items-center gap-0.5" role="group" aria-label="Twin layers">
            {TOGGLES.map(({ key, label, icon: Icon }) => (
              <button key={key} aria-pressed={layers[key]} onClick={() => setLayers({ ...layers, [key]: !layers[key] })} className={toggleClass(layers[key])}>
                <Icon className="size-3.5" />
                <span className="hidden sm:inline">{label}</span>
              </button>
            ))}
          </div>
        }
        data-testid="twin-panel"
      >
        <div className="relative h-[clamp(420px,62vh,720px)] overflow-hidden rounded-xl bg-ink-950 ring-1 ring-line">
          {loading ? (
            <Skeleton className="absolute inset-0 rounded-none" />
          ) : !twin ? (
            <EmptyState title="No twin yet" className="h-full">
              The twin is built by the pipeline's twin stage.
            </EmptyState>
          ) : (
            <Suspense fallback={<Skeleton className="absolute inset-0 rounded-none" />}>
              <TwinViewer twin={twin} timeRef={pb.timeRef} layers={layers} cloud={cloud.data?.points} highlight={step?.objects?.[0] ?? null} className="absolute inset-0" />
            </Suspense>
          )}
          {step && (
            <div className="pointer-events-none absolute bottom-4 left-4 max-w-md rounded-lg bg-ink-950/75 px-4 py-3 backdrop-blur">
              <div className="eyebrow">Step {step.index}</div>
              <div className="mt-1 text-sm font-medium text-fg">{step.title}</div>
              <div className="mt-1 text-xs leading-relaxed text-fg-muted">{step.instruction}</div>
            </div>
          )}
          <div className="pointer-events-none absolute top-4 left-4 flex gap-4 text-[10px] text-fg-subtle">
            {LEGEND.map((l) => (
              <span key={l.label} className="flex items-center gap-1.5">
                <span className={cn('size-1.5 rounded-full', l.dot)} /> {l.label}
              </span>
            ))}
          </div>
        </div>
        <Timeline
          className="mt-5"
          segments={skill.steps.map((s) => ({ id: s.id, label: s.title, t0: s.t_start, t1: s.t_end, done: pb.time >= s.t_end }))}
          duration={skill.source.duration}
          time={pb.time}
          onSeek={pb.seek}
          activeId={step?.id}
        />
      </Section>
      <aside className="divide-y divide-line">
        <Section title="Synced video" meta="same clock as the twin" className="pb-8">
          <SkillPlayer skill={skill} tracks={tracks} pb={pb} showTimeline={false} />
        </Section>
        <Section title="Steps" className="pt-8">
          <ol className="-mx-3">
            {skill.steps.map((s) => {
              const on = step?.id === s.id
              return (
                <li key={s.id}>
                  <button
                    onClick={() => pb.seek(s.t_start + 0.01)}
                    aria-current={on ? 'step' : undefined}
                    className={cn('flex w-full items-center gap-4 rounded-md px-3 py-2.5 text-left text-[13px] transition-colors hover:bg-white/[0.03]', on && 'bg-white/[0.04]')}
                  >
                    <span className={cn('telemetry text-xs', on ? 'text-fg' : 'text-fg-faint')}>{String(s.index).padStart(2, '0')}</span>
                    <span className={cn('line-clamp-2 flex-1', on ? 'text-fg' : 'text-fg-muted')}>{s.title}</span>
                    <span className="h-px w-14 overflow-hidden bg-line-strong">
                      <span className="block h-full bg-fg" style={{ width: `${Math.max(0, Math.min(1, (pb.time - s.t_start) / (s.t_end - s.t_start))) * 100}%` }} />
                    </span>
                  </button>
                </li>
              )
            })}
          </ol>
        </Section>
      </aside>
    </div>
  )
}
