import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { ArrowRight, Clock, GraduationCap, ListChecks, Play } from 'lucide-react'
import { cn } from '@/lib/cn'
import type { LessonItem } from '@/lib/api/learn'
import { fmtDuration } from '@/lib/format'
import { Avatar, Badge, VerifiedBadge } from '@/components/ui'

export function lessonState(l: LessonItem): 'certified' | 'progress' | 'new' {
  if (l.progress?.passed) return 'certified'
  if (l.progress && (l.progress.steps_done > 0 || (l.progress.best_score ?? 0) > 0)) return 'progress'
  return 'new'
}

/** Steps done as a row of segments, one per step. */
export function StepSegments({ done, total, className }: { done: number; total: number; className?: string }) {
  const n = Math.max(1, total)
  return (
    <div className={cn('flex gap-[3px]', className)} role="meter" aria-label="Steps practised" aria-valuemin={0} aria-valuemax={n} aria-valuenow={done}>
      {Array.from({ length: n }, (_, i) => (
        <span key={i} className={cn('h-[3px] flex-1 rounded-full', i < done ? 'bg-fg' : 'bg-white/[0.09]')} />
      ))}
    </div>
  )
}

function StateBadge({ lesson }: { lesson: LessonItem }) {
  const s = lessonState(lesson)
  if (s === 'certified')
    return (
      <Badge tone="ok" icon={<GraduationCap className="size-3" />}>
        Certified
      </Badge>
    )
  if (s === 'progress') return <Badge tone="ion">In progress</Badge>
  return <Badge>New</Badge>
}

export function LessonCard({ lesson, index = 0 }: { lesson: LessonItem; index?: number }) {
  const p = lesson.progress
  const total = p?.steps_total || lesson.steps_count
  return (
    <motion.li initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: Math.min(index, 8) * 0.04, duration: 0.4, ease: [0.16, 1, 0.3, 1] }}>
      <Link to={`/learn/${lesson.skill_id}`} className="group flex h-full flex-col gap-4" data-testid={`lesson-card-${lesson.skill_id}`}>
        <div className="relative aspect-video overflow-hidden rounded-lg bg-ink-800 ring-1 ring-line transition-shadow group-hover:ring-line-bright">
          {lesson.thumb && <img src={lesson.thumb} alt="" loading="lazy" className="size-full object-cover opacity-90 transition-[transform,opacity] duration-700 ease-out group-hover:scale-[1.02] group-hover:opacity-100" />}
          <span className="absolute bottom-3 left-3 grid size-8 place-items-center rounded-full bg-ink-950/70 text-fg opacity-0 ring-1 ring-white/15 backdrop-blur transition-opacity group-hover:opacity-100">
            <Play className="size-3.5 translate-x-px fill-current" />
          </span>
        </div>
        <div className="flex flex-1 flex-col gap-3">
          <div className="flex flex-wrap items-center gap-1.5">
            <StateBadge lesson={lesson} />
            {lesson.verification_status && <VerifiedBadge status={lesson.verification_status} />}
          </div>
          <div>
            <h3 className="line-clamp-1 text-[15px] font-medium tracking-[-0.01em] text-fg">{lesson.title}</h3>
            {lesson.summary && <p className="mt-1 line-clamp-2 text-[13px] leading-relaxed text-fg-subtle">{lesson.summary}</p>}
          </div>
          <div className="mt-auto flex items-center gap-3 text-[11.5px] text-fg-subtle">
            <span className="inline-flex min-w-0 items-center gap-1.5">
              <Avatar name={lesson.expert.name} size={18} />
              <span className="truncate text-fg-muted">{lesson.expert.name}</span>
            </span>
            <span className="inline-flex items-center gap-1">
              <ListChecks className="size-3" /> {lesson.steps_count}
            </span>
            <span className="telemetry inline-flex items-center gap-1">
              <Clock className="size-3" /> {fmtDuration(lesson.duration)}
            </span>
            {p?.best_score ? <span className={cn('telemetry ml-auto', p.best_score >= 0.8 ? 'text-ok' : p.best_score >= 0.6 ? 'text-warn' : 'text-fg-muted')}>best {Math.round(p.best_score * 100)}</span> : null}
          </div>
          <StepSegments done={p?.steps_done ?? 0} total={total} />
        </div>
      </Link>
    </motion.li>
  )
}

/** The lesson to pick up next, shown large at the top of the Learn page. */
export function ContinueCard({ lesson }: { lesson: LessonItem }) {
  const s = lessonState(lesson)
  const p = lesson.progress
  const total = p?.steps_total || lesson.steps_count
  return (
    <Link to={`/learn/${lesson.skill_id}`} className="group grid items-center gap-8 md:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)] lg:gap-14" data-testid="continue-lesson">
      <div className="relative aspect-video overflow-hidden rounded-xl bg-ink-800 ring-1 ring-line transition-shadow group-hover:ring-line-bright">
        {lesson.thumb && <img src={lesson.thumb} alt="" className="absolute inset-0 size-full object-cover transition-transform duration-700 ease-out group-hover:scale-[1.015]" />}
        <span className="absolute bottom-4 left-4 grid size-11 place-items-center rounded-full bg-ink-950/70 text-fg ring-1 ring-white/20 backdrop-blur transition-colors group-hover:bg-fg group-hover:text-ink-950">
          <Play className="size-4 translate-x-px fill-current" />
        </span>
      </div>
      <div className="flex flex-col gap-6">
        <div>
          <div className="eyebrow">{s === 'progress' ? 'Continue where you left off' : s === 'certified' ? 'Practise again' : 'Start here'}</div>
          <h2 className="mt-3 text-[30px] leading-[1.1] font-medium tracking-[-0.03em] text-fg lg:text-[34px]">{lesson.title}</h2>
          {lesson.summary && <p className="mt-3 line-clamp-3 max-w-lg text-[15px] leading-relaxed text-fg-muted">{lesson.summary}</p>}
        </div>
        <div className="flex flex-wrap items-center gap-2 text-[13px] text-fg-muted">
          <Avatar name={lesson.expert.name} size={22} />
          Taught by <span className="text-fg">{lesson.expert.name}</span>
          <span className="text-fg-faint">·</span>
          {lesson.steps_count} steps
          <span className="text-fg-faint">·</span>
          <span className="telemetry">{fmtDuration(lesson.duration)}</span>
        </div>
        <div className="max-w-sm">
          <div className="mb-2 flex justify-between text-[11.5px] text-fg-subtle">
            <span>
              {p?.steps_done ?? 0} of {total} steps practised
            </span>
            {p?.best_score ? <span className="telemetry">best match {Math.round(p.best_score * 100)}</span> : null}
          </div>
          <StepSegments done={p?.steps_done ?? 0} total={total} />
        </div>
        <span className="inline-flex h-10 w-fit items-center gap-2 rounded-md bg-ion px-4 text-sm font-medium text-ion-ink transition-colors group-hover:bg-white">
          {s === 'progress' ? 'Continue lesson' : 'Start lesson'} <ArrowRight className="size-4 transition-transform group-hover:translate-x-0.5" />
        </span>
      </div>
    </Link>
  )
}
