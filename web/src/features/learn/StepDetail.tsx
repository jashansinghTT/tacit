// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { Button } from '@tenstorrent/vesper/button'
import { ArrowLeft, ArrowRight } from '@tenstorrent/vesper/icons'
import { Tag } from '@tenstorrent/vesper/tag'
import { Typography } from '@tenstorrent/vesper/typography'
import { fmtDuration } from '@/lib/format'
import { useLessonCtx } from './context'
import { useLesson } from './store'

export const firstName = (name: string) => name.split(' ')[0] || name

/**
 * The expert's reason for the step (design brief 9: a left-ruled block in their words). A reason
 * the writer inferred from the video says so, and that the expert has not confirmed it yet.
 */
export function WhyBlock() {
  const { lesson, step, skill } = useLessonCtx()
  if (!step.why) return null
  const name = firstName(lesson.expert.name)
  const own = step.why_source === 'expert'
  const asked = own ? skill?.qa.find((q) => q.step_id === step.id && q.answer) : undefined
  return (
    <figure className="flex flex-col gap-vesper-2 border-l-2 border-vesper-border-accent-base pl-vesper-4" data-testid="why-quote" data-source={step.why_source}>
      <div className="flex flex-wrap items-center gap-vesper-2">
        <Typography as="span" variant="label-xs" className="text-vesper-text-tertiary">
          Why
        </Typography>
        {own ? (
          <Tag size="sm" variant="accent-subtle" data-testid="why-source">
            In {name}'s words
          </Tag>
        ) : (
          <Tag size="sm" variant="warning-subtle" data-testid="why-source">
            Inferred
          </Tag>
        )}
      </div>
      <blockquote>
        <Typography variant="copy-md" className="text-vesper-text-primary">
          {step.why}
        </Typography>
      </blockquote>
      <figcaption>
        <Typography variant="copy-xs" className="text-vesper-text-tertiary">
          {own
            ? asked
              ? `${lesson.expert.name}, asked during the capture: “${asked.question}”`
              : lesson.expert.name
            : `Drafted from the video; ${name} has not confirmed it yet.`}
        </Typography>
      </figcaption>
    </figure>
  )
}

/** Hand, gaze and parts for the step, as metadata tags. */
function Facts() {
  const { step } = useLessonCtx()
  const hand = step.hand === 'both' ? 'both hands' : step.hand ? `${step.hand} hand` : null
  if (!hand && !step.gaze_target && step.objects.length === 0) return null
  return (
    <ul className="flex flex-wrap gap-vesper-2" aria-label="About this step" data-testid="step-facts">
      {hand && (
        <li>
          <Tag size="sm">Use the {hand}</Tag>
        </li>
      )}
      {step.gaze_target && (
        <li>
          <Tag size="sm">Eyes on {step.gaze_target}</Tag>
        </li>
      )}
      {step.objects.length > 0 && (
        <li>
          <Tag size="sm">Parts: {step.objects.join(', ')}</Tag>
        </li>
      )}
    </ul>
  )
}

/** The step under the video: where it is, what to do, why, tips from the floor, and the way on. */
export function StepDetail() {
  const { lesson, step } = useLessonCtx()
  const next = useLesson((s) => s.next)
  const prev = useLesson((s) => s.prev)
  const n = lesson.steps.length
  return (
    <section className="flex flex-col gap-vesper-4" data-testid="step-detail" aria-labelledby="step-title" lang={lesson.lang}>
      <div className="flex flex-col gap-vesper-1">
        <Typography as="span" variant="label-xs-mono" className="text-vesper-text-tertiary">
          Step {step.index} of {n} · {fmtDuration(step.t_start)}–{fmtDuration(step.t_end)} · {(step.t_end - step.t_start).toFixed(1)} s
        </Typography>
        <Typography as="h2" id="step-title" variant="heading-xs" data-testid="step-title">
          {step.title}
        </Typography>
      </div>
      <Typography variant="copy-md" className="text-vesper-text-primary" data-testid="step-instruction">
        {step.instruction}
      </Typography>
      <Facts />
      <WhyBlock />
      {step.tips.length > 0 && (
        <div className="flex flex-col gap-vesper-2" data-testid="step-tips">
          <Typography as="h3" variant="label-xs" className="text-vesper-text-tertiary">
            Tips from the floor
          </Typography>
          <ul className="flex list-disc flex-col gap-vesper-1 pl-vesper-5 marker:text-vesper-text-tertiary">
            {step.tips.map((t, i) => (
              <li key={i}>
                <Typography as="span" variant="copy-sm" className="text-vesper-text-secondary">
                  {t}
                </Typography>
              </li>
            ))}
          </ul>
        </div>
      )}
      <div className="flex items-center justify-between gap-vesper-3 border-t border-vesper-border-tertiary pt-vesper-4">
        <Button variant="tertiary" size="sm" iconLeft={<ArrowLeft />} onClick={prev} disabled={step.index <= 1} data-testid="step-prev">
          Back
        </Button>
        <Button variant="primary" size="sm" iconRight={<ArrowRight />} onClick={next} data-testid="step-next">
          {step.index >= n ? 'Take the quiz' : 'Next step'}
        </Button>
      </div>
    </section>
  )
}

/** The lesson's safety notes, always in view under the step. */
export function SafetyNotes() {
  const { lesson } = useLessonCtx()
  if (!lesson.safety.length) return null
  return (
    <section className="flex flex-col gap-vesper-2 rounded-vesper-2 border border-vesper-border-warning-subtle bg-vesper-background-warning-subtle p-vesper-4" aria-labelledby="safety-title" data-testid="lesson-safety" lang={lesson.lang}>
      <Typography as="h3" id="safety-title" variant="label-sm" className="text-vesper-text-warning">
        Safety
      </Typography>
      <ul className="flex list-disc flex-col gap-vesper-1 pl-vesper-5">
        {lesson.safety.map((s, i) => (
          <li key={i}>
            <Typography as="span" variant="copy-sm" className="text-vesper-text-primary">
              {s}
            </Typography>
          </li>
        ))}
      </ul>
    </section>
  )
}
