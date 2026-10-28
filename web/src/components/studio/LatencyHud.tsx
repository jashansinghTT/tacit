import { cn } from '@/lib/cn'
import type { ServedBy } from '@/lib/api'
import { BackendBadge, ChipTag } from '@/components/ui'
import { Section } from '@/components/skill/Section'

const ROWS: { key: string; label: string; chip: number | null; budget: number }[] = [
  { key: 'mediapipe', label: 'MediaPipe · hands, pose, face', chip: null, budget: 60 },
  { key: 'hamer', label: 'HaMeR · 3D hands', chip: 0, budget: 100 },
  { key: 'gaze', label: 'Gaze-LLE · gaze target', chip: 0, budget: 100 },
  { key: 'rfdetr', label: 'RF-DETR · parts', chip: 0, budget: 100 },
]

/** Per-model latency of the last analysed frame, with the chip that served it. */
export function LatencyHud({ timing, served, stats, live, className }: { timing: Record<string, number>; served: ServedBy[]; stats: { sent: number; analysed: number; dropped: number; fps: number; lagMs: number }; live: boolean; className?: string }) {
  const byModel = (key: string) => served.find((s) => s.model.toLowerCase().replace(/[^a-z]/g, '').includes(key.replace('gaze', 'gazelle').replace(/[^a-z]/g, '')))
  return (
    <Section title="Latency" meta="per frame, live" className={className} data-testid="latency-hud">
      <ul className="space-y-4">
        {ROWS.map((r) => {
          const s = byModel(r.key)
          // HaMeR runs once per hand: the backend reports hamer_left / hamer_right
          const perHand = Object.entries(timing).filter(([k]) => k.startsWith(`${r.key}_`)).map(([, v]) => v)
          const ms = timing[r.key] ?? (perHand.length ? perHand.reduce((a, b) => a + b, 0) : undefined) ?? s?.ms
          const hands = perHand.length > 1 ? ` · ${perHand.length} hands` : ''
          const pct = ms ? Math.min(1, ms / r.budget) : 0
          return (
            <li key={r.key} data-testid={`latency-${r.key}`}>
              <div className="flex items-center justify-between gap-2 text-xs">
                <span className="flex min-w-0 items-center gap-2 text-fg-muted">
                  <span className="truncate">
                    {r.label}
                    {hands}
                  </span>
                  {s && s.backend !== 'tt' ? <BackendBadge backend={s.backend} model={s.model} chip={s.chip} /> : <ChipTag chip={s?.chip ?? r.chip} />}
                </span>
                <span className={cn('telemetry shrink-0', ms ? 'text-fg' : 'text-fg-faint')}>{ms ? `${ms.toFixed(1)} ms` : '–'}</span>
              </div>
              <div className="mt-2 h-px bg-line-strong">
                <div className={cn('h-px transition-[width] duration-200', pct > 0.9 ? 'bg-warn' : 'bg-fg/70')} style={{ width: `${pct * 100}%` }} />
              </div>
            </li>
          )
        })}
      </ul>
      <dl className="mt-8 grid grid-cols-4 gap-3">
        {[
          ['Total', timing.total ? `${Math.round(timing.total)}` : '–', 'ms'],
          ['Analysed', live ? stats.fps.toFixed(1) : '–', 'fps'],
          ['Round trip', live && stats.lagMs ? `${Math.round(stats.lagMs)}` : '–', 'ms'],
          ['Skipped', String(stats.dropped), 'frames'],
        ].map(([k, v, u]) => (
          <div key={k} className="flex min-w-0 flex-col-reverse">
            <dt className="mt-2 truncate text-[11px] text-fg-subtle">{k}</dt>
            <dd className="telemetry text-lg leading-none text-fg">
              {v}
              <span className="ml-1 text-[10px] text-fg-subtle">{u}</span>
            </dd>
          </div>
        ))}
      </dl>
    </Section>
  )
}
