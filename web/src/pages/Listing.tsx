import { useState, type ReactNode } from 'react'
import { useParams } from 'react-router-dom'
import { Bot, Box, Clock, Cpu, Eye, Hand, Layers, Quote, ShieldCheck, Store, TriangleAlert } from 'lucide-react'
import type { LicenseType } from '@/lib/api'
import type { ExListingDetail } from '@/lib/api/exchange'
import { useUsers } from '@/lib/api/queries'
import { fmtDate, fmtDuration, fmtInt, fmtMoney, fmtMs } from '@/lib/format'
import { cn } from '@/lib/cn'
import { Page, PageHeader } from '@/components/layout/Page'
import { Avatar, Badge, ButtonLink, ChipTag, EmptyState, ErrorState, Panel, Skeleton, VerifiedBadge } from '@/components/ui'
import { ExchangeNav } from '@/features/exchange/ExchangeNav'
import { useExListing } from '@/features/exchange/hooks'
import { LICENSES, robotLabel, royaltySplit, termsFor, verificationScore } from '@/features/exchange/meta'
import { MotionPreview } from '@/features/exchange/MotionPreview'
import { ConsentRecord, PackContents, VerificationCertificate } from '@/features/exchange/Provenance'
import { CheckoutDialog, LICENSE_ORDER, LicensePanel } from '@/features/exchange/Checkout'

/** A page section heading: eyebrow, title and an optional note on the right. */
function SectionHead({ eyebrow, title, aside }: { eyebrow: string; title: string; aside?: ReactNode }) {
  return (
    <header className="mb-6 flex flex-wrap items-end justify-between gap-3">
      <div>
        <div className="eyebrow">{eyebrow}</div>
        <h2 className="mt-2 text-xl font-medium tracking-[-0.02em] text-fg">{title}</h2>
      </div>
      {aside}
    </header>
  )
}

function Steps({ l }: { l: ExListingDetail }) {
  const steps = l.skill.steps ?? []
  const first = l.expert.name.split(' ')[0]
  const own = steps.filter((s) => s.why_source === 'expert').length
  return (
    <section data-testid="listing-steps">
      <SectionHead
        eyebrow="What the expert knows"
        title={`${steps.length} steps, each with the reason behind it`}
        aside={
          <span className="telemetry text-[11px] text-fg-subtle" title="Reasons the expert gave in their own words">
            {own}/{steps.length} in {first}’s words
          </span>
        }
      />
      <ol className="divide-y divide-line border-y border-line">
        {steps.map((s) => (
          <li key={s.id} className="grid grid-cols-[2.5rem_1fr] gap-3 py-6">
            <span className="telemetry pt-0.5 text-xs text-fg-faint">{String(s.index).padStart(2, '0')}</span>
            <div className="min-w-0">
              <div className="flex flex-wrap items-baseline justify-between gap-x-3">
                <h3 className="text-[15px] font-medium text-fg">{s.title}</h3>
                <span className="telemetry text-[11px] text-fg-faint">
                  {s.t_start.toFixed(1)}–{s.t_end.toFixed(1)} s
                </span>
              </div>
              <p className="mt-1 text-[13px] leading-relaxed text-fg-muted">{s.instruction}</p>
              {s.why && (
                <blockquote className={cn('mt-4 flex gap-2.5 border-l pl-4 text-[13px] leading-relaxed', s.why_source === 'expert' ? 'border-fg text-fg' : 'border-line-bright text-fg-muted')}>
                  <Quote className="mt-0.5 size-3.5 shrink-0 text-fg-faint" aria-hidden />
                  <span>
                    {s.why}
                    <span className="mt-1 block text-[11px] text-fg-subtle">{s.why_source === 'expert' ? `${l.expert.name}, in their own words` : 'Inferred from the recording; not yet confirmed by the expert'}</span>
                  </span>
                </blockquote>
              )}
              <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-fg-subtle">
                {s.hand && (
                  <span className="flex items-center gap-1.5">
                    <Hand className="size-3 text-fg-faint" /> {s.hand} hand
                  </span>
                )}
                {s.gaze_target && s.gaze_target !== 'person' && (
                  <span className="flex items-center gap-1.5">
                    <Eye className="size-3 text-fg-faint" /> looks at {s.gaze_target}
                  </span>
                )}
                {s.objects?.length > 0 && (
                  <span className="flex items-center gap-1.5">
                    <Box className="size-3 text-fg-faint" /> {s.objects.join(', ')}
                  </span>
                )}
              </div>
            </div>
          </li>
        ))}
      </ol>
    </section>
  )
}

function TermsTable({ l }: { l: ExListingDetail }) {
  return (
    <section data-testid="license-terms-table">
      <SectionHead eyebrow="Terms" title="License types" />
      <ul className="divide-y divide-line border-y border-line">
        {LICENSE_ORDER.map((t) => {
          const m = LICENSES[t]
          const r = royaltySplit(l.price[t], l.royalty_split)
          return (
            <li key={t} className="py-5">
              <div className="flex items-center justify-between gap-3">
                <span className="flex items-center gap-2 text-[13px] font-medium text-fg">
                  <m.icon className="size-3.5 text-fg-faint" aria-hidden /> {m.label}
                </span>
                <span className="telemetry text-[15px] font-medium text-fg">{fmtMoney(l.price[t], l.currency)}</span>
              </div>
              <p className="mt-1.5 text-xs leading-relaxed text-fg-subtle">{termsFor(l, t)}</p>
              <div className="mt-2 text-[11px] text-fg-subtle">
                <span className="telemetry text-fg">{fmtMoney(r.expert, l.currency, 2)}</span> to {l.expert.name.split(' ')[0]} ·{' '}
                <span className="telemetry text-fg-muted">{fmtMoney(r.plant, l.currency, 2)}</span> to the plant
              </div>
            </li>
          )
        })}
      </ul>
    </section>
  )
}

function OnTheBox({ l }: { l: ExListingDetail }) {
  const used = l.skill.models_used ?? []
  const program = l.skill.robot?.program ?? []
  return (
    <section data-testid="listing-models">
      <SectionHead eyebrow="Processed on the box" title="The models that made this skill, inside the plant" />
      <ul className="divide-y divide-line border-y border-line">
        {used.map((m, i) => (
          <li key={`${m.model}-${m.backend}-${i}`} className="flex items-center justify-between gap-3 py-2.5 text-[13px]">
            <span className="flex min-w-0 items-center gap-2">
              <span className="truncate text-fg-muted">{m.model}</span>
              <ChipTag chip={m.backend === 'tt' ? m.chip : null} />
            </span>
            {m.p50_ms != null && <span className="telemetry text-xs text-fg-subtle">{fmtMs(m.p50_ms)}</span>}
          </li>
        ))}
        {used.length === 0 && <li className="py-2.5 text-xs text-fg-subtle">No model record on this skill.</li>}
      </ul>
      {program.length > 0 && (
        <div className="mt-8">
          <div className="eyebrow mb-3 flex items-center gap-1.5">
            <Bot className="size-3" /> Robot program
          </div>
          <ol className="space-y-1.5 text-xs">
            {program.map((a, i) => (
              <li key={i} className="telemetry flex items-baseline gap-3">
                <span className="w-5 shrink-0 text-[11px] text-fg-faint">{String(i + 1).padStart(2, '0')}</span>
                <span>
                  <span className="text-fg">{a.op}</span> <span className="text-fg-subtle">{a.object ?? a.target}</span>
                </span>
              </li>
            ))}
          </ol>
        </div>
      )}
      {l.skill.safety?.length > 0 && (
        <div className="mt-8">
          <div className="eyebrow mb-3 flex items-center gap-1.5">
            <TriangleAlert className="size-3" /> Safety and quality notes
          </div>
          <ul className="space-y-1.5 text-xs leading-relaxed text-fg-muted">
            {l.skill.safety.map((s, i) => (
              <li key={i} className="flex gap-2.5">
                <span className="mt-1.5 size-1 shrink-0 rounded-full bg-warn" />
                {s}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}

function ListingSkeleton() {
  return (
    <div className="grid gap-10 lg:grid-cols-[minmax(0,1fr)_380px]">
      <Skeleton className="aspect-[16/10] rounded-xl" />
      <div className="space-y-3">
        <Skeleton className="h-8 w-3/4" />
        <Skeleton className="h-16" />
        <Skeleton className="h-80 rounded-xl" />
      </div>
    </div>
  )
}

export default function ListingPage() {
  const { listingId } = useParams()
  const q = useExListing(listingId)
  const users = useUsers()
  const [type, setType] = useState<LicenseType>('robot_deploy')
  const [checkout, setCheckout] = useState(false)
  const l = q.data
  const expert = users.data?.find((u) => u.id === l?.expert.id)
  const score = l ? verificationScore(l) : null
  const signed = Boolean(l?.consent?.signed_at || l?.consent?.expert_confirmed)

  return (
    <Page testId="page-listing">
      <ExchangeNav />
      {q.isError ? (
        <Panel>
          {(q.error as { status?: number }).status === 404 ? (
            <EmptyState
              icon={<Store className="size-5" />}
              title="This listing is not on the Exchange"
              action={
                <ButtonLink to="/exchange" variant="secondary" size="sm">
                  Browse the Exchange
                </ButtonLink>
              }
            >
              It may have been licensed exclusively or removed by its expert.
            </EmptyState>
          ) : (
            <ErrorState
              error={q.error}
              title="This listing could not be loaded"
              onRetry={() => q.refetch()}
              action={
                <ButtonLink to="/exchange" variant="secondary" size="sm">
                  Browse the Exchange
                </ButtonLink>
              }
            />
          )}
        </Panel>
      ) : !l ? (
        <ListingSkeleton />
      ) : (
        <>
          <PageHeader
            crumbs={[{ label: 'Skill Exchange', to: '/exchange' }, { label: l.title }]}
            eyebrow={`${l.industry} · ${l.plant}`}
            title={<span data-testid="listing-title">{l.title}</span>}
            description={l.summary}
            meta={
              <>
                <VerifiedBadge status={l.verified ? 'verified' : (l.skill.verification?.status ?? 'pending')} score={score} size="md" />
                {signed && (
                  <Badge size="md" icon={<ShieldCheck className="size-3.5" />}>
                    Consent signed
                  </Badge>
                )}
                <span className="telemetry ml-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-fg-subtle">
                  {l.robot_types.map((r) => (
                    <span key={r} className="flex items-center gap-1.5">
                      <Bot className="size-3.5 text-fg-faint" /> {robotLabel(r)}
                    </span>
                  ))}
                  <span className="flex items-center gap-1.5">
                    <Layers className="size-3.5 text-fg-faint" /> {l.steps_count ?? l.skill.steps.length} steps
                  </span>
                  <span className="flex items-center gap-1.5">
                    <Clock className="size-3.5 text-fg-faint" /> {fmtDuration(l.duration ?? l.skill.source?.duration)}
                  </span>
                  <span data-testid="listing-sold">{l.licenses_sold ? `${fmtInt(l.licenses_sold)} licensed` : 'Not licensed yet'}</span>
                </span>
              </>
            }
          />
          <div className="grid gap-10 lg:grid-cols-[minmax(0,1fr)_380px]">
            <div className="min-w-0">
              <MotionPreview skillId={l.skill_id} steps={l.skill.steps ?? []} duration={l.duration ?? l.skill.source?.duration} />
              <div className="mt-6 flex items-center gap-3">
                <Avatar name={l.expert.name} src={expert?.avatar} size={36} />
                <div className="min-w-0 flex-1">
                  <div className="text-[13px] font-medium text-fg">{l.expert.name}</div>
                  <div className="text-xs text-fg-subtle">
                    {expert?.title ?? 'Expert'} · {l.plant}
                  </div>
                </div>
                <div className="text-right text-[11px] text-fg-subtle">
                  <div>Listed {fmtDate(l.created_at)}</div>
                  <div className="flex items-center justify-end gap-1">
                    <Cpu className="size-3" /> Recorded on a Tacit box
                  </div>
                </div>
              </div>
            </div>
            <div className="lg:sticky lg:top-[calc(var(--header-h)+24px)] lg:self-start">
              <LicensePanel listing={l} type={type} setType={setType} onLicense={() => setCheckout(true)} />
            </div>
          </div>

          <div className="mt-24 grid gap-14 border-t border-line pt-12 lg:grid-cols-3 lg:gap-0 lg:divide-x lg:divide-line">
            <VerificationCertificate v={l.skill.verification} className="lg:pr-7 xl:pr-10" />
            <ConsentRecord consent={l.consent} expertName={l.expert.name} className="lg:px-7 xl:px-10" />
            <PackContents contents={l.contents} skillId={l.skill_id} stepsCount={l.skill.steps.length} className="lg:pl-7 xl:pl-10" />
          </div>

          <div className="mt-24 grid gap-16 lg:grid-cols-[minmax(0,1fr)_380px] lg:gap-10">
            <Steps l={l} />
            <div className="space-y-16">
              <TermsTable l={l} />
              <OnTheBox l={l} />
            </div>
          </div>

          <CheckoutDialog listing={l} open={checkout} onClose={() => setCheckout(false)} type={type} setType={setType} />
        </>
      )}
    </Page>
  )
}
