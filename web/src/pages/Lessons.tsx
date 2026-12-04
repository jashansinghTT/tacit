// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Button } from '@tenstorrent/vesper/button'
import { Chip } from '@tenstorrent/vesper/chip'
import { IconButton } from '@tenstorrent/vesper/icon-button'
import { CircleAdd, Download } from '@tenstorrent/vesper/icons'
import { Skeleton } from '@tenstorrent/vesper/skeleton'
import { StatusIndicator } from '@tenstorrent/vesper/status-indicator'
import { TabPanel, TabsList, TabsRoot, TabTrigger } from '@tenstorrent/vesper/tabs'
import { Typography } from '@tenstorrent/vesper/typography'
import { useLessonList, useProgress } from '@/lib/api/learn'
import { EmptyState } from '@/components/ui/EmptyPill'
import { MONO_STATUS } from '@/components/step/status'
import { LessonCard } from '@/features/learn/LessonCard'
import { TraineePicker } from '@/features/learn/TraineePicker'
import { progressByLesson, progressLines, sameName, useTrainee, type ProgressLine } from '@/features/learn/trainee'

type Tab = 'lessons' | 'progress'

const day = (iso: string) => new Date(iso).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
const pct = (v: number | null) => (v == null ? '---' : `${Math.round(v * 100)}%`)

/** The lessons on this box as cards, with the chosen trainee's progress on each (design brief 9). */
function LessonsTab() {
  const lessons = useLessonList()
  const progress = useProgress()
  const trainee = useTrainee((s) => s.name)
  const mine = useMemo(() => progressByLesson(progress.data, trainee), [progress.data, trainee])
  const list = useMemo(() => lessons.data ?? [], [lessons.data])
  // The lesson to pick up next: the one touched most recently and not yet passed, else the first not passed.
  const next = useMemo(() => {
    const open = list.filter((l) => !mine.get(l.skill_id)?.passed)
    const touched = open.filter((l) => mine.has(l.skill_id)).sort((a, b) => (mine.get(a.skill_id)!.updated_at < mine.get(b.skill_id)!.updated_at ? 1 : -1))
    return (touched[0] ?? open[0] ?? list[0])?.skill_id
  }, [list, mine])

  if (lessons.isSuccess && list.length === 0) {
    return (
      <EmptyState
        title="No lessons yet"
        testId="lessons-empty"
        action={
          <Button as={Link} to="/new" size="sm" variant="subtle" iconLeft={<CircleAdd />}>
            New skill
          </Button>
        }
      >
        A lesson appears here as soon as an expert's video has been turned into a skill.
      </EmptyState>
    )
  }

  return (
    <div className="flex flex-col gap-vesper-6">
      <TraineePicker />
      {lessons.isError ? (
        <EmptyState title="Lessons did not load" action={<Button size="sm" variant="subtle" onClick={() => void lessons.refetch()}>Try again</Button>}>
          {(lessons.error as Error).message}
        </EmptyState>
      ) : (
        <ul className="grid grid-cols-[repeat(auto-fill,minmax(18rem,1fr))] gap-vesper-6" aria-label="Lessons" aria-busy={lessons.isLoading} data-testid="lesson-grid">
          {lessons.isLoading
            ? [0, 1, 2].map((i) => (
                <li key={i}>
                  <Skeleton height={320} className="rounded-vesper-2" />
                </li>
              ))
            : list.map((l) => <LessonCard key={l.skill_id} lesson={l} progress={mine.get(l.skill_id)} primary={l.skill_id === next} />)}
        </ul>
      )}
    </div>
  )
}

const cell = 'px-vesper-4 py-vesper-3 whitespace-nowrap'

function QuizCell({ line }: { line: ProgressLine }) {
  if (line.passed) {
    return (
      <span className="inline-flex items-center gap-vesper-2">
        <StatusIndicator as="span" state="ready" label="Passed" className={MONO_STATUS} />
        {line.certificate && (
          <IconButton
            as="a"
            href={line.certificate}
            download
            size="xs"
            variant="ghost"
            icon={<Download />}
            aria-label={`Download the pass record for ${line.name}, ${line.skill_title}`}
          />
        )}
      </span>
    )
  }
  if (line.quiz_score != null) return <StatusIndicator as="span" state="error" label={`Not passed · ${pct(line.quiz_score)}`} className={MONO_STATUS} />
  return (
    <Typography as="span" variant="copy-sm-mono" className="text-vesper-text-tertiary">
      ---
    </Typography>
  )
}

/** Everyone's progress (the old Team page), as TT Studio's table. */
function ProgressTab() {
  const progress = useProgress()
  const trainee = useTrainee((s) => s.name)
  const [onlyMe, setOnlyMe] = useState(false)
  const lines = useMemo(() => progressLines(progress.data), [progress.data])
  const rows = onlyMe && trainee ? lines.filter((l) => sameName(l.name, trainee)) : lines
  const people = new Set(lines.map((l) => l.name.toLowerCase())).size

  return (
    <div className="flex flex-col gap-vesper-4">
      <div className="flex flex-wrap items-center gap-vesper-2" role="group" aria-label="Show progress for">
        <Chip size="sm" selected={!onlyMe} onChange={() => setOnlyMe(false)} data-testid="progress-everyone">
          Everyone <span className="font-vesper-mono tabular-nums opacity-70">{people}</span>
        </Chip>
        {trainee && (
          <Chip size="sm" selected={onlyMe} onChange={() => setOnlyMe(true)} data-testid="progress-me">
            {trainee}
          </Chip>
        )}
      </div>
      <div className="overflow-x-auto rounded-vesper-4 bg-vesper-background-secondary p-vesper-6">
        <table className="w-full min-w-[48rem] border-separate border-spacing-0" aria-label="Trainee progress" data-testid="progress-table">
          <thead>
            <tr>
              {['Trainee', 'Lesson', 'Steps practised', 'Best match', 'Quiz', 'Updated'].map((h) => (
                <th key={h} scope="col" className="border-b border-vesper-border-secondary px-vesper-4 pb-vesper-4 text-left font-normal">
                  <Typography as="span" variant="label-md" className="text-vesper-text-secondary">
                    {h}
                  </Typography>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="[&>tr:first-child>td]:pt-vesper-4">
            {progress.isLoading &&
              [0, 1, 2, 3].map((i) => (
                <tr key={i}>
                  <td colSpan={6} className="px-vesper-4 py-vesper-2">
                    <Skeleton height={40} />
                  </td>
                </tr>
              ))}
            {progress.isSuccess && rows.length === 0 && (
              <tr>
                <td colSpan={6} className="h-72 text-center">
                  <EmptyState title="No progress yet" className="py-vesper-8">
                    Progress shows here once someone practises a step on camera or takes a quiz.
                  </EmptyState>
                </td>
              </tr>
            )}
            {rows.map((l) => (
              <tr key={`${l.name}-${l.skill_id}`} data-testid={`progress-row-${l.skill_id}`} className="odd:[&>td]:bg-vesper-tint-neutral-200 [&>td:first-child]:rounded-l-vesper-2 [&>td:last-child]:rounded-r-vesper-2">
                <td className={cell}>
                  <Typography as="span" variant="label-md">
                    {l.name}
                  </Typography>
                </td>
                <td className={cell}>
                  <Typography
                    as={Link}
                    to={`/lessons/${l.skill_id}`}
                    variant="copy-sm"
                    className="rounded-vesper-half text-vesper-text-primary outline-none hover:underline focus-visible:shadow-vesper-focus-ring"
                  >
                    {l.skill_title}
                  </Typography>
                </td>
                <td className={cell}>
                  <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                    {l.steps_done}/{l.steps_total}
                  </Typography>
                </td>
                <td className={cell}>
                  <Typography as="span" variant="copy-sm-mono" className="tabular-nums">
                    {pct(l.best_score)}
                  </Typography>
                </td>
                <td className={cell}>
                  <QuizCell line={l} />
                </td>
                <td className={cell}>
                  <Typography as="span" variant="copy-sm-mono" className="text-vesper-text-secondary">
                    {day(l.updated_at)}
                  </Typography>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

/** Lessons (`/lessons`): every lesson on the box, and a Progress tab with everyone's results (design brief 8.1, 9). */
export default function LessonsPage() {
  const [params, setParams] = useSearchParams()
  const tab: Tab = params.get('tab') === 'progress' ? 'progress' : 'lessons'
  const setTab = (t: string) => setParams(t === 'progress' ? { tab: 'progress' } : {}, { replace: true })
  return (
    <div data-testid="page-learn" className="mx-auto flex w-full max-w-tt-robotics-column-wide flex-col px-vesper-6 pt-vesper-6 pb-vesper-16 lg:px-vesper-10">
      <TabsRoot value={tab} onValueChange={setTab} className="flex flex-col gap-vesper-6">
        <TabsList aria-label="Lessons sections">
          <TabTrigger value="lessons" data-testid="lessons-tab-lessons">
            Lessons
          </TabTrigger>
          <TabTrigger value="progress" data-testid="lessons-tab-progress">
            Progress
          </TabTrigger>
        </TabsList>
        <TabPanel value="lessons">
          <LessonsTab />
        </TabPanel>
        <TabPanel value="progress">
          <ProgressTab />
        </TabPanel>
      </TabsRoot>
    </div>
  )
}
