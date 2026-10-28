import { useMemo } from 'react'
import { ArrowRight, Users } from 'lucide-react'
import { Page, PageHeader } from '@/components/layout/Page'
import { ButtonLink, EmptyState, ErrorState, Skeleton, Stat } from '@/components/ui'
import { useCapturedSkills, useRobotReadiness, useTeamProgress } from '@/lib/api/learn'
import { useUsers } from '@/lib/api/queries'
import { Activity, isRobotReady, ProgressMatrix, ROBOT_TARGET, SectionHead, SkillsTable, traineesFrom } from '@/features/learn/team'

export default function TeamPage() {
  const progress = useTeamProgress()
  const skills = useCapturedSkills()
  const users = useUsers()
  const all = useMemo(() => skills.data ?? [], [skills.data])
  // Progress on skills that are not listed (hidden test skills, deleted ones) is not the team's.
  const rows = useMemo(() => (progress.data ?? []).filter((r) => all.some((s) => s.id === r.skill_id)), [progress.data, all])
  const ready = useMemo(() => all.filter((s) => s.status === 'ready'), [all])
  const robotQ = useRobotReadiness(ready.map((s) => s.id))
  const robot = useMemo(() => new Map(ready.map((s, i) => [s.id, { data: robotQ[i]?.data, loading: Boolean(robotQ[i]?.isLoading) }])), [ready, robotQ])
  const trainees = traineesFrom(users.data, rows)

  const certified = rows.filter((r) => r.passed).length
  const best = rows.map((r) => r.best_score ?? 0).filter((v) => v > 0)
  const avgBest = best.length ? best.reduce((a, b) => a + b, 0) / best.length : null
  const verified = all.filter((s) => s.verification_status === 'verified').length
  const robotReady = ready.filter((s) => isRobotReady(robot.get(s.id)?.data)).length
  const trained = ready.filter((s) => robot.get(s.id)?.data?.policy.status === 'trained').length
  const loading = progress.isLoading || skills.isLoading

  return (
    <Page wide testId="page-team">
      <PageHeader
        eyebrow="Plant manager"
        title="Team"
        description="Who has learned which skill, what the plant has captured, and which skills a robot can already do."
        actions={
          <ButtonLink to="/studio" variant="outline" iconRight={<ArrowRight className="size-4" />}>
            Capture a skill
          </ButtonLink>
        }
      />

      {loading ? (
        <div className="space-y-12" aria-busy="true">
          <Skeleton className="h-24" />
          <Skeleton className="h-56" />
          <Skeleton className="h-72" />
        </div>
      ) : progress.error || skills.error ? (
        <ErrorState error={progress.error ?? skills.error} onRetry={() => void Promise.all([progress.refetch(), skills.refetch()])} />
      ) : (
        <div className="flex flex-col gap-16">
          <section className="grid grid-cols-2 gap-x-8 gap-y-8 border-y border-line py-7 md:grid-cols-3 xl:grid-cols-6" data-testid="team-stats">
            <Stat label="Skills captured" value={all.length} hint={`${ready.length} ready · ${verified} verified`} />
            <Stat label="Trainees" value={trainees.length} hint={`${new Set(rows.map((r) => r.trainee.id)).size} active`} />
            <Stat label="Lessons started" value={rows.length} />
            <Stat label="Certificates" value={certified} tone={certified ? 'ok' : 'neutral'} />
            <Stat label="Average best match" value={avgBest === null ? '–' : Math.round(avgBest * 100)} unit={avgBest === null ? undefined : '/ 100'} />
            <Stat label="Robot-ready" value={robotReady} unit={`/ ${ready.length}`} tone={robotReady ? 'ok' : 'neutral'} hint={`${trained} trained · target ${ROBOT_TARGET * 100}% in sim`} />
          </section>

          <div className="grid grid-cols-1 items-start gap-x-12 gap-y-16 xl:grid-cols-[minmax(0,1fr)_320px]">
            <section className="min-w-0" aria-labelledby="team-progress-title" data-testid="team-progress">
              <SectionHead id="team-progress-title" title="Trainee progress" caption="Per trainee and skill: steps practised, best match, quiz and certificate." />
              {ready.length === 0 ? (
                <EmptyState className="border-y border-line" icon={<Users className="size-5" />} title="No lessons yet">
                  Trainee progress appears here once a skill is ready to teach.
                </EmptyState>
              ) : trainees.length === 0 ? (
                <EmptyState className="border-y border-line" icon={<Users className="size-5" />} title="No trainees yet" />
              ) : (
                <ProgressMatrix trainees={trainees} skills={ready} rows={rows} />
              )}
            </section>
            <section className="min-w-0" aria-labelledby="team-activity-title">
              <SectionHead
                id="team-activity-title"
                title="Recent activity"
                caption={
                  <span className="inline-flex items-center gap-1.5">
                    <span className="size-1.5 rounded-full bg-ok" aria-hidden /> Live, refreshed every few seconds
                  </span>
                }
              />
              <Activity rows={rows} />
            </section>
          </div>

          <section aria-labelledby="team-skills-title" data-testid="team-skills">
            <SectionHead id="team-skills-title" title="Skills captured" caption={`${all.length} skills · provenance, trainees and robot readiness`} />
            {all.length === 0 ? (
              <EmptyState
                className="border-y border-line"
                title="Nothing captured yet"
                action={
                  <ButtonLink to="/studio" size="sm" variant="primary">
                    Open Studio
                  </ButtonLink>
                }
              >
                Record an expert in Studio, or process a sample, to start the library.
              </EmptyState>
            ) : (
              <SkillsTable skills={all} rows={rows} robot={robot} />
            )}
          </section>
        </div>
      )}
    </Page>
  )
}
