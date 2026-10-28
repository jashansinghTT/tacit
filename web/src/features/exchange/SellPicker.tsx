import { Link } from 'react-router-dom'
import { ArrowRight, Camera, Store } from 'lucide-react'
import type { SkillSummary } from '@/lib/api'
import { useSkills } from '@/lib/api/queries'
import { useApp, personaOf } from '@/lib/store'
import { fmtDuration } from '@/lib/format'
import { cn } from '@/lib/cn'
import { Badge, ButtonLink, Dialog, EmptyState, Skeleton, VerifiedBadge } from '@/components/ui'

/** Why a skill can or cannot be listed right now. */
export function listability(s: Pick<SkillSummary, 'status' | 'verification_status' | 'listed'>) {
  if (s.listed) return { ok: false, reason: 'Already listed' }
  if (s.status !== 'ready') return { ok: false, reason: s.status === 'processing' ? 'Still processing' : 'Not processed yet' }
  if (s.verification_status !== 'verified')
    return { ok: false, reason: s.verification_status === 'suspect' ? 'Failed the real-camera check' : 'Not verified yet' }
  return { ok: true, reason: 'Ready to list' }
}

/** Picks one of the current expert's skills to list. */
export function SellPicker({ open, onClose }: { open: boolean; onClose: () => void }) {
  const persona = useApp((s) => s.persona)
  const skills = useSkills({ expert_id: persona })
  const list = [...(skills.data ?? [])].sort((a, b) => Number(listability(b).ok) - Number(listability(a).ok))
  const p = personaOf(persona)
  return (
    <Dialog
      open={open}
      onClose={onClose}
      title="List a skill on the Exchange"
      description={`Skills recorded by ${p.name}. Only ready skills that passed the real-camera check can be listed.`}
      size="lg"
      testId="sell-picker"
    >
      {skills.isLoading ? (
        <div className="space-y-2">
          <Skeleton className="h-16" />
          <Skeleton className="h-16" />
        </div>
      ) : list.length === 0 ? (
        <EmptyState
          icon={<Camera className="size-5" />}
          title={p.role === 'expert' ? 'No skills recorded yet' : `${p.name} has no recorded skills`}
          action={
            <ButtonLink to="/studio" variant="primary" size="sm" onClick={onClose}>
              Capture a skill
            </ButtonLink>
          }
        >
          {p.role === 'expert' ? 'Record a task in the Studio first.' : 'Switch to an expert (Maria) in the top bar to list a skill.'}
        </EmptyState>
      ) : (
        <ul className="divide-y divide-line border-y border-line">
          {list.map((s) => {
            const st = listability(s)
            const body = (
              <>
                <Store className="size-4 shrink-0 text-fg-faint" strokeWidth={1.5} aria-hidden />
                <div className="min-w-0 flex-1">
                  <div className="truncate text-sm font-medium text-fg">{s.title}</div>
                  <div className="mt-1.5 flex flex-wrap items-center gap-2 text-[11px] text-fg-subtle">
                    <VerifiedBadge status={s.verification_status} />
                    <span className="telemetry">{s.steps_count} steps</span>
                    <span className="telemetry">{fmtDuration(s.duration)}</span>
                  </div>
                </div>
                <Badge tone={st.ok ? 'ok' : 'neutral'}>{st.reason}</Badge>
                {st.ok && <ArrowRight className="size-4 text-fg-muted" aria-hidden />}
              </>
            )
            return (
              <li key={s.id}>
                {st.ok ? (
                  <Link
                    to={`/exchange/sell/${s.id}`}
                    onClick={onClose}
                    data-testid={`sell-pick-${s.id}`}
                    className="flex items-center gap-4 px-2 py-4 transition-colors hover:bg-white/[0.03]"
                  >
                    {body}
                  </Link>
                ) : (
                  <Link
                    to={s.listed ? `/exchange/sell/${s.id}` : `/skills/${s.id}`}
                    onClick={onClose}
                    className={cn('flex items-center gap-4 px-2 py-4 opacity-60 transition-opacity hover:opacity-100')}
                  >
                    {body}
                  </Link>
                )}
              </li>
            )
          })}
        </ul>
      )}
    </Dialog>
  )
}
