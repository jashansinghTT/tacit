import { ChevronLeft, ChevronRight, Eye, Hand, Lightbulb, MessageCircleQuestion, Package, Sparkles } from 'lucide-react'
import { cn } from '@/lib/cn'
import { fmtDuration } from '@/lib/format'
import { Avatar, Badge, Button } from '@/components/ui'
import { useLessonCtx } from './context'
import { useLesson } from './store'

function firstName(name: string) {
  return name.split(' ')[0] || name
}

/** The expert's reason for the step, shown as their quote, and honest about where it came from. */
export function WhyQuote() {
  const { lesson, step, skill } = useLessonCtx()
  const name = firstName(lesson.expert.name)
  const own = step.why_source === 'expert'
  const asked = skill?.qa.find((q) => q.step_id === step.id && q.answer)
  if (!step.why) return null
  return (
    <figure className="relative pl-6" data-testid="why-quote" data-source={step.why_source}>
      <span
        className={cn('absolute inset-y-0 left-0 w-px', own ? 'bg-fg' : 'bg-[repeating-linear-gradient(to_bottom,var(--color-fg-faint)_0_5px,transparent_5px_10px)]')}
        aria-hidden
      />
      <div className="eyebrow mb-3">Why it matters</div>
      {asked && own && (
        <p className="mb-3 flex items-start gap-1.5 text-xs text-fg-subtle">
          <MessageCircleQuestion className="mt-px size-3.5 shrink-0" />
          <span>
            Asked during the capture: <span className="text-fg-muted">“{asked.question}”</span>
          </span>
        </p>
      )}
      <blockquote className={cn('font-serif text-[24px] leading-snug italic', own ? 'text-fg' : 'text-fg-muted')}>“{step.why}”</blockquote>
      <figcaption className="mt-5 flex flex-wrap items-center gap-2.5 text-xs">
        <Avatar name={lesson.expert.name} size={22} />
        <span className="font-medium text-fg">{lesson.expert.name}</span>
        {own ? (
          <Badge tone="ion" data-testid="why-source">
            In {name}'s words
          </Badge>
        ) : (
          <Badge tone="warn" icon={<Sparkles className="size-3" />} data-testid="why-source">
            Inferred from the video, not yet confirmed by {name}
          </Badge>
        )}
      </figcaption>
    </figure>
  )
}

function Fact({ icon, label, value }: { icon: React.ReactNode; label: string; value: string }) {
  return (
    <span className="inline-flex items-center gap-2 text-[13px]">
      <span className="text-fg-faint">{icon}</span>
      <span className="text-fg-subtle">{label}</span>
      <span className="text-fg">{value}</span>
    </span>
  )
}

export function StepDetail({ compact }: { compact?: boolean }) {
  const { lesson, step } = useLessonCtx()
  const next = useLesson((s) => s.next)
  const prev = useLesson((s) => s.prev)
  const n = lesson.steps.length
  const handLabel = step.hand === 'both' ? 'Both hands' : step.hand ? `${step.hand[0].toUpperCase()}${step.hand.slice(1)} hand` : null
  return (
    <section className="mt-6 border-t border-line pt-8" data-testid="step-detail" aria-labelledby="step-title">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <div className="eyebrow flex items-center gap-2">
            Step {step.index} of {n}
            <span className="text-fg-faint">·</span>
            <span className="telemetry normal-case">{(step.t_end - step.t_start).toFixed(1)} s</span>
            <span className="text-fg-faint">·</span>
            <span className="telemetry normal-case">
              {fmtDuration(step.t_start)}–{fmtDuration(step.t_end)}
            </span>
          </div>
          <h2 id="step-title" className="mt-2 text-[26px] leading-tight font-medium tracking-[-0.025em] text-fg">
            {step.title}
          </h2>
        </div>
        <div className="flex shrink-0 items-center gap-1.5">
          <Button size="sm" variant="ghost" icon={<ChevronLeft className="size-4" />} onClick={prev} disabled={step.index <= 1} data-testid="step-prev">
            Back
          </Button>
          <Button size="sm" variant="outline" iconRight={<ChevronRight className="size-4" />} onClick={next} data-testid="step-next">
            {step.index >= n ? 'Quiz' : 'Next'}
          </Button>
        </div>
      </div>
      <p className="mt-4 max-w-3xl text-[18px] leading-relaxed text-fg" data-testid="step-instruction">
        {step.instruction}
      </p>
      {(handLabel || step.gaze_target || step.objects.length > 0) && (
        <div className="mt-4 flex flex-wrap gap-x-6 gap-y-2">
          {handLabel && <Fact icon={<Hand className="size-3.5" />} label="Use" value={handLabel} />}
          {step.gaze_target && <Fact icon={<Eye className="size-3.5" />} label="Eyes on" value={step.gaze_target} />}
          {step.objects.length > 0 && <Fact icon={<Package className="size-3.5" />} label="Parts" value={step.objects.join(', ')} />}
        </div>
      )}
      {!compact && (
        <div className="mt-10 grid gap-10 xl:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
          <WhyQuote />
          {step.tips.length > 0 && (
            <div data-testid="step-tips">
              <div className="eyebrow mb-3">Tips from the floor</div>
              <ul className="divide-y divide-line">
                {step.tips.map((t, i) => (
                  <li key={i} className="flex gap-2.5 py-2.5 text-[13px] leading-relaxed text-fg-muted first:pt-0">
                    <Lightbulb className="mt-0.5 size-3.5 shrink-0 text-fg-faint" />
                    {t}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </section>
  )
}
