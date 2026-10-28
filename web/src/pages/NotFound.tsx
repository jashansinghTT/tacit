import { Link, useLocation } from 'react-router-dom'
import { ArrowLeft, Compass } from 'lucide-react'
import { Page } from '@/components/layout/Page'
import { ButtonLink } from '@/components/ui'
import { NAV } from '@/components/layout/TopBar'

export default function NotFoundPage() {
  const { pathname } = useLocation()
  return (
    <Page testId="page-notfound">
      <div className="mx-auto flex max-w-2xl flex-col items-center pt-20 text-center lg:pt-28">
        <div className="telemetry flex items-center gap-2 text-xs text-fg-faint">
          <Compass className="size-3.5" strokeWidth={1.5} />
          404 · {pathname}
        </div>
        <h1 className="mt-6 text-4xl leading-[1.05] font-medium tracking-[-0.04em] text-fg lg:text-5xl">Nothing was captured here</h1>
        <p className="mt-4 text-[15px] text-fg-muted">The page you asked for does not exist. These do:</p>
        <nav aria-label="Pages" className="mt-12 flex w-full flex-wrap justify-center gap-x-8 gap-y-3 border-y border-line px-4 py-6">
          {NAV.map((n) => (
            <Link key={n.to} to={n.to} className="text-sm text-fg-muted transition-colors hover:text-fg">
              {n.label}
            </Link>
          ))}
        </nav>
        <ButtonLink to="/" variant="ghost" size="sm" icon={<ArrowLeft className="size-3.5" />} className="mt-10">
          Back to the start
        </ButtonLink>
      </div>
    </Page>
  )
}
