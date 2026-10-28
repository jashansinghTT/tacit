import { useEffect, useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { motion, useReducedMotion } from 'framer-motion'
import { ArrowUpRight, Check, Eye, FileText } from 'lucide-react'
import { cn } from '@/lib/cn'
import { ScoreRing, Sparkline } from '@/components/ui'
import { useFeatured } from '@/lib/featured'

function Tile({ className, eyebrow, title, body, to, children }: { className?: string; eyebrow: string; title: string; body: string; to: string; children: ReactNode }) {
  return (
    <Link to={to} className={cn('group relative flex flex-col bg-ink-900 p-7 transition-colors outline-none hover:bg-ink-850 focus-visible:bg-ink-850 focus-visible:shadow-[inset_0_0_0_1px_var(--color-line-bright)] lg:p-9', className)}>
      <div className="flex items-start justify-between gap-4">
        <div className="eyebrow">{eyebrow}</div>
        <ArrowUpRight className="size-4 shrink-0 text-fg-faint opacity-0 transition-all group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-fg group-hover:opacity-100 group-focus-visible:opacity-100" />
      </div>
      <h3 className="mt-4 text-xl font-medium tracking-[-0.025em] text-fg">{title}</h3>
      <p className="mt-2 max-w-sm text-[14px] leading-relaxed text-fg-subtle">{body}</p>
      <div className="mt-8 min-h-0 flex-1">{children}</div>
    </Link>
  )
}

function LessonMini() {
  const steps = ['Read the work order', 'Pick a bracket from the blue bin', 'Seat the bracket in slot A', 'Pick two M6 bolts', 'Drop the bolts into slot B', 'Check the kit and push it out']
  return (
    <div className="flex h-full items-end gap-8">
      <ol className="flex-1 divide-y divide-line border-y border-line">
        {steps.map((s, i) => (
          <li key={s} className={cn('flex items-center gap-3 py-3.5 text-[14px]', i === 2 ? 'text-fg' : i < 2 ? 'text-fg-subtle' : 'text-fg-faint')}>
            <span className={cn('telemetry grid size-5 shrink-0 place-items-center rounded-full text-[10px]', i < 2 ? 'text-ok' : i === 2 ? 'bg-ion text-ion-ink' : 'text-fg-faint')}>
              {i < 2 ? <Check className="size-3" strokeWidth={2.5} /> : i + 1}
            </span>
            <span className="truncate">{s}</span>
          </li>
        ))}
      </ol>
      <div className="hidden w-40 shrink-0 flex-col items-center gap-4 sm:flex">
        <ScoreRing value={0.86} size={112} stroke={4} tone="ion" sub="match" />
        <p className="text-center font-serif text-[15px] leading-snug text-fg-muted italic">&ldquo;Press the centre once; it should not rock.&rdquo;</p>
      </div>
    </div>
  )
}

function EarningsMini() {
  const data = [4, 6, 5, 9, 12, 11, 15, 18, 17, 24, 27, 33]
  return (
    <div className="flex h-full items-end justify-between gap-6">
      <div>
        <div className="telemetry text-4xl font-medium tracking-[-0.03em] text-fg">$1,712</div>
        <div className="mt-2 text-xs text-fg-subtle">royalties to Maria · 70% of each licence</div>
      </div>
      <Sparkline data={data} width={200} height={64} tone="ion" fill={false} />
    </div>
  )
}

function TrialsMini() {
  return (
    <div className="flex h-full flex-col justify-end">
      <div className="grid grid-cols-10 gap-1">
        {Array.from({ length: 20 }, (_, i) => (
          <span key={i} className={cn('aspect-square rounded-[2px]', i === 6 || i === 15 ? 'bg-fault/60' : 'bg-fg/25')} />
        ))}
      </div>
      <div className="telemetry mt-3 text-xs text-fg-subtle">18 / 20 trials · policy in sim</div>
    </div>
  )
}

function SopMini() {
  return (
    <div className="flex h-full flex-col justify-end space-y-2.5">
      <div className="flex items-center gap-2 text-[13px] text-fg">
        <FileText className="size-3.5 text-fg-subtle" /> Kit an M6 bracket set
      </div>
      {[92, 78, 85, 60].map((w, i) => (
        <div key={i} className="flex items-center gap-2.5">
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
    <div className="flex h-full flex-col justify-end">
      <div className="flex items-center justify-between gap-3 text-xs">
        <span className="flex items-center gap-1.5 text-fg-muted">
          <Eye className="size-3.5 text-data-gaze" /> Looked at the gauge
        </span>
        <span className="flex items-center gap-1 text-ok">
          <Check className="size-3.5" /> before opening the valve
        </span>
      </div>
      <div className="relative mt-4 h-6 border-y border-line">
        <div className="absolute inset-y-1.5 left-[18%] w-[22%] rounded-[2px] bg-data-gaze/40" />
        <div className="absolute inset-y-1.5 left-[46%] w-[30%] rounded-[2px] bg-fg/25" />
        <motion.div
          className="absolute -inset-y-1 w-px bg-fg"
          initial={reduce ? false : { left: '8%' }}
          whileInView={{ left: '62%' }}
          viewport={{ once: true }}
          transition={{ duration: 2.4, ease: [0.16, 1, 0.3, 1] }}
          style={{ left: '62%' }}
        />
      </div>
      <div className="telemetry mt-2 flex justify-between text-[10px] text-fg-faint">
        <span>gaze: gauge</span>
        <span>hand: valve</span>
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
    <div className="flex h-full flex-col justify-end">
      <div className="flex gap-3">
        {LANGS.map(([l], k) => (
          <span key={l} className={cn('telemetry text-[11px] transition-colors', k === i ? 'text-fg' : 'text-fg-faint')}>
            {l}
          </span>
        ))}
      </div>
      <motion.p key={i} initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.5 }} className="mt-3 min-h-10 text-[14px] text-fg">
        &ldquo;{LANGS[i][1]}&rdquo;
      </motion.p>
    </div>
  )
}

export function UseCases() {
  const { links } = useFeatured()
  return (
    <section className="relative border-t border-line" id="use-cases" data-testid="landing-usecases">
      <div className="mx-auto max-w-[1440px] px-6 py-28 lg:px-10 lg:py-40">
        <div className="eyebrow">Use cases</div>
        <h2 className="mt-6 max-w-4xl text-[clamp(2.5rem,5.2vw,4.75rem)] leading-[1] font-medium tracking-[-0.045em] text-fg">Know-how that used to walk out the door.</h2>
        <div className="mt-20 grid auto-rows-[minmax(260px,auto)] gap-px overflow-hidden rounded-xl bg-line shadow-[0_0_0_1px_var(--color-line)] md:grid-cols-2 xl:grid-cols-4">
          <Tile className="md:col-span-2 xl:row-span-2" eyebrow="Onboarding and training" title="New hires learn from the best person on the line" body="A lesson per skill: the expert's steps and reasons, a 3D twin, narration and live practice feedback." to="/learn">
            <LessonMini />
          </Tile>
          <Tile className="md:col-span-2" eyebrow="Selling skill data" title="Verified skills, licensed to robot makers" body="Consented motion, gaze and text, with a certificate. The expert earns on every licence." to="/exchange">
            <EarningsMini />
          </Tile>
          <Tile eyebrow="Robot teaching" title="Trains a policy in sim" body="Randomised demos, behaviour cloning, GR00T baseline." to={links.robot}>
            <TrialsMini />
          </Tile>
          <Tile eyebrow="Work instructions" title="SOPs write themselves" body="Illustrated standard work from every capture." to={links.sop}>
            <SopMini />
          </Tile>
          <Tile className="md:col-span-2" eyebrow="Quality and safety" title="Did they check before they acted?" body="Compare any run with the expert's. Gaze shows whether the gauge was read before the valve opened." to={links.skill}>
            <GazeMini />
          </Tile>
          <Tile eyebrow="Multilingual" title="Taught in their language" body="The tutor narrates and answers in the trainee's language." to={links.learn}>
            <LangMini />
          </Tile>
          <Tile eyebrow="Retirement capture" title="Before they leave" body="Record a retiring expert's skills while they are still here." to="/studio">
            <div className="flex h-full flex-col justify-end gap-4">
              <p className="font-serif text-[16px] leading-snug text-fg-muted italic">
                &ldquo;Twenty-two years of small tricks, captured in an afternoon at the bench where they were learned.&rdquo;
              </p>
              <div className="flex items-center gap-3">
                <span className="grid size-8 place-items-center rounded-full bg-ink-700 text-[10px] font-semibold text-fg shadow-[inset_0_0_0_1px_var(--color-line-strong)]">MC</span>
                <div className="text-xs">
                  <div className="font-medium text-fg">Maria Chen</div>
                  <div className="telemetry text-fg-subtle">22 yrs · 6 skills captured</div>
                </div>
              </div>
            </div>
          </Tile>
        </div>
        <p className="mt-5 text-xs text-fg-faint">Tiles are illustrations; the numbers in the box section above are live.</p>
      </div>
    </section>
  )
}
