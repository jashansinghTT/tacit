// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { Checkmark } from '@tenstorrent/vesper/icons'
import { Select } from '@tenstorrent/vesper/select'
import { Typography } from '@tenstorrent/vesper/typography'
import type { LessonDetail } from '@/lib/api/learn'
import { cn } from '@/lib/cn'
import { fmtDuration } from '@/lib/format'
import { useLesson } from './store'

const two = (n: number) => String(n).padStart(2, '0')

const ITEM =
  'group flex w-full items-start gap-vesper-3 rounded-vesper-2 px-vesper-2 py-vesper-2 text-left outline-none transition-colors duration-vesper-fast focus-visible:shadow-vesper-focus-ring'
const ACTIVE = 'bg-vesper-tint-neutral-300 text-vesper-text-primary'
const IDLE = 'text-vesper-text-secondary hover:bg-vesper-tint-neutral-200 hover:text-vesper-text-primary'

/**
 * The lesson's steps, top to bottom, then the quiz (design brief 9: TT Studio's history panel).
 * `savedDone` is the trainee's saved count from earlier sessions.
 */
export function StepRail({ lesson, quizPassed, savedDone = 0 }: { lesson: LessonDetail; quizPassed: boolean; savedDone?: number }) {
  const step = useLesson((s) => s.step)
  const view = useLesson((s) => s.view)
  const practice = useLesson((s) => s.practice)
  const goStep = useLesson((s) => s.goStep)
  const openQuiz = useLesson((s) => s.openQuiz)
  const doneCount = Math.max(savedDone, lesson.steps.filter((s) => practice[s.index]?.done != null).length)

  return (
    <nav aria-label="Lesson steps" data-testid="step-rail" lang={lesson.lang} className="flex flex-col gap-vesper-2 px-vesper-2 py-vesper-4">
      <div className="flex items-baseline justify-between px-vesper-2">
        <Typography as="h2" variant="label-xs" className="text-vesper-text-tertiary">
          Steps
        </Typography>
        <Typography as="span" variant="label-xs-mono" className="text-vesper-text-tertiary" data-testid="rail-practised">
          {doneCount}/{lesson.steps.length} practised
        </Typography>
      </div>
      <ol className="flex flex-col gap-vesper-1">
        {lesson.steps.map((s) => {
          const active = view === 'step' && s.index === step
          const p = practice[s.index]
          const done = p?.done != null
          return (
            <li key={s.id}>
              <button type="button" onClick={() => goStep(s.index)} aria-current={active ? 'step' : undefined} data-testid={`rail-step-${s.index}`} className={cn(ITEM, active ? ACTIVE : IDLE)}>
                <span className="flex h-5 w-6 shrink-0 items-center">
                  {done ? (
                    <>
                      <Checkmark className="size-4 text-vesper-icon-success" aria-hidden />
                      <span className="sr-only">Practised:</span>
                    </>
                  ) : (
                    <Typography as="span" variant="label-sm-mono" className={active ? 'text-vesper-text-primary' : 'text-vesper-text-tertiary'}>
                      {two(s.index)}
                    </Typography>
                  )}
                </span>
                <span className="flex min-w-0 flex-1 flex-col gap-vesper-half">
                  <Typography as="span" variant="copy-sm" className="line-clamp-2">
                    {s.title}
                  </Typography>
                  <Typography as="span" variant="label-xs-mono" className={cn('flex gap-vesper-2', active ? 'text-vesper-text-secondary' : 'text-vesper-text-tertiary')}>
                    <span>
                      {fmtDuration(s.t_start)}–{fmtDuration(s.t_end)}
                    </span>
                    {p && p.best > 0 && <span className="ml-auto">match {Math.round(p.best * 100)}%</span>}
                  </Typography>
                </span>
              </button>
            </li>
          )
        })}
        <li className="mt-vesper-1 border-t border-vesper-border-tertiary pt-vesper-1">
          <button type="button" onClick={openQuiz} aria-current={view === 'quiz' ? 'step' : undefined} data-testid="rail-quiz" className={cn(ITEM, view === 'quiz' ? ACTIVE : IDLE)}>
            <span className="flex h-5 w-6 shrink-0 items-center">
              {quizPassed ? (
                <Checkmark className="size-4 text-vesper-icon-success" aria-hidden />
              ) : (
                <Typography as="span" variant="label-sm-mono" className={view === 'quiz' ? 'text-vesper-text-primary' : 'text-vesper-text-tertiary'}>
                  {two(lesson.steps.length + 1)}
                </Typography>
              )}
            </span>
            <span className="flex min-w-0 flex-1 flex-col gap-vesper-half">
              <Typography as="span" variant="copy-sm">
                Quiz
              </Typography>
              <Typography as="span" variant="label-xs-mono" className={view === 'quiz' ? 'text-vesper-text-secondary' : 'text-vesper-text-tertiary'}>
                {quizPassed ? 'passed' : lesson.quiz.length ? `${lesson.quiz.length} question${lesson.quiz.length === 1 ? '' : 's'}` : 'no questions'}
              </Typography>
            </span>
          </button>
        </li>
      </ol>
    </nav>
  )
}

/** Below 1024px the rail becomes a select above the player (design brief 9). */
export function StepSelect({ lesson }: { lesson: LessonDetail }) {
  const step = useLesson((s) => s.step)
  const view = useLesson((s) => s.view)
  const goStep = useLesson((s) => s.goStep)
  const openQuiz = useLesson((s) => s.openQuiz)
  const options = [...lesson.steps.map((s) => ({ value: String(s.index), label: `${two(s.index)} ${s.title}` })), { value: 'quiz', label: `${two(lesson.steps.length + 1)} Quiz` }]
  return (
    <Select
      size="sm"
      aria-label="Lesson step"
      options={options}
      value={view === 'quiz' ? 'quiz' : String(step)}
      onValueChange={(v) => (v === 'quiz' ? openQuiz() : v && goStep(Number(v)))}
      className="w-full"
      data-testid="step-select"
    />
  )
}
