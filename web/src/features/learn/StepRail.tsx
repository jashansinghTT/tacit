import { Check, GraduationCap } from 'lucide-react'
import { cn } from '@/lib/cn'
import type { LessonDetail } from '@/lib/api/learn'
import { fmtDuration } from '@/lib/format'
import { useLesson } from './store'

function scoreTone(v: number) {
  return v >= 0.8 ? 'text-ok' : v >= 0.6 ? 'text-warn' : 'text-fault'
}

/** The lesson's steps, top to bottom, then the quiz. Shows practice results per step. */
/** `savedDone`: steps practised in earlier sessions, from the trainee's saved progress. */
export function StepRail({ lesson, quizPassed, savedDone = 0 }: { lesson: LessonDetail; quizPassed: boolean; savedDone?: number }) {
  const step = useLesson((s) => s.step)
  const view = useLesson((s) => s.view)
  const practice = useLesson((s) => s.practice)
  const goStep = useLesson((s) => s.goStep)
  const openQuiz = useLesson((s) => s.openQuiz)
  const doneCount = Math.max(savedDone, lesson.steps.filter((s) => practice[s.index]?.done != null).length)

  return (
    <nav aria-label="Lesson steps" className="flex flex-col" data-testid="step-rail">
      <div className="flex items-baseline justify-between border-b border-line pb-3">
        <span className="eyebrow">Steps</span>
        <span className="telemetry text-[11px] text-fg-subtle">
          {doneCount}/{lesson.steps.length} practised
        </span>
      </div>
      <ol className="-mx-2 flex gap-1 overflow-x-auto pt-3 lg:flex-col lg:overflow-visible">
        {lesson.steps.map((s) => {
          const active = view === 'step' && s.index === step
          const p = practice[s.index]
          const done = p?.done != null
          return (
            <li key={s.id} className="min-w-[220px] lg:min-w-0">
              <button
                onClick={() => goStep(s.index)}
                aria-current={active ? 'step' : undefined}
                data-testid={`rail-step-${s.index}`}
                className={cn('group flex w-full items-center gap-3 rounded-md p-2 text-left transition-colors', active ? 'bg-white/[0.06]' : 'hover:bg-white/[0.03]')}
              >
                <span className="relative h-9 w-14 shrink-0 overflow-hidden rounded-sm bg-ink-700 ring-1 ring-line">
                  {s.keyframe && <img src={s.keyframe} alt="" className={cn('size-full object-cover transition-opacity', active ? 'opacity-100' : 'opacity-50 group-hover:opacity-80')} loading="lazy" />}
                  <span
                    className={cn(
                      'telemetry absolute top-0.5 left-0.5 grid h-4 min-w-4 place-items-center rounded-[3px] px-0.5 text-[10px] font-medium',
                      done ? 'bg-ok text-ink-950' : active ? 'bg-ion text-ion-ink' : 'bg-ink-950/80 text-fg-muted',
                    )}
                  >
                    {done ? <Check className="size-2.5" strokeWidth={3.5} /> : s.index}
                  </span>
                </span>
                <span className="min-w-0 flex-1">
                  <span className={cn('line-clamp-2 text-[13px] leading-snug', active ? 'font-medium text-fg' : 'text-fg-muted group-hover:text-fg')}>{s.title}</span>
                  <span className="telemetry mt-0.5 flex items-center gap-2 text-[10.5px] text-fg-faint">
                    {fmtDuration(s.t_start)}–{fmtDuration(s.t_end)}
                    {p && p.best > 0 && <span className={cn('ml-auto', scoreTone(p.best))}>{Math.round(p.best * 100)}</span>}
                  </span>
                </span>
              </button>
            </li>
          )
        })}
        <li className="min-w-[220px] lg:mt-2 lg:min-w-0 lg:border-t lg:border-line lg:pt-2">
          <button
            onClick={openQuiz}
            aria-current={view === 'quiz' ? 'step' : undefined}
            data-testid="rail-quiz"
            className={cn('group flex w-full items-center gap-3 rounded-md p-2 text-left transition-colors', view === 'quiz' ? 'bg-white/[0.06]' : 'hover:bg-white/[0.03]')}
          >
            <span className={cn('grid h-9 w-14 shrink-0 place-items-center rounded-sm ring-1', quizPassed ? 'bg-ok-soft text-ok ring-ok/30' : 'bg-transparent text-fg-subtle ring-line')}>
              <GraduationCap className="size-4" />
            </span>
            <span className="min-w-0 flex-1">
              <span className={cn('block text-[13px]', view === 'quiz' ? 'font-medium text-fg' : 'text-fg-muted group-hover:text-fg')}>Quiz and certificate</span>
              <span className={cn('telemetry mt-0.5 block text-[10.5px]', quizPassed ? 'text-ok' : 'text-fg-faint')}>
                {quizPassed ? 'passed' : `${lesson.quiz.length} question${lesson.quiz.length === 1 ? '' : 's'}`}
              </span>
            </span>
          </button>
        </li>
      </ol>
    </nav>
  )
}
