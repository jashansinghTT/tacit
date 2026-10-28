import type { HTMLAttributes, ReactNode } from 'react'
import { cn } from '@/lib/cn'
import type { Tone } from '@/components/ui'

interface SectionProps extends Omit<HTMLAttributes<HTMLElement>, 'title'> {
  title: ReactNode
  meta?: ReactNode
  actions?: ReactNode
  as?: 'section' | 'div' | 'aside'
}

/** A titled block without a box: a quiet header row over its content. */
export function Section({ title, meta, actions, as: Tag = 'section', className, children, ...rest }: SectionProps) {
  return (
    <Tag className={cn('min-w-0', className)} {...rest}>
      <header className="mb-5 flex min-h-8 flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <div className="flex min-w-0 items-baseline gap-3">
          <h2 className="shrink-0 text-[15px] font-medium tracking-[-0.01em] text-fg">{title}</h2>
          {meta && <span className="truncate text-xs text-fg-subtle">{meta}</span>}
        </div>
        {actions && <div className="flex shrink-0 flex-wrap items-center gap-1.5">{actions}</div>}
      </header>
      {children}
    </Tag>
  )
}

const BAR: Record<Tone, string> = { neutral: 'bg-fg-faint', ion: 'bg-ion', ok: 'bg-ok', warn: 'bg-warn', fault: 'bg-fault', violet: 'bg-data-right' }

export function scoreTone(v: number | null | undefined): Tone {
  return v == null ? 'neutral' : v >= 0.8 ? 'ok' : v >= 0.6 ? 'warn' : 'fault'
}

/** A score as a large figure over a thin bar whose colour carries the verdict. */
export function ScoreFigure({ value, label, tone, size = 'lg', className }: { value: number | null; label: string; tone?: Tone; size?: 'md' | 'lg'; className?: string }) {
  const v = value === null ? 0 : Math.max(0, Math.min(1, value))
  const t = tone ?? scoreTone(value)
  return (
    <div className={cn('shrink-0', size === 'lg' ? 'w-32' : 'w-20', className)} role="img" aria-label={`${label} ${Math.round(v * 100)}%`}>
      <div className={cn('telemetry leading-none font-medium tracking-[-0.05em] text-fg', size === 'lg' ? 'text-[64px]' : 'text-[36px]')}>
        {value === null ? '–' : Math.round(v * 100)}
        {value !== null && <span className={cn('ml-0.5 font-normal tracking-normal text-fg-subtle', size === 'lg' ? 'text-xl' : 'text-sm')}>%</span>}
      </div>
      <div className="mt-3 h-px w-full bg-line-strong">
        <div className={cn('h-px', BAR[t])} style={{ width: `${v * 100}%` }} />
      </div>
      <div className="eyebrow mt-2">{label}</div>
    </div>
  )
}

/** The pressed/unpressed look for small overlay-layer toggles. */
export function toggleClass(on: boolean) {
  return cn(
    'inline-flex h-7 items-center gap-1.5 rounded-md px-2 text-[11px] font-medium transition-colors',
    on ? 'bg-white/[0.06] text-fg' : 'text-fg-faint hover:text-fg-muted',
  )
}
