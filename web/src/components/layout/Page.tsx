import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { ChevronRight } from 'lucide-react'
import { cn } from '@/lib/cn'

/** Standard app page container (everything except the landing page). */
export function Page({ children, className, wide, testId }: { children: ReactNode; className?: string; wide?: boolean; testId?: string }) {
  return (
    <main id="main" data-testid={testId} className={cn('mx-auto w-full max-w-[1440px] px-5 pt-10 pb-28 lg:px-10', wide && 'wide', className)}>
      {children}
    </main>
  )
}

export interface Crumb {
  label: string
  to?: string
}

export function PageHeader({
  title,
  eyebrow,
  description,
  actions,
  crumbs,
  meta,
  className,
}: {
  title: ReactNode
  eyebrow?: ReactNode
  description?: ReactNode
  actions?: ReactNode
  crumbs?: Crumb[]
  meta?: ReactNode
  className?: string
}) {
  return (
    <div className={cn('mb-10 flex flex-col gap-5 lg:flex-row lg:items-end lg:justify-between', className)}>
      <div className="min-w-0">
        {crumbs && (
          <nav aria-label="Breadcrumb" className="mb-4 flex items-center gap-1 text-xs text-fg-subtle">
            {crumbs.map((c, i) => (
              <span key={i} className="flex items-center gap-1">
                {i > 0 && <ChevronRight className="size-3 text-fg-faint" />}
                {c.to ? (
                  <Link to={c.to} className="hover:text-fg">
                    {c.label}
                  </Link>
                ) : (
                  <span className="text-fg-muted">{c.label}</span>
                )}
              </span>
            ))}
          </nav>
        )}
        {eyebrow && <div className="eyebrow mb-3">{eyebrow}</div>}
        <h1 className="text-[34px] leading-[1.05] font-medium tracking-[-0.04em] text-fg lg:text-[44px]">{title}</h1>
        {description && <p className="mt-3 max-w-2xl text-[15px] leading-relaxed text-fg-muted">{description}</p>}
        {meta && <div className="mt-4 flex flex-wrap items-center gap-2">{meta}</div>}
      </div>
      {actions && <div className="flex shrink-0 flex-wrap items-center gap-2">{actions}</div>}
    </div>
  )
}
