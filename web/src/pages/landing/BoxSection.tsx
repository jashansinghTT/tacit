import { Link } from 'react-router-dom'
import { ArrowRight } from 'lucide-react'
import { cn } from '@/lib/cn'
import { useBox } from '@/lib/api/queries'
import { fmtInt, fmtMs } from '@/lib/format'
import { Meter, Skeleton, StatusDot, Ticker } from '@/components/ui'

const GROUP_LABEL: Record<string, string> = {
  'tacit-vision': 'Vision',
  'cohost-speech': 'Speech',
  'gpt-oss-20b': 'Language',
  gr00t: 'Robot policy',
}

function groupLabel(group: string) {
  const g = group.toLowerCase()
  if (g.includes('vision')) return GROUP_LABEL['tacit-vision']
  if (g.includes('speech')) return GROUP_LABEL['cohost-speech']
  if (g.startsWith('gpt-oss') || g.includes('llm')) return GROUP_LABEL['gpt-oss-20b']
  if (g.includes('gr00t') || g.includes('groot')) return GROUP_LABEL.gr00t
  return GROUP_LABEL[group] ?? group
}

export function BoxSection() {
  const box = useBox()
  const data = box.data
  const calls = data?.chips.flatMap((c) => c.models).reduce((s, m) => s + m.calls, 0) ?? 0
  const stats = [
    { label: 'Models healthy', value: data ? `${data.totals.healthy}/${data.totals.models}` : null },
    { label: 'Chips', value: data ? String(data.totals.chips) : null },
    { label: 'Model calls', value: data ? calls : null },
    { label: 'Video sent out', value: '0 B' },
  ]
  return (
    <section className="relative border-t border-line" data-testid="landing-box">
      <div className="mx-auto max-w-[1440px] px-6 py-28 lg:px-10 lg:py-40">
        <div className="grid gap-12 lg:grid-cols-[minmax(0,6fr)_minmax(0,5fr)] lg:items-end">
          <div>
            <div className="eyebrow">The box</div>
            <h2 className="mt-6 text-[clamp(2.5rem,5.2vw,4.75rem)] leading-[1] font-medium tracking-[-0.045em] text-fg">
              <span className="block">Nine models, four chips,</span>
              <span className="block text-fg-subtle">one box.</span>
            </h2>
          </div>
          <div>
            <p className="max-w-md text-[17px] leading-relaxed text-fg-muted">
              Everything runs on a Tenstorrent Blackhole box inside the plant. Raw video never leaves it; only motion, gaze and text do. These numbers are live.
            </p>
            <Link to="/box" className="mt-6 inline-flex items-center gap-1.5 text-sm font-medium text-fg hover:text-white hover:underline">
              Open the box <ArrowRight className="size-4" />
            </Link>
          </div>
        </div>

        <dl className="mt-20 grid grid-cols-2 gap-x-6 gap-y-12 lg:grid-cols-4 lg:gap-x-8">
          {stats.map((s) => (
            <div key={s.label} className="border-l border-line pl-6">
              <dt className="eyebrow">{s.label}</dt>
              <dd className="telemetry mt-4 text-[clamp(2.25rem,3.6vw,3.25rem)] leading-none font-medium tracking-[-0.03em] text-fg">
                {s.value === null ? <Skeleton className="h-11 w-24" /> : typeof s.value === 'number' ? <Ticker value={s.value} format={fmtInt} /> : s.value}
              </dd>
            </div>
          ))}
        </dl>

        <div className="mt-20 grid gap-x-6 gap-y-14 md:grid-cols-2 lg:gap-x-8 xl:grid-cols-4">
          {(data?.chips ?? Array.from({ length: 4 }, () => null)).map((chip, i) => (
            <div key={chip?.id ?? i} className="border-l border-line pl-6">
              {chip ? (
                <>
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="telemetry text-[11px] text-fg-faint">
                        CHIP {chip.id} · {chip.board}
                      </div>
                      <div className="mt-2 text-lg font-medium tracking-[-0.02em] text-fg">{groupLabel(chip.group)}</div>
                    </div>
                    <StatusDot tone={chip.status === 'ok' ? 'ok' : chip.status === 'degraded' ? 'warn' : 'fault'} className="mt-1" />
                  </div>
                  <ul className="mt-6 space-y-2.5">
                    {chip.models.map((m) => (
                      <li key={m.name} className="flex items-center justify-between gap-2 text-[13px]">
                        <span className="flex min-w-0 items-center gap-2">
                          <span className={cn('size-1 shrink-0 rounded-full', m.healthy ? 'bg-ok' : 'bg-fault')} />
                          <span className="truncate text-fg-muted">{m.name}</span>
                        </span>
                        <span className="telemetry text-fg-subtle">{fmtMs(m.p50_ms)}</span>
                      </li>
                    ))}
                  </ul>
                  {chip.memory && (
                    <div className="mt-6">
                      <div className="mb-2 flex justify-between text-[11px] text-fg-faint">
                        <span>Device memory</span>
                        <span className="telemetry">
                          {chip.memory.dram_gib.toFixed(1)} / {chip.memory.dram_total_gib.toFixed(0)} GiB
                        </span>
                      </div>
                      <Meter value={chip.memory.dram_gib / chip.memory.dram_total_gib} height={2} label={`Chip ${chip.id} memory`} />
                    </div>
                  )}
                </>
              ) : (
                <div className="space-y-3">
                  <Skeleton className="h-9 w-40" />
                  <Skeleton className="h-4 w-full" />
                  <Skeleton className="h-4 w-5/6" />
                  <Skeleton className="h-4 w-4/6" />
                </div>
              )}
            </div>
          ))}
        </div>
        {box.isError && <p className="mt-4 text-sm text-fg-subtle">The box is not answering right now; live numbers appear when it is back.</p>}
      </div>
    </section>
  )
}
