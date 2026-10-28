import { useEffect, useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { motion, useReducedMotion } from 'framer-motion'
import { ArrowUpRight, Check, FileText } from 'lucide-react'
import { cn } from '@/lib/cn'
import { Sparkline } from '@/components/ui'
import { useFeatured } from '@/lib/featured'

/** One use case: a number, a small monochrome illustration, then three lines of text. */
function Card({ n, eyebrow, title, body, to, children }: { n: string; eyebrow: string; title: string; body: string; to: string; children: ReactNode }) {
  return (
    <Link
      to={to}
      className="group flex flex-col rounded-2xl p-8 shadow-[inset_0_0_0_1px_var(--color-line)] transition-[background-color,box-shadow] duration-300 outline-none hover:bg-white/[0.015] hover:shadow-[inset_0_0_0_1px_var(--color-line-bright)] focus-visible:shadow-[inset_0_0_0_1px_var(--color-line-bright)] lg:p-10"
    >
      <div className="flex items-center justify-between">
        <span className="telemetry text-[11px] text-fg-faint">{n}</span>
        <ArrowUpRight className="size-4 text-fg-faint transition-all duration-300 group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-fg" />
      </div>
      <div className="mt-10 flex h-36 flex-col justify-end">{children}</div>
      <div className="mt-12 border-t border-line pt-8">
        <div className="eyebrow">{eyebrow}</div>
        <h3 className="mt-3 text-[22px] leading-snug font-medium tracking-[-0.025em] text-fg">{title}</h3>
        <p className="mt-3 text-[14px] leading-relaxed text-fg-subtle">{body}</p>
      </div>
    </Link>
  )
}

function LessonMini() {
  const steps = ['Read the work order', 'Pick a bracket', 'Seat it in slot A', 'Pick two M6 bolts']
  return (
    <ol className="space-y-3">
      {steps.map((s, i) => (
        <li key={s} className={cn('flex items-center gap-3 text-[14px]', i === 2 ? 'text-fg' : i < 2 ? 'text-fg-subtle' : 'text-fg-faint')}>
          <span className={cn('grid size-4 shrink-0 place-items-center rounded-full', i === 2 ? 'bg-fg' : 'shadow-[inset_0_0_0_1px_var(--color-line-bright)]')}>
            {i < 2 && <Check className="size-2.5 text-fg-muted" strokeWidth={3} />}
          </span>
          {s}
        </li>
      ))}
    </ol>
  )
}

function TrialsMini() {
  return (
    <div>
      <div className="grid grid-cols-10 gap-1.5">
        {Array.from({ length: 20 }, (_, i) => (
          <span key={i} className={cn('aspect-square rounded-[2px]', i === 6 || i === 15 ? 'shadow-[inset_0_0_0_1px_var(--color-line-bright)]' : 'bg-fg/25')} />
        ))}
      </div>
      <div className="telemetry mt-4 text-[11px] text-fg-subtle">18 / 20 trials · simulation</div>
    </div>
  )
}

function EarningsMini() {
  const data = [4, 6, 5, 9, 12, 11, 15, 18, 17, 24, 27, 33]
  return (
    <div className="flex items-end justify-between gap-6">
      <div>
        <div className="telemetry text-4xl tracking-[-0.03em] text-fg">$1,712</div>
        <div className="mt-2 text-xs text-fg-subtle">to the expert, 70% of each licence</div>
      </div>
      <Sparkline data={data} width={120} height={48} tone="ion" fill={false} />
    </div>
  )
}

function SopMini() {
  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2 text-[14px] text-fg">
        <FileText className="size-3.5 text-fg-subtle" /> Kit an M6 bracket set
      </div>
      {[88, 72, 80, 56].map((w, i) => (
        <div key={i} className="flex items-center gap-3">
          <span className="telemetry w-3 text-[10px] text-fg-faint">{i + 1}</span>
          <span className="h-px bg-fg/25" style={{ width: `${w}%` }} />
        </div>
      ))}
    </div>
  )
}

function GazeMini() {
  const reduce = useReducedMotion()
  return (
    <div>
      <div className="relative h-8 border-y border-line">
        <div className="absolute inset-y-2 left-[10%] w-[26%] rounded-[2px] shadow-[inset_0_0_0_1px_var(--color-line-bright)]" />
        <div className="absolute inset-y-2 left-[46%] w-[34%] rounded-[2px] bg-fg/25" />
        <motion.div
          className="absolute -inset-y-1.5 w-px bg-fg"
          initial={reduce ? false : { left: '4%' }}
          whileInView={{ left: '62%' }}
          viewport={{ once: true }}
          transition={{ duration: 2.4, ease: [0.16, 1, 0.3, 1] }}
          style={{ left: '62%' }}
        />
      </div>
      <div className="telemetry mt-4 flex justify-between text-[11px] text-fg-subtle">
        <span>looked at the gauge</span>
        <span>then opened the valve</span>
      </div>
    </div>
  )
}

const LANGS = [
  ['EN', 'Press the centre once; it should not rock.'],
  ['ES', 'Presiona el centro una vez; no debe moverse.'],
  ['PT', 'Pressione o centro uma vez; não deve balançar.'],
  ['DE', 'Einmal mittig drücken; es darf nicht wackeln.'],
  ['HI', 'बीच में एक बार दबाएँ; यह हिलना नहीं चाहिए।'],
]

function LangMini() {
  const reduce = useReducedMotion()
  const [i, setI] = useState(0)
  useEffect(() => {
    if (reduce) return
    const t = setInterval(() => setI((x) => (x + 1) % LANGS.length), 2800)
    return () => clearInterval(t)
  }, [reduce])
  return (
    <div>
      <motion.p key={i} initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.5 }} className="min-h-14 font-serif text-[19px] leading-snug text-fg italic">
        &ldquo;{LANGS[i][1]}&rdquo;
      </motion.p>
      <div className="mt-4 flex gap-4">
        {LANGS.map(([l], k) => (
          <span key={l} className={cn('telemetry text-[11px] transition-colors', k === i ? 'text-fg' : 'text-fg-faint')}>
            {l}
          </span>
        ))}
      </div>
    </div>
  )
}

export function UseCases() {
  const { links } = useFeatured()
  return (
    <section className="relative border-t border-line" id="use-cases" data-testid="landing-usecases">
      <div className="mx-auto max-w-[1440px] px-6 py-28 lg:px-10 lg:py-40">
        <div className="grid gap-8 lg:grid-cols-[1.4fr_1fr] lg:items-end">
          <div>
            <div className="eyebrow">Use cases</div>
            <h2 className="mt-6 max-w-4xl text-[clamp(2.5rem,5.2vw,4.75rem)] leading-[1] font-medium tracking-[-0.045em] text-fg">
              Know-how that used to <span className="font-serif font-normal text-fg-muted italic">walk out the door.</span>
            </h2>
          </div>
          <p className="max-w-md text-[17px] leading-relaxed text-fg-muted lg:justify-self-end">
            Record a retiring expert while they are still here. One recording then serves six purposes.
          </p>
        </div>
        <div className="mt-20 grid gap-6 md:grid-cols-2 xl:grid-cols-3">
          <Card n="01" eyebrow="Onboarding" title="New hires learn from the best person on the line" body="A lesson per skill: the expert's steps and reasons, a 3D twin, narration and live practice feedback." to="/learn">
            <LessonMini />
          </Card>
          <Card n="02" eyebrow="Robot teaching" title="A policy trained in simulation" body="Randomised demos and behaviour cloning, with GR00T as the baseline." to={links.robot}>
            <TrialsMini />
          </Card>
          <Card n="03" eyebrow="Skill data" title="Verified skills, licensed to robot makers" body="Consented motion, gaze and text with a certificate. The expert earns on every licence." to="/exchange">
            <EarningsMini />
          </Card>
          <Card n="04" eyebrow="Work instructions" title="Standard work writes itself" body="An illustrated SOP from every capture, kept in step with the lesson." to={links.sop}>
            <SopMini />
          </Card>
          <Card n="05" eyebrow="Quality and safety" title="Did they check before they acted?" body="Compare any run with the expert's. Gaze shows whether the gauge was read before the valve opened." to={links.skill}>
            <GazeMini />
          </Card>
          <Card n="06" eyebrow="Multilingual" title="Taught in their own language" body="The lesson is narrated, and the tutor answers, in the trainee's language." to={links.learn}>
            <LangMini />
          </Card>
        </div>
        <p className="mt-8 text-xs text-fg-faint">The cards are illustrations. The live numbers are in the box section above.</p>
      </div>
    </section>
  )
}
