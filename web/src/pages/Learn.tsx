import { useMemo, useState } from 'react'
import { ArrowRight, BookOpen, Camera, GraduationCap, Hand, MessageCircle, UserRound } from 'lucide-react'
import { Page, PageHeader } from '@/components/layout/Page'
import { Button, ButtonLink, EmptyState, ErrorState, Segmented, Skeleton, Stat } from '@/components/ui'
import { useLessonList, type LessonItem } from '@/lib/api/learn'
import { useUsers } from '@/lib/api/queries'
import { personaOf, useApp } from '@/lib/store'
import { ContinueCard, LessonCard, lessonState } from '@/features/learn/LessonCard'

type Filter = 'all' | 'progress' | 'new' | 'certified'

function pickContinue(lessons: LessonItem[]): LessonItem | undefined {
  return lessons.find((l) => lessonState(l) === 'progress') ?? lessons.find((l) => lessonState(l) === 'new' && l.verification_status === 'verified') ?? lessons[0]
}

const HOW = [
  { icon: BookOpen, title: 'Watch', body: 'Each step looped from the expert’s own recording, narrated, with their reason in their words.' },
  { icon: Camera, title: 'Practise', body: 'Do the step on camera. Your hands are lined up with the expert’s and scored live.' },
  { icon: MessageCircle, title: 'Ask', body: 'Ask why, by voice or text. Answers come from the expert’s record, spoken in your language.' },
  { icon: Hand, title: 'Feel', body: 'With a Reflex glove the expert’s finger motion moves your hand. No glove? Watch the virtual one.' },
]

function PersonaNote() {
  const persona = useApp((s) => s.persona)
  const setPersona = useApp((s) => s.setPersona)
  const users = useUsers()
  const p = personaOf(persona)
  if (p.role === 'trainee') return null
  const name = users.data?.find((u) => u.id === persona)?.name ?? p.name
  return (
    <div className="mb-12 flex flex-wrap items-center gap-x-3 gap-y-2 border-y border-line py-3 text-[13px] text-fg-muted" data-testid="persona-note">
      <UserRound className="size-4 text-fg-subtle" />
      <span>
        You are viewing as <span className="text-fg">{name}</span> ({p.roleLabel.toLowerCase()}). Progress and certificates are saved for whoever is learning.
      </span>
      <Button size="xs" variant="outline" className="ml-auto" onClick={() => setPersona('u_sam')} data-testid="view-as-trainee">
        View as Sam, the trainee
      </Button>
    </div>
  )
}

export default function LearnPage() {
  const lessons = useLessonList()
  const [filter, setFilter] = useState<Filter>('all')
  const list = useMemo(() => lessons.data ?? [], [lessons.data])
  const counts = useMemo(() => {
    const c = { progress: 0, new: 0, certified: 0 }
    for (const l of list) c[lessonState(l)] += 1
    return c
  }, [list])
  const best = list.map((l) => l.progress?.best_score ?? 0).filter((v) => v > 0)
  const avgBest = best.length ? best.reduce((a, b) => a + b, 0) / best.length : null
  const featured = pickContinue(list)
  const shown = list.filter((l) => filter === 'all' || lessonState(l) === filter)

  return (
    <Page testId="page-learn">
      <PageHeader
        eyebrow="Training"
        title="Learn"
        description="Lessons built from an expert's recorded hands: watch each step, practise it on camera with a live score, ask the expert why, and earn a certificate."
      />
      <PersonaNote />

      {lessons.isLoading ? (
        <div className="space-y-12" aria-busy="true">
          <div className="grid gap-8 md:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)] lg:gap-14">
            <Skeleton className="aspect-video rounded-xl" />
            <div className="space-y-4 self-center">
              <Skeleton className="h-3 w-32" />
              <Skeleton className="h-9 w-3/4" />
              <Skeleton className="h-4 w-full" />
              <Skeleton className="h-10 w-36" />
            </div>
          </div>
          <div className="grid gap-8 sm:grid-cols-2 xl:grid-cols-4">
            {Array.from({ length: 4 }, (_, i) => (
              <Skeleton key={i} className="h-[280px]" />
            ))}
          </div>
        </div>
      ) : lessons.error ? (
        <ErrorState error={lessons.error} onRetry={() => void lessons.refetch()} />
      ) : list.length === 0 ? (
        <div className="border-y border-line">
          <EmptyState
            icon={<GraduationCap className="size-5" />}
            title="No lessons yet"
            action={
              <ButtonLink to="/studio" variant="primary" size="sm" iconRight={<ArrowRight className="size-3.5" />}>
                Capture a skill
              </ButtonLink>
            }
          >
            A lesson appears here as soon as an expert's recorded skill finishes processing.
          </EmptyState>
        </div>
      ) : (
        <>
          {featured && <ContinueCard lesson={featured} />}

          <section className="mt-14 grid grid-cols-2 gap-y-6 border-y border-line py-7 md:grid-cols-4" data-testid="learn-stats">
            <Stat label="Lessons" value={list.length} hint={`${counts.new} not started`} />
            <Stat className="md:border-l md:border-line md:pl-8" label="In progress" value={counts.progress} />
            <Stat className="md:border-l md:border-line md:pl-8" label="Certified" value={counts.certified} tone={counts.certified ? 'ok' : 'neutral'} />
            <Stat className="md:border-l md:border-line md:pl-8" label="Average best match" value={avgBest === null ? '–' : Math.round(avgBest * 100)} unit={avgBest === null ? undefined : '/ 100'} />
          </section>

          <section className="mt-16" aria-labelledby="all-lessons">
            <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
              <div>
                <h2 id="all-lessons" className="text-xl font-medium tracking-[-0.02em] text-fg">
                  All lessons
                </h2>
                <p className="mt-1 text-[13px] text-fg-subtle">Every skill captured on this box becomes a lesson.</p>
              </div>
              <Segmented
                label="Filter lessons"
                value={filter}
                onChange={setFilter}
                items={[
                  { key: 'all', label: `All ${list.length}` },
                  { key: 'progress', label: `In progress ${counts.progress}` },
                  { key: 'new', label: `New ${counts.new}` },
                  { key: 'certified', label: `Certified ${counts.certified}` },
                ]}
              />
            </div>
            {shown.length ? (
              <ul className="grid gap-x-8 gap-y-12 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4" data-testid="lesson-grid">
                {shown.map((l, i) => (
                  <LessonCard key={l.skill_id} lesson={l} index={i} />
                ))}
              </ul>
            ) : (
              <p className="border-y border-line py-10 text-center text-[13px] text-fg-subtle">No lessons in this group yet.</p>
            )}
          </section>

          <section className="mt-20 border-t border-line pt-10" aria-label="How a lesson works">
            <div className="eyebrow mb-8">How a lesson works</div>
            <ol className="grid gap-x-8 gap-y-10 sm:grid-cols-2 xl:grid-cols-4">
              {HOW.map((h, i) => (
                <li key={h.title}>
                  <div className="flex items-center gap-2.5 text-fg-subtle">
                    <h.icon className="size-4" />
                    <span className="telemetry text-[11px] text-fg-faint">{String(i + 1).padStart(2, '0')}</span>
                  </div>
                  <div className="mt-4 text-[15px] font-medium text-fg">{h.title}</div>
                  <p className="mt-1.5 max-w-xs text-[13px] leading-relaxed text-fg-subtle">{h.body}</p>
                </li>
              ))}
            </ol>
          </section>
        </>
      )}
    </Page>
  )
}
