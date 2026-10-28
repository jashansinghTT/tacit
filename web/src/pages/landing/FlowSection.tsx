import { motion, useReducedMotion } from 'framer-motion'
import { cn } from '@/lib/cn'
import { ChipTag } from '@/components/ui'

const NODES = [
  { key: 'watch', label: 'Watch', what: 'Track hands, gaze, parts', models: [['HaMeR', 0], ['Gaze-LLE', 0], ['RF-DETR', 0]] },
  { key: 'check', label: 'Check', what: 'Prove it is a real recording', models: [['VGGT-1B', 0]] },
  { key: 'teach', label: 'Teach', what: 'Lesson, narration, tutor', models: [['gpt-oss-20b', 2], ['S2 Pro', 1], ['Whisper', 1]] },
  { key: 'do', label: 'Do', what: 'Policy in sim, GR00T baseline', models: [['GR00T N1.7', 3], ['MuJoCo', null]] },
  { key: 'earn', label: 'Earn', what: 'License with consent, royalties', models: [['Skill Exchange', null]] },
] as const

const EASE = [0.16, 1, 0.3, 1] as const

/** The five stages as one line: a hairline that draws once, then a column per stage. */
function Pipeline() {
  const reduce = useReducedMotion()
  return (
    <motion.div className="relative" initial={reduce ? false : 'hidden'} whileInView="show" viewport={{ once: true, margin: '-120px' }}>
      <motion.div
        className="absolute inset-x-0 top-0 h-px origin-left bg-line-bright"
        variants={{ hidden: { scaleX: 0 }, show: { scaleX: 1, transition: { duration: 1.6, ease: EASE } } }}
        aria-hidden
      />
      <ol className="grid grid-cols-2 gap-x-8 gap-y-12 sm:grid-cols-3 lg:grid-cols-5">
        {NODES.map((n, i) => (
          <motion.li
            key={n.key}
            className="relative pt-8"
            data-testid={`flow-${n.key}`}
            variants={{ hidden: { opacity: 0, y: 8 }, show: { opacity: 1, y: 0, transition: { duration: 0.7, delay: 0.2 + i * 0.12, ease: EASE } } }}
          >
            <span className={cn('absolute top-0 left-0 size-[7px] -translate-y-[3px] rounded-full', i === 0 ? 'bg-fg' : 'bg-fg-faint')} aria-hidden />
            <div className="telemetry text-[11px] text-fg-faint">{String(i + 1).padStart(2, '0')}</div>
            <div className="mt-3 text-2xl font-medium tracking-[-0.03em] text-fg">{n.label}</div>
            <p className="mt-2 text-[14px] leading-relaxed text-fg-muted">{n.what}</p>
            <ul className="mt-6 space-y-2">
              {n.models.map(([m, chip]) => (
                <li key={m} className="flex items-center gap-2 text-[12px] text-fg-subtle">
                  <span className="telemetry">{m}</span>
                  {chip !== null ? <ChipTag chip={chip} /> : null}
                </li>
              ))}
            </ul>
          </motion.li>
        ))}
      </ol>
    </motion.div>
  )
}

export function FlowSection() {
  return (
    <section className="relative" id="how" data-testid="landing-flow">
      <div className="mx-auto max-w-[1440px] px-6 py-28 lg:px-10 lg:py-40">
        <div className="eyebrow">The pipeline</div>
        <h2 className="mt-6 max-w-4xl text-[clamp(2.5rem,5.2vw,4.75rem)] leading-[1] font-medium tracking-[-0.045em] text-fg">
          <span className="block">One recording.</span>
          <span className="block text-fg-subtle">Five ways it pays off.</span>
        </h2>
        <p className="mt-8 max-w-xl text-[17px] leading-relaxed text-fg-muted">
          The expert works as they always do. Every stage runs on the box in the plant, and every result says which model and chip produced it.
        </p>
        <div className="mt-20">
          <Pipeline />
        </div>
      </div>
    </section>
  )
}
