// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Admonition } from '@tenstorrent/vesper/admonition'
import { Button } from '@tenstorrent/vesper/button'
import { Chat, Globe } from '@tenstorrent/vesper/icons'
import { Select } from '@tenstorrent/vesper/select'
import { Sheet } from '@tenstorrent/vesper/sheet'
import { Skeleton } from '@tenstorrent/vesper/skeleton'
import { StatusIndicator } from '@tenstorrent/vesper/status-indicator'
import { TabsList, TabsRoot, TabTrigger } from '@tenstorrent/vesper/tabs'
import { TextButton } from '@tenstorrent/vesper/text-button'
import { Toggle } from '@tenstorrent/vesper/toggle'
import { Typography } from '@tenstorrent/vesper/typography'
import { ApiError, type Skill, type Tracks } from '@/lib/api'
import { useSkill, useTracks } from '@/lib/api/queries'
import { useLessonDetail, useProgress, type LessonDetail } from '@/lib/api/learn'
import { fmtDuration } from '@/lib/format'
import { usePlayback } from '@/lib/playback'
import { useApp } from '@/lib/store'
import { useMediaQuery } from '@/lib/useMediaQuery'
import { useHeaderTitle } from '@/components/layout/title'
import { EmptyState } from '@/components/ui/EmptyPill'
import { MONO_STATUS } from '@/components/step/status'
import { AskExpert } from '@/features/learn/AskExpert'
import { LessonContext, type LessonCtx } from '@/features/learn/context'
import { PracticeStage } from '@/features/learn/PracticeStage'
import { QuizPanel } from '@/features/learn/QuizPanel'
import { firstName, SafetyNotes, StepDetail } from '@/features/learn/StepDetail'
import { StepRail, StepSelect } from '@/features/learn/StepRail'
import { useLesson, type LessonMode } from '@/features/learn/store'
import { TraineeModal } from '@/features/learn/TraineePicker'
import { progressByLesson, useTrainee, useTraineeAsk } from '@/features/learn/trainee'
import { TUTOR_LANGS } from '@/features/learn/useTutor'
import { WatchStage } from '@/features/learn/WatchStage'

/** ← and → move between steps, unless the trainee is typing. */
function useShortcuts() {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement | null
      if (el && (el.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(el.tagName) || el.closest('[role="slider"],[role="radiogroup"],[role="tablist"]'))) return
      if (e.metaKey || e.ctrlKey || e.altKey) return
      const L = useLesson.getState()
      if (e.key === 'ArrowRight') L.next()
      else if (e.key === 'ArrowLeft') L.prev()
      else return
      e.preventDefault()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])
}

/** The lesson at the top of the rail: its title, who taught it, and how long it is. */
function LessonHead({ lesson, duration }: { lesson: LessonDetail; duration: number }) {
  return (
    <div className="flex flex-col gap-vesper-1 px-vesper-4 pt-vesper-4 pb-vesper-3" lang={lesson.lang}>
      <Typography as="p" variant="label-md" className="text-vesper-text-primary" data-testid="lesson-title">
        {lesson.title}
      </Typography>
      <Typography as="p" variant="copy-xs" className="text-vesper-text-tertiary">
        {lesson.expert.name} · {lesson.steps.length} steps · {fmtDuration(duration)}
      </Typography>
    </div>
  )
}

/** Who the lesson saves progress for, at the top of the rail. */
function TraineeLine() {
  const name = useTrainee((s) => s.name)
  const ask = useTraineeAsk((s) => s.setOpen)
  return (
    <div className="flex items-center justify-between gap-vesper-2 border-b border-vesper-border-tertiary px-vesper-4 py-vesper-3" data-testid="trainee-line">
      <div className="flex min-w-0 flex-col">
        <Typography as="span" variant="label-xs" className="text-vesper-text-tertiary">
          {name ? 'Learning as' : 'Progress is not saved'}
        </Typography>
        <Typography as="span" variant="copy-sm" className="truncate text-vesper-text-primary" data-testid="trainee-current">
          {name ?? 'Nobody chosen'}
        </Typography>
      </div>
      <TextButton size="sm" variant="accent" onClick={() => ask(true)} aria-label={name ? `Change who is learning (now ${name})` : 'Choose who is learning'} data-testid="trainee-change">
        {name ? 'Change' : 'Choose'}
      </TextButton>
    </div>
  )
}

/** The 64px toolbar over the stage (TT Studio's model toolbar): mode, language, view, and Ask on narrow screens. */
function Toolbar({ lesson, translating, view, onView, onAsk }: { lesson: LessonDetail; translating: boolean; view: 'video' | '3d'; onView: (v: 'video' | '3d') => void; onAsk?: () => void }) {
  const mode = useLesson((s) => s.mode)
  const setMode = useLesson((s) => s.setMode)
  const quiz = useLesson((s) => s.view) === 'quiz'
  const lang = useApp((s) => s.lang)
  const setLang = useApp((s) => s.setLang)
  const offered = lesson.languages.length ? TUTOR_LANGS.filter((l) => lesson.languages.some((x) => x.code === l.code)) : TUTOR_LANGS
  return (
    <div className="flex h-16 shrink-0 items-center gap-vesper-4 border-b border-vesper-border-tertiary bg-vesper-background-primary px-vesper-6" data-testid="lesson-toolbar">
      <TabsRoot variant="secondary" value={quiz ? '' : mode} onValueChange={(v) => setMode(v as LessonMode)}>
        <TabsList aria-label="Lesson mode">
          <TabTrigger value="watch" data-testid="mode-watch">
            Watch
          </TabTrigger>
          <TabTrigger value="practise" data-testid="mode-practise">
            Practise
          </TabTrigger>
        </TabsList>
      </TabsRoot>
      <div className="ml-auto flex items-center gap-vesper-3">
        {translating && <StatusIndicator as="span" state="progress" animated label="Translating" className={MONO_STATUS} data-testid="lesson-translating" />}
        <Select size="sm" icon={<Globe />} aria-label="Lesson language: text, narration and the tutor's answers" options={offered.map((l) => ({ value: l.code, label: l.label }))} value={lang} onValueChange={(v) => v && setLang(v)} className="w-36" data-testid="lesson-lang" />
        {mode === 'watch' && !quiz && (
          <Toggle
            size="sm"
            aria-label="View"
            options={[
              { value: 'video', text: 'Video' },
              { value: '3d', text: '3D', ariaLabel: '3D twin' },
            ]}
            value={view}
            onValueChange={(v) => onView(v as 'video' | '3d')}
            data-testid="lesson-view"
          />
        )}
        {onAsk && (
          <Button size="sm" variant="subtle" iconLeft={<Chat />} onClick={onAsk} data-testid="open-ask">
            Ask
          </Button>
        )}
      </div>
    </div>
  )
}

function LessonPlayer({ lesson, skill, tracks, passed, savedDone, translating }: { lesson: LessonDetail; skill: Skill | undefined; tracks: Tracks | undefined; passed: boolean; savedDone: number; translating: boolean }) {
  const reset = useLesson((s) => s.reset)
  const stepIndex = useLesson((s) => s.step)
  const view = useLesson((s) => s.view)
  const mode = useLesson((s) => s.mode)
  const step = lesson.steps.find((s) => s.index === stepIndex) ?? lesson.steps[0]
  const duration = skill?.source.duration || lesson.steps.at(-1)?.t_end || 0
  const pb = usePlayback(duration, true)
  const { setLoop, seek } = pb
  const desktop = useMediaQuery('(min-width: 1024px)')
  const wide = useMediaQuery('(min-width: 1440px)')
  const [askOpen, setAskOpen] = useState(false)
  const [stage, setStage] = useState<'video' | '3d'>('video')
  useShortcuts()

  useEffect(() => {
    reset(lesson.skill_id, lesson.steps.length)
  }, [reset, lesson.skill_id, lesson.steps.length])

  // Loop the current step. Stop just short of the end so the video never parks on `ended`.
  useEffect(() => {
    const end = duration ? Math.min(step.t_end, duration - 0.08) : step.t_end
    setLoop([step.t_start, Math.max(step.t_start + 0.2, end)])
    seek(step.t_start)
  }, [step.id, step.t_start, step.t_end, duration, setLoop, seek])

  const ctx = useMemo<LessonCtx>(() => ({ lesson, skill, tracks, pb, step }), [lesson, skill, tracks, pb, step])

  return (
    <LessonContext.Provider value={ctx}>
      <div className="flex h-full min-h-0" data-testid="lesson-player">
        {desktop && (
          <aside className="flex w-[var(--tt-robotics-rail-width)] shrink-0 flex-col overflow-y-auto border-r border-vesper-border-tertiary bg-vesper-background-primary" aria-label="Lesson">
            <LessonHead lesson={lesson} duration={duration} />
            <TraineeLine />
            <StepRail lesson={lesson} quizPassed={passed} savedDone={savedDone} />
          </aside>
        )}
        <div className="flex min-w-0 flex-1 flex-col">
          <Toolbar lesson={lesson} translating={translating} view={stage} onView={setStage} onAsk={wide ? undefined : () => setAskOpen(true)} />
          <div className="min-h-0 flex-1 overflow-y-auto">
            <div className="mx-auto flex w-full max-w-[52rem] flex-col gap-vesper-6 px-vesper-6 py-vesper-6" data-testid="lesson-main" data-mode={mode} data-view={view} data-step={step.index}>
              {!desktop && (
                <div className="flex flex-col gap-vesper-3 rounded-vesper-2 border border-vesper-border-tertiary bg-vesper-background-primary pb-vesper-3">
                  <LessonHead lesson={lesson} duration={duration} />
                  <TraineeLine />
                  <div className="px-vesper-3">
                    <StepSelect lesson={lesson} />
                  </div>
                </div>
              )}
              {skill?.status === 'processing' && (
                <Admonition variant="warning" size="sm" subtle data-testid="lesson-updating">
                  This skill is being processed again; its steps may change.
                </Admonition>
              )}
              {view === 'quiz' ? (
                <QuizPanel />
              ) : (
                <>
                  {mode === 'watch' ? <WatchStage view={stage} /> : <PracticeStage />}
                  <StepDetail />
                  <SafetyNotes />
                </>
              )}
            </div>
          </div>
        </div>
        {wide ? (
          <aside className="flex w-[var(--tt-robotics-aside-width)] shrink-0 flex-col border-l border-vesper-border-tertiary bg-vesper-background-primary" aria-label="Ask the expert">
            <AskExpert className="h-full" />
          </aside>
        ) : (
          <Sheet
            open={askOpen}
            onOpenChange={setAskOpen}
            side="right"
            title="Ask the expert"
            description={`Answers come from ${firstName(lesson.expert.name)}'s recording and answers.`}
            data-testid="ask-sheet"
          >
            <AskExpert header={false} className="h-[calc(100vh-10rem)]" />
          </Sheet>
        )}
      </div>
      <TraineeModal />
    </LessonContext.Provider>
  )
}

function LessonSkeleton() {
  return (
    <div className="flex h-full min-h-0" aria-busy="true" aria-label="Loading the lesson">
      <div className="hidden w-[var(--tt-robotics-rail-width)] shrink-0 flex-col gap-vesper-2 border-r border-vesper-border-tertiary p-vesper-4 lg:flex">
        {[0, 1, 2, 3, 4].map((i) => (
          <Skeleton key={i} height={48} />
        ))}
      </div>
      <div className="mx-auto flex w-full max-w-[52rem] flex-col gap-vesper-4 p-vesper-6">
        <Skeleton height={40} />
        <Skeleton height={320} className="rounded-vesper-2" />
        <Skeleton height={120} />
      </div>
    </div>
  )
}

/** The trainee player (`/lessons/:id`, design brief 9): steps rail, the stage, and "Ask the expert". */
export default function LessonPage() {
  const { skillId } = useParams()
  const lang = useApp((s) => s.lang)
  const lesson = useLessonDetail(skillId, lang)
  const translating = lesson.isPlaceholderData && lesson.isFetching
  const skill = useSkill(skillId)
  const tracks = useTracks(skillId)
  const progress = useProgress()
  const trainee = useTrainee((s) => s.name)
  const saved = useMemo(() => (skillId ? progressByLesson(progress.data, trainee).get(skillId) : undefined), [progress.data, trainee, skillId])
  const notFound = lesson.error instanceof ApiError && lesson.error.status === 404
  useHeaderTitle(lesson.data?.title, { label: 'Lessons', to: '/lessons' })

  const back = (
    <Button as={Link} to="/lessons" size="sm" variant="subtle">
      Go to Lessons
    </Button>
  )

  return (
    <div data-testid="page-lesson" className="h-full">
      {lesson.isLoading ? (
        <LessonSkeleton />
      ) : notFound ? (
        <EmptyState title="Lesson not found" action={back} testId="lesson-missing">
          There is no skill {skillId} on this box. It may have been deleted.
        </EmptyState>
      ) : lesson.error ? (
        <EmptyState title="The lesson did not load" action={<Button size="sm" variant="subtle" onClick={() => void lesson.refetch()}>Try again</Button>}>
          {(lesson.error as Error).message}
        </EmptyState>
      ) : lesson.data && lesson.data.steps.length === 0 ? (
        <EmptyState title="No steps yet" action={back}>
          The skill is still being processed. Its lesson appears when the steps are written.
        </EmptyState>
      ) : lesson.data ? (
        <LessonPlayer
          key={lesson.data.skill_id}
          lesson={lesson.data}
          skill={skill.data}
          tracks={tracks.data}
          passed={Boolean(saved?.passed)}
          savedDone={saved?.steps_done ?? 0}
          translating={translating}
        />
      ) : null}
    </div>
  )
}
