import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { Clock, Layers, Loader2, Plus, Search, Store } from 'lucide-react'
import { useSkills } from '@/lib/api/queries'
import type { SkillSummary } from '@/lib/api'
import { fmtAgo, fmtDuration } from '@/lib/format'
import { cn } from '@/lib/cn'
import { Page, PageHeader } from '@/components/layout/Page'
import { Badge, ButtonLink, EmptyState, ErrorState, Segmented, SkillStatusBadge, Skeleton, TextInput, VerifiedBadge } from '@/components/ui'

export function SkillCard({ s }: { s: SkillSummary }) {
  return (
    <Link to={`/skills/${s.id}`} className="group flex flex-col rounded-xl outline-none focus-visible:ring-2 focus-visible:ring-ion focus-visible:ring-offset-8 focus-visible:ring-offset-ink-900" data-testid={`skill-card-${s.id}`}>
      <div className="relative aspect-video overflow-hidden rounded-xl bg-ink-950 ring-1 ring-line transition-shadow group-hover:ring-line-bright">
        {s.thumb && <img src={s.thumb} alt="" loading="lazy" className="size-full object-cover opacity-80 transition-[opacity,transform] duration-500 group-hover:scale-[1.02] group-hover:opacity-100" />}
        <div className="absolute top-3 left-3 flex gap-1 rounded-full bg-ink-950/80 p-0.5 backdrop-blur">
          <SkillStatusBadge status={s.status} />
          {s.listed && <Badge icon={<Store className="size-3" />}>Listed</Badge>}
        </div>
        {s.status === 'processing' && (
          <div className="absolute inset-0 grid place-items-center">
            <Loader2 className="size-6 animate-spin text-fg" />
          </div>
        )}
      </div>
      <div className="mt-5 flex items-start justify-between gap-4">
        <h3 className="text-base font-medium tracking-[-0.01em] text-fg">{s.title}</h3>
        <VerifiedBadge status={s.verification_status} />
      </div>
      <p className="mt-1.5 line-clamp-2 text-[13px] leading-relaxed text-fg-subtle">{s.summary}</p>
      <div className="telemetry mt-4 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-fg-faint">
        <span className="flex items-center gap-1.5">
          <Layers className="size-3" /> {s.steps_count} steps
        </span>
        <span className="flex items-center gap-1.5">
          <Clock className="size-3" /> {fmtDuration(s.duration)}
        </span>
        <span className="ml-auto font-sans">
          {s.expert.name} · {fmtAgo(s.created_at)}
        </span>
      </div>
    </Link>
  )
}

type Filter = 'all' | 'ready' | 'processing' | 'draft'

export default function SkillsPage() {
  const skills = useSkills()
  const [filter, setFilter] = useState<Filter>('all')
  const [q, setQ] = useState('')
  const list = useMemo(
    () =>
      (skills.data ?? [])
        .filter((s) => filter === 'all' || s.status === filter)
        .filter((s) => !q || `${s.title} ${s.summary} ${s.expert.name}`.toLowerCase().includes(q.toLowerCase())),
    [skills.data, filter, q],
  )
  const counts = useMemo(() => {
    const c = { all: 0, ready: 0, processing: 0, draft: 0 }
    for (const s of skills.data ?? []) {
      c.all++
      if (s.status in c) c[s.status as keyof typeof c]++
    }
    return c
  }, [skills.data])
  return (
    <Page testId="page-skills">
      <PageHeader
        eyebrow="Skills"
        title="Captured skills"
        description="Every capture becomes a skill: steps with the expert's reasons, a 3D twin, standard work, a verification score and a robot program."
        actions={
          <ButtonLink to="/studio" variant="primary" icon={<Plus className="size-4" />} data-testid="new-capture">
            New capture
          </ButtonLink>
        }
      />
      <div className="mb-10 flex flex-col gap-3 border-b border-line pb-6 sm:flex-row sm:items-center sm:justify-between">
        <Segmented
          label="Filter by status"
          value={filter}
          onChange={setFilter}
          size="md"
          items={(['all', 'ready', 'processing', 'draft'] as Filter[]).map((k) => ({
            key: k,
            label: (
              <span className="flex items-center gap-1.5">
                {k[0].toUpperCase() + k.slice(1)}
                <span className={cn('telemetry text-[10px]', filter === k ? 'text-fg-muted' : 'text-fg-faint')}>{counts[k]}</span>
              </span>
            ),
          }))}
        />
        <TextInput placeholder="Search skills" value={q} onChange={(e) => setQ(e.target.value)} icon={<Search className="size-4" />} className="sm:w-72" aria-label="Search skills" />
      </div>
      {skills.isError ? (
        <ErrorState error={skills.error} onRetry={() => skills.refetch()} className="py-24" />
      ) : skills.isLoading ? (
        <div className="grid gap-x-8 gap-y-14 sm:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 6 }, (_, i) => (
            <Skeleton key={i} className="h-80 rounded-xl" />
          ))}
        </div>
      ) : list.length === 0 ? (
        <EmptyState
          title={q || filter !== 'all' ? 'No skills match' : 'No skills yet'}
          action={
            <ButtonLink to="/studio" variant="outline" size="sm">
              Capture the first one
            </ButtonLink>
          }
          className="py-24"
        >
          Record an expert in the Studio, upload a video, or start from the sample.
        </EmptyState>
      ) : (
        <div className="grid gap-x-8 gap-y-14 sm:grid-cols-2 xl:grid-cols-3">
          {list.map((s) => (
            <SkillCard key={s.id} s={s} />
          ))}
        </div>
      )}
    </Page>
  )
}
