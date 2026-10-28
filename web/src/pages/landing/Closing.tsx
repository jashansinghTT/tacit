import { Link } from 'react-router-dom'
import { ArrowRight } from 'lucide-react'
import { useListings } from '@/lib/api/queries'
import { ButtonLink, Skeleton } from '@/components/ui'
import { ListingCard } from '@/components/exchange/ListingCard'
import { Logo } from '@/components/layout/Logo'
import { AsciiArt } from '@/components/ui/robot-human'

export function ExchangePreview() {
  const listings = useListings({ verified: true })
  const items = (listings.data ?? []).slice(0, 3)
  return (
    <section className="relative border-t border-line" data-testid="landing-exchange">
      <div className="mx-auto max-w-[1440px] px-6 py-28 lg:px-10 lg:py-40">
        <div className="flex flex-col gap-8 md:flex-row md:items-end md:justify-between">
          <div className="max-w-3xl">
            <div className="eyebrow">Skill Exchange</div>
            <h2 className="mt-6 text-[clamp(2.5rem,5.2vw,4.75rem)] leading-[1] font-medium tracking-[-0.045em] text-fg">Skills robot makers can license today.</h2>
            <p className="mt-8 max-w-xl text-[17px] leading-relaxed text-fg-muted">Every listing is verified and consented. Licensing is a demo: no payment is taken.</p>
          </div>
          <ButtonLink to="/exchange" variant="outline" pill iconRight={<ArrowRight className="size-4" />} className="shrink-0">
            Explore the Skill Exchange
          </ButtonLink>
        </div>
        <div className="mt-20 grid gap-6 md:grid-cols-3">
          {listings.isLoading
            ? Array.from({ length: 3 }, (_, i) => <Skeleton key={i} className="h-80 rounded-xl" />)
            : items.map((l) => <ListingCard key={l.id} l={l} />)}
        </div>
        {listings.isError && <p className="mt-4 text-sm text-fg-subtle">Listings appear here when the box is reachable.</p>}
      </div>
    </section>
  )
}

export function Cta() {
  return (
    <section className="relative overflow-hidden border-t border-line" data-testid="landing-cta">
      <div
        className="pointer-events-none absolute top-1/2 left-1/2 w-[max(1280px,118%)] -translate-x-1/2 -translate-y-1/2 opacity-70 [mask-composite:intersect] [mask-image:radial-gradient(ellipse_62%_80%_at_50%_50%,transparent_26%,#000_52%,#000_64%,transparent_100%),linear-gradient(to_bottom,transparent,#000_28%,#000_72%,transparent)] [-webkit-mask-composite:source-in]"
        aria-hidden
      >
        <AsciiArt className="aspect-[960/246] mix-blend-screen" />
      </div>
      <div className="relative mx-auto flex max-w-[1440px] flex-col items-center px-6 py-40 text-center lg:px-10 lg:py-56">
        <h2 className="max-w-[15ch] text-[clamp(2.75rem,6vw,5.5rem)] leading-[0.98] font-medium tracking-[-0.045em] text-fg">
          Every expert retires. Their hands <span className="font-serif font-normal tracking-[-0.02em] text-fg-muted italic">do not have to.</span>
        </h2>
        <p className="mt-8 max-w-md text-[17px] leading-relaxed text-fg-muted">
          Record a skill in an afternoon. Train people the next morning. Teach a robot by the end of the week.
        </p>
        <div className="mt-12 flex flex-col gap-3 sm:flex-row">
          <ButtonLink to="/studio" variant="primary" size="lg" pill iconRight={<ArrowRight className="size-4" />}>
            Capture a skill
          </ButtonLink>
          <ButtonLink to="/exchange" variant="ghost" size="lg" pill>
            Explore the Skill Exchange
          </ButtonLink>
        </div>
        <div className="telemetry mt-16 text-[11px] tracking-[0.18em] text-fg-faint uppercase">One box · inside the plant · raw video never leaves</div>
      </div>
    </section>
  )
}

const FOOT = [
  { title: 'Product', links: [['Studio', '/studio'], ['Skills', '/skills'], ['Learn', '/learn'], ['Robot Lab', '/robot'], ['Skill Exchange', '/exchange'], ['Box', '/box']] },
  { title: 'For', links: [['Experts', '/studio'], ['Trainees', '/learn'], ['Plant managers', '/team'], ['Robot makers', '/exchange']] },
  { title: 'Your space', links: [['Library', '/library'], ['Earnings', '/earnings'], ['Guided demo', '/?tour=1']] },
]

export function Footer() {
  return (
    <footer className="relative border-t border-line px-6 pt-20 pb-12 lg:px-10" data-testid="landing-footer">
      <div className="mx-auto grid max-w-[1440px] gap-10 md:grid-cols-[1.4fr_repeat(3,1fr)]">
        <div>
          <Logo />
          <p className="mt-5 max-w-xs text-[13px] leading-relaxed text-fg-subtle">Teach a robot by showing it. Runs on one box inside the plant; raw video never leaves it.</p>
        </div>
        {FOOT.map((c) => (
          <div key={c.title}>
            <div className="eyebrow">{c.title}</div>
            <ul className="mt-4 space-y-2.5">
              {c.links.map(([label, to]) => (
                <li key={label}>
                  <Link to={to} className="text-[13px] text-fg-muted hover:text-fg">
                    {label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      <div className="mx-auto mt-20 flex max-w-[1440px] flex-col gap-2 border-t border-line pt-6 text-xs text-fg-faint sm:flex-row sm:justify-between">
        <span>© 2026 Tacit. A demo on Tenstorrent Blackhole.</span>
        <span>No payments are taken anywhere in this demo.</span>
      </div>
      <p className="mx-auto mt-3 max-w-[1440px] text-xs text-fg-faint" data-testid="footer-disclaimer">
        Demo personas are fictional. Sample videos are stock footage from Pexels and Pixabay, credited where they play.
      </p>
    </footer>
  )
}
