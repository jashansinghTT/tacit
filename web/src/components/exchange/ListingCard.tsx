import { useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { FileSignature, ShieldCheck, ShieldQuestion } from 'lucide-react'
import type { Listing } from '@/lib/api'
import type { ExListing } from '@/lib/api/exchange'
import { fmtDuration, fmtInt, fmtMoney, fmtScorePct } from '@/lib/format'
import { cn } from '@/lib/cn'
import { Avatar } from '@/components/ui'
import { MotionSignature } from '@/features/exchange/MotionSignature'
import { robotLabel, verificationScore } from '@/features/exchange/meta'
import { useAvatarOf } from '@/features/exchange/hooks'

/** A small label that sits on the black preview: legible over the motion, no fill colour. */
function Tag({ children, className, title }: { children: ReactNode; className?: string; title?: string }) {
  return (
    <span title={title} className={cn('inline-flex h-5 items-center gap-1 rounded-full bg-ink-950/80 px-2 text-[11px] font-medium shadow-[inset_0_0_0_1px_var(--color-line-strong)] backdrop-blur', className)}>
      {children}
    </span>
  )
}

/**
 * A listing on the Skill Exchange. The preview is drawn from the expert's motion (body and hand
 * paths), never from video frames: that is all a buyer ever gets.
 */
export function ListingCard({ l: listing, className }: { l: Listing | ExListing; className?: string }) {
  const l = listing as ExListing
  const [hover, setHover] = useState(false)
  const avatarOf = useAvatarOf()
  const score = verificationScore(l)
  const signed = Boolean(l.consent?.signed_at || l.consent?.expert_confirmed)
  const from = Math.min(...Object.values(l.price ?? { training: 0 }))
  const facts = [l.steps_count != null && `${l.steps_count} steps`, l.duration != null && fmtDuration(l.duration), ...l.robot_types.map(robotLabel)].filter(Boolean)
  return (
    <div
      className={cn('group relative', className)}
      onPointerEnter={() => setHover(true)}
      onPointerLeave={() => setHover(false)}
      onFocus={() => setHover(true)}
      onBlur={() => setHover(false)}
    >
      <Link to={`/exchange/${l.id}`} className="flex h-full flex-col rounded-xl" data-testid={`listing-${l.id}`}>
        <div className="relative aspect-[16/10] overflow-hidden rounded-xl bg-ink-950">
          <MotionSignature skillId={l.skill_id} playing={hover} className="transition-transform duration-700 ease-out group-hover:scale-[1.02]" />
          <span aria-hidden className="pointer-events-none absolute inset-0 rounded-[inherit] shadow-[inset_0_0_0_1px_var(--color-line-strong)] transition-shadow duration-300 group-hover:shadow-[inset_0_0_0_1px_var(--color-line-bright)]" />
          <div className="absolute top-3 left-3 flex flex-wrap gap-1.5">
            {l.verified ? (
              <Tag className="text-ok" title="VGGT verified: a real camera recording">
                <ShieldCheck className="size-3" />
                Verified{score != null && <span className="telemetry opacity-80">{fmtScorePct(score)}</span>}
              </Tag>
            ) : (
              <Tag className="text-fg-subtle">
                <ShieldQuestion className="size-3" />
                Not verified
              </Tag>
            )}
            {signed && (
              <Tag className="text-fg-muted" title="The expert signed what is shared">
                <FileSignature className="size-3" />
                Consent
              </Tag>
            )}
            {l.demo && <Tag className="text-fg-subtle">Seeded example</Tag>}
          </div>
        </div>
        <div className="flex flex-1 flex-col pt-4">
          <div className="truncate text-[11px] text-fg-faint">
            {l.industry} · {l.plant}
          </div>
          <h3 className="mt-1.5 text-base font-medium tracking-[-0.01em] text-fg">{l.title}</h3>
          <p className="mt-1 line-clamp-2 text-[13px] leading-relaxed text-fg-subtle">{l.summary}</p>
          {facts.length > 0 && <div className="telemetry mt-3 text-[11px] text-fg-faint">{facts.join(' · ')}</div>}
          <div className="mt-auto pt-4">
            <div className="flex items-center justify-between gap-3 border-t border-line pt-3">
              <div className="flex items-baseline gap-1.5">
                <span className="text-xs text-fg-subtle">From</span>
                <span className="telemetry text-[15px] font-medium text-fg">{fmtMoney(from, l.currency)}</span>
              </div>
              <div className="flex min-w-0 items-center gap-2 text-xs text-fg-subtle">
                <span className="truncate text-fg-muted">{l.expert.name}</span>
                <span className="telemetry shrink-0 text-[11px] text-fg-faint" data-testid="licenses-sold">
                  {l.licenses_sold ? `${fmtInt(l.licenses_sold)} licensed` : 'New'}
                </span>
                <Avatar name={l.expert.name} src={avatarOf(l.expert.id)} size={22} />
              </div>
            </div>
          </div>
        </div>
      </Link>
    </div>
  )
}
