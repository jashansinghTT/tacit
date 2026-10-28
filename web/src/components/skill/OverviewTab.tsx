import { Eye, Lightbulb, ShieldAlert, Sparkles } from 'lucide-react'
import { cn } from '@/lib/cn'
import type { Skill, Tracks } from '@/lib/api'
import { fmtClock, fmtDuration, fmtInt, fmtMs } from '@/lib/format'
import type { Playback } from '@/lib/playback'
import { BackendBadge, ChipTag } from '@/components/ui'
import { SkillPlayer, stepAt } from './SkillPlayer'
import { Section } from './Section'

const HAND_DOT: Record<string, string> = { left: 'bg-data-left', right: 'bg-data-right' }

export function OverviewTab({ skill, tracks, pb }: { skill: Skill; tracks: Tracks | undefined; pb: Playback }) {
  const active = stepAt(skill, pb.time)
  return (
    <div className="grid gap-x-12 gap-y-14 xl:grid-cols-[minmax(0,8fr)_minmax(0,4fr)]">
      <div className="min-w-0 space-y-14">
        <SkillPlayer skill={skill} tracks={tracks} pb={pb} />
        <Section title="Steps" meta={`${skill.steps.length} steps · select one to play it`} aria-label="Steps" data-testid="steps-list">
          <div className="divide-y divide-line border-t border-line">
            {skill.steps.map((s) => {
              const on = active?.id === s.id
              const qa = skill.qa.find((q) => q.step_id === s.id && q.answer)
              return (
                <article
                  key={s.id}
                  className="group grid cursor-pointer gap-6 py-7 outline-none md:grid-cols-[208px_minmax(0,1fr)]"
                  onClick={() => pb.seek(s.t_start + 0.01)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault()
                      pb.seek(s.t_start + 0.01)
                    }
                  }}
                  role="button"
                  tabIndex={0}
                  aria-label={`Play step ${s.index}: ${s.title}`}
                  aria-current={on ? 'step' : undefined}
                  data-testid={`step-${s.index}`}
                >
                  <div
                    className={cn(
                      'relative aspect-video overflow-hidden rounded-lg bg-ink-950 ring-1 transition-shadow group-focus-visible:ring-2 group-focus-visible:ring-ion',
                      on ? 'ring-fg/70' : 'ring-line group-hover:ring-line-bright',
                    )}
                  >
                    {s.keyframe && <img src={s.keyframe} alt={`Keyframe for step ${s.index}`} loading="lazy" className="size-full object-cover" />}
                    <span className="telemetry absolute bottom-1.5 left-1.5 rounded-xs bg-ink-950/75 px-1.5 py-0.5 text-[10px] text-fg-muted">
                      {fmtClock(s.t_start)}–{fmtClock(s.t_end)}
                    </span>
                  </div>
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
                      <h3 className="text-base font-medium tracking-[-0.01em] text-fg">
                        <span className={cn('telemetry mr-3 text-[13px] transition-colors', on ? 'text-fg' : 'text-fg-faint')}>{String(s.index).padStart(2, '0')}</span>
                        {s.title}
                      </h3>
                      <div className="flex shrink-0 items-center gap-4 text-xs text-fg-subtle">
                        {s.hand && (
                          <span className="flex items-center gap-1.5">
                            <span className={cn('size-1.5 rounded-full', HAND_DOT[s.hand] ?? 'bg-fg-subtle')} aria-hidden />
                            {s.hand} hand
                          </span>
                        )}
                        {s.gaze_target && (
                          <span className="flex items-center gap-1.5" title="Where the expert looks">
                            <Eye className="size-3.5 text-data-gaze" aria-hidden />
                            {s.gaze_target}
                          </span>
                        )}
                      </div>
                    </div>
                    <p className="mt-2 text-[13px] leading-relaxed text-fg-muted">{s.instruction}</p>
                    <blockquote className={cn('mt-5 border-l pl-4 transition-colors', on ? 'border-fg/60' : 'border-line-strong')}>
                      <p className="text-[15px] leading-relaxed text-fg italic">{qa?.answer ?? s.why}</p>
                      <p className="mt-1.5 flex items-center gap-1.5 text-[11px] text-fg-subtle">
                        {s.why_source === 'expert' || qa ? (
                          <>— {skill.expert.name}, in their own words</>
                        ) : (
                          <>
                            <Sparkles className="size-3" /> Inferred from the video; waiting for {skill.expert.name.split(' ')[0]} to confirm
                          </>
                        )}
                      </p>
                    </blockquote>
                    {s.tips.length > 0 && (
                      <ul className="mt-5 space-y-1.5">
                        {s.tips.map((t) => (
                          <li key={t} className="flex gap-2.5 text-xs text-fg-subtle">
                            <Lightbulb className="size-3.5 shrink-0 text-fg-faint" />
                            {t}
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                </article>
              )
            })}
          </div>
        </Section>
      </div>
      <aside className="divide-y divide-line">
        <Section title="Summary" className="pb-8">
          <p className="text-[13px] leading-relaxed text-fg-muted">{skill.summary}</p>
          <dl className="mt-8 grid grid-cols-3 gap-4">
            <div>
              <dt className="eyebrow">Steps</dt>
              <dd className="telemetry mt-1.5 text-2xl text-fg">{skill.steps.length}</dd>
            </div>
            <div>
              <dt className="eyebrow">Length</dt>
              <dd className="telemetry mt-1.5 text-2xl text-fg">{fmtDuration(skill.source.duration)}</dd>
            </div>
            <div>
              <dt className="eyebrow">Source</dt>
              <dd className="mt-1.5 text-2xl tracking-[-0.02em] text-fg capitalize">{skill.source.kind}</dd>
            </div>
          </dl>
        </Section>
        {skill.safety.length > 0 && (
          <Section title="Safety" actions={<ShieldAlert className="size-4 text-warn" aria-hidden />} className="py-8">
            <ul className="space-y-2.5">
              {skill.safety.map((s) => (
                <li key={s} className="flex gap-3 text-[13px] leading-relaxed text-fg-muted">
                  <span className="mt-2 h-px w-2.5 shrink-0 bg-fg-faint" aria-hidden />
                  {s}
                </li>
              ))}
            </ul>
          </Section>
        )}
        <Section title="Models used" meta="p50 latency per call" className="pt-8" data-testid="models-used">
          <table className="w-full text-[13px]">
            <thead>
              <tr className="border-b border-line text-left text-[10px] tracking-wider text-fg-faint uppercase">
                <th className="py-2 pr-3 font-medium">Model</th>
                <th className="py-2 pr-3 font-medium">Where</th>
                <th className="py-2 pr-3 text-right font-medium">Calls</th>
                <th className="py-2 text-right font-medium">p50</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {skill.models_used.map((m) => (
                <tr key={m.model}>
                  <td className="py-2.5 pr-3 text-fg-muted">{m.model}</td>
                  <td className="py-2.5 pr-3">{m.backend === 'tt' ? <ChipTag chip={m.chip} /> : <BackendBadge backend={m.backend} model={m.model} chip={m.chip} />}</td>
                  <td className="telemetry py-2.5 pr-3 text-right text-fg-subtle">{fmtInt(m.calls)}</td>
                  <td className="telemetry py-2.5 text-right text-fg">{fmtMs(m.p50_ms)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Section>
      </aside>
    </div>
  )
}
