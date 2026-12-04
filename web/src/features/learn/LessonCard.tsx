// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { Link } from 'react-router-dom'
import { Button } from '@tenstorrent/vesper/button'
import { ProgressBar } from '@tenstorrent/vesper/progress-bar'
import { Tag } from '@tenstorrent/vesper/tag'
import { Typography } from '@tenstorrent/vesper/typography'
import type { LessonItem } from '@/lib/api/learn'
import { fmtDuration } from '@/lib/format'
import type { TraineeProgress } from './trainee'

export type LessonVerb = 'Start' | 'Continue' | 'Review'

export function lessonVerb(p: TraineeProgress | undefined): LessonVerb {
  if (!p) return 'Start'
  return p.passed ? 'Review' : 'Continue'
}

/**
 * One lesson (design brief 9, TT Studio's catalog card): step 1's keyframe, the title, its length,
 * the trainee's progress and one action. `primary` marks the lesson to pick up next.
 */
export function LessonCard({ lesson, progress, primary }: { lesson: LessonItem; progress: TraineeProgress | undefined; primary: boolean }) {
  const total = progress?.steps_total || lesson.steps_count
  const done = Math.min(progress?.steps_done ?? 0, total)
  const verb = lessonVerb(progress)
  const state = progress?.passed ? 'Passed' : done > 0 ? `${done} of ${total} steps practised` : progress ? 'Started' : 'Not started'
  return (
    <li className="flex flex-col overflow-hidden rounded-vesper-2 border border-vesper-border-secondary bg-vesper-background-primary" data-testid={`lesson-card-${lesson.skill_id}`}>
      <div className="relative aspect-video bg-tt-robotics-media">
        {lesson.thumb && <img src={lesson.thumb} alt="" loading="lazy" className="absolute inset-0 size-full object-cover" />}
        {progress?.passed ? (
          <Tag size="sm" variant="success-bold" className="absolute top-vesper-3 left-vesper-3">
            Passed
          </Tag>
        ) : (
          // the one primary button is the lesson to pick up next: say so, not only in colour
          primary && (
            <Tag size="sm" variant="accent-bold" className="absolute top-vesper-3 left-vesper-3" data-testid="lesson-up-next">
              Up next
            </Tag>
          )
        )}
      </div>
      <div className="flex flex-1 flex-col gap-vesper-4 p-vesper-4">
        <div className="flex flex-col gap-vesper-1">
          <Typography as="h3" variant="label-md" className="text-vesper-text-primary">
            {lesson.title}
          </Typography>
          <Typography as="span" variant="label-xs-mono" className="text-vesper-text-tertiary">
            {lesson.steps_count} step{lesson.steps_count === 1 ? '' : 's'} · {fmtDuration(lesson.duration)}
          </Typography>
          <Typography as="span" variant="copy-xs" className="text-vesper-text-tertiary">
            Taught by {lesson.expert.name}
          </Typography>
        </div>
        <div className="mt-auto flex flex-col gap-vesper-2">
          <Typography as="span" variant="label-xs" className="text-vesper-text-secondary" data-testid="lesson-card-state">
            {state}
          </Typography>
          <ProgressBar size="sm" value={total ? (progress?.passed ? 100 : (done / total) * 100) : 0} aria-label={`${lesson.title}: ${state}`} />
        </div>
        <Button
          as={Link}
          to={`/lessons/${lesson.skill_id}`}
          size="sm"
          variant={primary ? 'primary' : 'subtle'}
          className="self-start"
          aria-label={`${verb} ${lesson.title}`}
          data-testid={`lesson-open-${lesson.skill_id}`}
        >
          {verb}
        </Button>
      </div>
    </li>
  )
}
