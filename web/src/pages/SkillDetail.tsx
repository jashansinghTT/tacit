import { useEffect } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { useQueryClient } from '@tanstack/react-query'
import { Bot, GraduationCap, Store, UserCheck } from 'lucide-react'
import { useSkill, useSkillJob, useTracks, useTwin, qk } from '@/lib/api/queries'
import { fmtDate } from '@/lib/format'
import { usePlayback } from '@/lib/playback'
import { Page, PageHeader } from '@/components/layout/Page'
import { Avatar, Badge, SkillStatusBadge, ButtonLink, EmptyState, ErrorState, Skeleton, Tabs, VerifiedBadge } from '@/components/ui'
import { OverviewTab } from '@/components/skill/OverviewTab'
import { TwinTab } from '@/components/skill/TwinTab'
import { SopTab } from '@/components/skill/SopTab'
import { VerifyTab } from '@/components/skill/VerifyTab'
import { AnswerTab } from '@/components/skill/AnswerTab'
import { AuditTab } from '@/components/skill/AuditTab'
import { ProcessingPanel } from '@/components/skill/ProcessingPanel'
import { Section } from '@/components/skill/Section'

type Tab = 'overview' | 'twin' | 'sop' | 'verify' | 'answer' | 'audit'
const TABS: Tab[] = ['overview', 'twin', 'sop', 'verify', 'answer', 'audit']

export default function SkillDetailPage() {
  const { id } = useParams()
  const [params, setParams] = useSearchParams()
  const navigate = useNavigate()
  const qc = useQueryClient()
  const tab = (TABS.includes(params.get('tab') as Tab) ? params.get('tab') : 'overview') as Tab
  const skill = useSkill(id)
  const s = skill.data
  const ready = s?.status === 'ready'
  const tracks = useTracks(id, ready && (tab === 'overview' || tab === 'twin'))
  const twin = useTwin(id, ready && tab === 'twin')
  const pb = usePlayback(s?.source.duration ?? 1)
  const { job, state: jobState } = useSkillJob(id, s?.status === 'processing' ? s.job_id : null, () => {
    void qc.invalidateQueries({ queryKey: qk.skill(id ?? '') })
    void qc.invalidateQueries({ queryKey: ['skills'] })
  })

  useEffect(() => {
    pb.setLoop(null)
    // reset the loop when switching skills
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id])

  if (skill.isError)
    return (
      <Page testId="page-skill">
        <ErrorState error={skill.error} onRetry={() => skill.refetch()} className="py-24" />
      </Page>
    )
  if (!s)
    return (
      <Page testId="page-skill">
        <Skeleton className="mb-10 h-24 w-2/3" />
        <Skeleton className="h-[520px] rounded-xl" />
      </Page>
    )

  const pending = s.qa.filter((q) => !q.answer).length
  const setTab = (t: Tab) => setParams(t === 'overview' ? {} : { tab: t }, { replace: true })
  const canList = ready && s.verification.status === 'verified'

  return (
    <Page testId="page-skill" wide>
      <PageHeader
        crumbs={[{ label: 'Skills', to: '/skills' }, { label: s.title }]}
        title={s.title}
        meta={
          <>
            <span className="flex items-center gap-2 text-[13px] text-fg-muted">
              <Avatar name={s.expert.name} size={22} />
              {s.expert.name}
              {s.expert.title && <span className="text-fg-subtle">· {s.expert.title}</span>}
            </span>
            <span className="text-fg-faint">·</span>
            <span className="text-[13px] text-fg-subtle">{fmtDate(s.created_at)}</span>
            <span className="mx-1 h-3.5 w-px bg-line-strong" aria-hidden />
            <VerifiedBadge status={s.verification.status} score={s.verification.score} />
            {s.consent.signed_by ? (
              <span className="flex items-center gap-1.5 text-xs text-fg-subtle" title="Motion, gaze and text shared with consent; raw video and face never">
                <UserCheck className="size-3.5" aria-hidden />
                Consent signed
              </span>
            ) : (
              <Badge tone="warn">No consent yet</Badge>
            )}
            {s.status !== 'ready' && <SkillStatusBadge status={s.status} />}
          </>
        }
        actions={
          <>
            <ButtonLink to={`/learn/${s.id}`} variant="outline" icon={<GraduationCap className="size-4" />} data-testid="action-teach">
              Teach
            </ButtonLink>
            <ButtonLink to={`/robot/${s.id}`} variant="outline" icon={<Bot className="size-4" />} data-testid="action-robot">
              Robot Lab
            </ButtonLink>
            {s.listing_id ? (
              <ButtonLink to={`/exchange/${s.listing_id}`} variant="outline" icon={<Store className="size-4" />}>
                View listing
              </ButtonLink>
            ) : (
              <ButtonLink
                to={canList ? `/exchange/sell/${s.id}` : '#'}
                onClick={(e) => !canList && e.preventDefault()}
                aria-disabled={!canList}
                title={canList ? undefined : 'Only ready, verified skills can be listed'}
                variant={canList ? 'primary' : 'outline'}
                icon={<Store className="size-4" />}
                className={canList ? undefined : 'pointer-events-none opacity-50'}
                data-testid="action-list"
              >
                List on Exchange
              </ButtonLink>
            )}
          </>
        }
      />

      {s.status === 'processing' ? (
        <div className="grid gap-x-12 gap-y-14 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
          <ProcessingPanel job={job} state={jobState} />
          <Section title={s.steps.length ? 'Steps found so far' : 'What happens next'} meta={s.steps.length ? 'the skill fills in stage by stage' : undefined}>
            {s.steps.length ? (
              <ol className="divide-y divide-line border-t border-line">
                {s.steps.map((st) => (
                  <li key={st.id} className="flex items-center gap-4 py-3">
                    <div className="aspect-video w-24 shrink-0 overflow-hidden rounded-md bg-ink-950 ring-1 ring-line">{st.keyframe && <img src={st.keyframe} alt="" className="size-full object-cover" loading="lazy" />}</div>
                    <div className="min-w-0">
                      <div className="truncate text-[13px] text-fg">
                        <span className="telemetry mr-2.5 text-fg-faint">{String(st.index).padStart(2, '0')}</span>
                        {st.title}
                      </div>
                      <div className="mt-0.5 truncate text-xs text-fg-subtle">{st.instruction || 'Writing the instruction…'}</div>
                    </div>
                  </li>
                ))}
              </ol>
            ) : (
              <p className="max-w-xl text-[13px] leading-relaxed text-fg-muted">
                The box is turning the capture into a skill: tracking every frame, finding the steps, writing the lesson, the SOP and the robot program, checking the recording is real, building the 3D twin and recording narration. This page fills in as it goes.
              </p>
            )}
          </Section>
        </div>
      ) : s.status === 'failed' ? (
        <EmptyState title="Processing failed" className="rounded-xl border border-line py-20">
          {job?.error ?? 'The pipeline did not finish. Try processing it again from the Studio.'}
        </EmptyState>
      ) : (
        <>
          <Tabs<Tab>
            label="Skill sections"
            value={tab}
            onChange={setTab}
            className="mb-12"
            items={[
              { key: 'overview', label: 'Overview' },
              { key: 'twin', label: 'Twin' },
              { key: 'sop', label: 'SOP' },
              { key: 'verify', label: 'Verify' },
              { key: 'answer', label: 'Answer questions', count: pending },
              { key: 'audit', label: 'Audit a run' },
            ]}
          />
          <div role="tabpanel" aria-label={tab}>
            {tab === 'overview' && <OverviewTab skill={s} tracks={tracks.data} pb={pb} />}
            {tab === 'twin' && <TwinTab skill={s} twin={twin.data} tracks={tracks.data} pb={pb} loading={twin.isLoading} />}
            {tab === 'sop' && <SopTab skill={s} />}
            {tab === 'verify' && <VerifyTab skill={s} />}
            {tab === 'answer' && <AnswerTab skill={s} />}
            {tab === 'audit' && <AuditTab skill={s} />}
          </div>
        </>
      )}
      {!ready && s.status !== 'processing' && s.status !== 'failed' && (
        <p className="mt-10 text-sm text-fg-subtle">
          This skill is a draft. <Link to="/studio" className="text-fg underline decoration-line-bright underline-offset-4 hover:decoration-fg" onClick={() => navigate('/studio')}>Process it in the Studio</Link>.
        </p>
      )}
    </Page>
  )
}
