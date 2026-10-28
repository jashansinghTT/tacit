import { useEffect, useMemo, useRef, useState } from 'react'
import { Activity, Cpu, HardDrive, RefreshCw, Server } from 'lucide-react'
import { cn } from '@/lib/cn'
import { useBox } from '@/lib/api/queries'
import type { BoxChip, BoxStatus } from '@/lib/api'
import { fmtAgo, fmtInt, fmtMs } from '@/lib/format'
import { Page, PageHeader } from '@/components/layout/Page'
import { BackendBadge, Badge, ErrorState, Meter, Panel, Skeleton, Sparkline, Stat, StatusDot, Ticker, type Tone } from '@/components/ui'

/** Group names drift (gpt-oss-20b-fast, vision-cohost, …): match on what they start with. */
function groupInfo(group: string) {
  const g = group.toLowerCase()
  if (g.includes('vision')) return GROUP['tacit-vision']
  if (g.includes('speech')) return GROUP['cohost-speech']
  if (g.startsWith('gpt-oss') || g.includes('llm')) return GROUP['gpt-oss-20b']
  if (g.includes('gr00t') || g.includes('groot')) return GROUP.gr00t
  return GROUP[group]
}

const GROUP: Record<string, { label: string; kind: string }> = {
  'tacit-vision': { label: 'Vision cohost', kind: 'HaMeR · Gaze-LLE · RF-DETR · VGGT' },
  'cohost-speech': { label: 'Speech cohost', kind: 'Whisper · S2 Pro · Music 3' },
  'gpt-oss-20b': { label: 'Language model', kind: 'gpt-oss-20b, p150 profile' },
  gr00t: { label: 'Robot policy', kind: 'GR00T N1.7 3B' },
}

function chipTone(c: BoxChip): Tone {
  if (c.status === 'ok' && c.models.every((m) => m.healthy)) return 'ok'
  if (c.status === 'down' || c.models.every((m) => !m.healthy)) return 'fault'
  return 'warn'
}

/** p50 history per model, kept client-side from the 3 s poll (the API may also send history_ms). */
function useHistory(box: BoxStatus | undefined) {
  const hist = useRef(new Map<string, number[]>())
  const [, bump] = useState(0)
  useEffect(() => {
    if (!box) return
    for (const c of box.chips)
      for (const m of c.models) {
        const key = `${c.id}:${m.name}`
        const arr = m.history_ms?.slice(-40) ?? [...(hist.current.get(key) ?? []), m.p50_ms ?? 0].slice(-40)
        hist.current.set(key, arr)
      }
    bump((x) => x + 1)
  }, [box])
  return hist.current
}

function ChipMap({ box, selected, onSelect }: { box: BoxStatus; selected: number | null; onSelect: (id: number) => void }) {
  // Group chips by the board the backend reports (two p300c boards, two chips each).
  const boards = useMemo(() => {
    const byBoard = new Map<string, BoxChip[]>()
    box.chips.forEach((c, i) => {
      const key = /#\d+/.test(c.board) ? c.board : `${c.board} #${Math.floor(i / 2)}`
      byBoard.set(key, [...(byBoard.get(key) ?? []), c])
    })
    return [...byBoard.entries()]
  }, [box])
  return (
    <div className="rounded-2xl" data-tour="chip-map" data-testid="chip-map">
      <div className="grid gap-5 md:grid-cols-2 lg:gap-8">
        {boards.map(([board, chips]) => (
          <div key={board} className="flex flex-col rounded-2xl bg-ink-950 p-4 shadow-[inset_0_0_0_1px_var(--color-line-strong)] lg:p-5">
            <div className="mb-4 flex items-center justify-between">
              <span className="telemetry text-[10px] tracking-widest text-fg-subtle">{board.toUpperCase()}</span>
              <span className="telemetry text-[10px] text-fg-faint">PCIe</span>
            </div>
            <div className="grid flex-1 grid-cols-2 gap-3">
              {chips.map((c) => {
                const tone = chipTone(c)
                const active = selected === c.id
                const mem = c.memory ? c.memory.dram_gib / c.memory.dram_total_gib : 0
                return (
                  <button
                    key={c.id}
                    onClick={() => onSelect(c.id)}
                    data-testid={`chip-${c.id}`}
                    className={cn(
                      'flex min-h-44 flex-col rounded-lg bg-ink-850 p-4 text-left transition-shadow duration-200',
                      active ? 'shadow-[0_0_0_1px_var(--color-fg)]' : 'shadow-[0_0_0_1px_var(--color-line)] hover:shadow-[0_0_0_1px_var(--color-line-bright)]',
                    )}
                    aria-pressed={active}
                    aria-label={`Chip ${c.id}, ${groupInfo(c.group)?.label ?? c.group}`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="telemetry text-[10px] text-fg-faint">CHIP {c.id}</span>
                      <StatusDot tone={tone} />
                    </div>
                    <div className="mt-1.5 text-[13px] font-medium text-fg">{groupInfo(c.group)?.label ?? c.group}</div>
                    <div className="mt-4 space-y-1.5">
                      {c.models.map((m) => (
                        <div key={m.name} className="flex items-center justify-between gap-2 text-[11px]" title={m.busy ? `${m.name} is busy` : undefined}>
                          <span className="flex min-w-0 items-center gap-1.5">
                            <span className={cn('size-1 shrink-0 rounded-full', m.busy ? 'bg-warn' : m.healthy ? 'bg-ok' : 'bg-fault')} aria-hidden />
                            <span className="truncate text-fg-muted">{m.name}</span>
                          </span>
                          <span className="telemetry shrink-0 text-fg-faint">{fmtMs(m.p50_ms)}</span>
                        </div>
                      ))}
                    </div>
                    <div className="mt-auto pt-4">
                      <div className="h-0.5 overflow-hidden rounded-full bg-white/[0.06]" title={c.memory ? `DRAM ${c.memory.dram_gib.toFixed(1)} / ${c.memory.dram_total_gib.toFixed(0)} GiB` : undefined}>
                        <div className="h-full bg-fg/60" style={{ width: `${mem * 100}%` }} />
                      </div>
                    </div>
                  </button>
                )
              })}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

function ChipPanel({ c, hist, highlight, queue }: { c: BoxChip; hist: Map<string, number[]>; highlight: boolean; queue?: BoxStatus['speech_queue'] }) {
  const tone = chipTone(c)
  return (
    <section className={cn('min-w-0 border-t pt-6 transition-colors duration-300', highlight ? 'border-fg' : 'border-line-strong')} data-testid={`chip-panel-${c.id}`}>
      <header className="mb-3 flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="eyebrow">{`chip ${c.id} · ${c.board}`}</div>
          <h2 className="mt-2 flex items-center gap-3 text-[15px] font-medium tracking-[-0.01em] text-fg">
            {groupInfo(c.group)?.label ?? c.group}
            <span className="flex items-center gap-1.5 text-xs font-normal text-fg-muted">
              <StatusDot tone={tone} />
              <span>{c.status}</span>
            </span>
          </h2>
        </div>
        <span className="telemetry pt-0.5 text-[11px] text-fg-subtle">{c.group}</span>
      </header>
      <div className="divide-y divide-line">
        {c.models.map((m) => {
          const h = hist.get(`${c.id}:${m.name}`) ?? []
          return (
            <div key={m.name} className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-4 py-4" data-testid={`model-${m.name}`}>
              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  <StatusDot tone={m.busy ? 'warn' : m.healthy ? 'ok' : 'fault'} pulse={m.busy} />
                  <span className="truncate text-[13px] font-medium text-fg">{m.name}</span>
                  {m.busy && (
                    <Badge tone="warn" title="Its health check timed out while it was working; it answered within the last two minutes">
                      busy
                    </Badge>
                  )}
                  <BackendBadge backend={m.backend} model={m.name} chip={m.backend === 'cpu' ? null : c.id} />
                </div>
                <div className="telemetry mt-1 pl-4 text-[11px] text-fg-subtle">
                  {m.role} · :{m.port} · {fmtInt(m.calls)} calls{m.dram_gib != null && ` · ${m.dram_gib.toFixed(2)} GiB`}
                  {m.errors ? <span className="text-warn"> · {fmtInt(m.errors)} errors</span> : null}
                  {m.l1_kib != null && ` · L1 ${m.l1_kib} KiB`}
                </div>
              </div>
              <div className="flex items-center gap-4">
                <Sparkline data={h.length > 1 ? h : [m.p50_ms ?? 0, m.p50_ms ?? 0]} width={84} height={24} tone={m.healthy ? 'ion' : 'fault'} fill={false} />
                <div className="w-16 text-right">
                  <div className="telemetry text-sm text-fg">{fmtMs(m.p50_ms)}</div>
                  <div className="eyebrow text-[9px]">p50</div>
                </div>
              </div>
            </div>
          )
        })}
      </div>
      {queue && c.group.includes('speech') && (
        <div className="flex items-center justify-between gap-3 border-t border-line py-4 text-xs" data-testid="speech-queue">
          <span className="flex items-center gap-2 text-fg-muted">
            <StatusDot tone={queue.busy ? 'warn' : 'ok'} pulse={queue.busy} />
            Voice gate {queue.busy ? 'busy' : 'idle'}
          </span>
          <span className="telemetry flex gap-3 text-fg-subtle">
            <span title="live answers waiting for Whisper">listen {queue.listen}</span>
            <span title="coach and tutor speech waiting">interactive {queue.interactive}</span>
            <span title="narration and background work">batch {queue.batch}</span>
          </span>
        </div>
      )}
      {c.memory && (
        <div className="space-y-3 border-t border-line pt-4">
          <div>
            <div className="mb-1.5 flex justify-between text-[11px] text-fg-subtle">
              <span className="flex items-center gap-1.5">
                <HardDrive className="size-3" /> Device DRAM
              </span>
              <span className="telemetry">
                {c.memory.dram_gib.toFixed(1)} / {c.memory.dram_total_gib.toFixed(0)} GiB
              </span>
            </div>
            <Meter value={c.memory.dram_gib / c.memory.dram_total_gib} height={2} label={`chip ${c.id} DRAM`} />
          </div>
          {c.memory.l1_total_kib != null && c.memory.l1_used_kib != null && (
            <div>
              <div className="mb-1.5 flex justify-between text-[11px] text-fg-subtle">
                <span>L1 per core (cohost)</span>
                <span className="telemetry">
                  {c.memory.l1_used_kib} / {c.memory.l1_total_kib} KiB
                </span>
              </div>
              <Meter value={c.memory.l1_used_kib / c.memory.l1_total_kib} tone="neutral" height={2} label={`chip ${c.id} L1`} />
            </div>
          )}
        </div>
      )}
    </section>
  )
}

export default function BoxPage() {
  const box = useBox()
  const hist = useHistory(box.data)
  const [selected, setSelected] = useState<number | null>(null)
  const data = box.data
  const calls = data?.chips.flatMap((c) => c.models).reduce((s, m) => s + m.calls, 0) ?? 0
  const visionP50 = data?.chips.find((c) => c.group === 'tacit-vision')?.models.reduce((s, m) => s + (m.name === 'VGGT-1B' ? 0 : m.p50_ms ?? 0), 0)
  return (
    <Page testId="page-box" wide>
      <PageHeader
        eyebrow="Box"
        title="Nine models, four chips, one box"
        description="Live status of every model on the Tenstorrent Blackhole box: health, median latency, calls and device memory. Polled every 3 seconds."
        meta={
          data && (
            <span className="telemetry flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-fg-subtle">
              <span className="flex items-center gap-2 text-fg-muted">
                <span className="size-1.5 animate-pulse-dot rounded-full bg-ok" aria-hidden /> Live
              </span>
              <span className="flex items-center gap-1.5">
                <Server className="size-3.5 text-fg-faint" /> {data.host}
              </span>
              <span className="flex items-center gap-1.5">
                <RefreshCw className="size-3.5 text-fg-faint" /> updated {fmtAgo(data.updated_at)}
              </span>
            </span>
          )
        }
      />
      {box.isError && !data ? (
        <Panel>
          <ErrorState error={box.error} onRetry={() => box.refetch()} />
        </Panel>
      ) : !data ? (
        <div className="grid gap-4 lg:grid-cols-2">
          <Skeleton className="h-96" />
          <Skeleton className="h-96" />
        </div>
      ) : (
        <>
          <div className="mb-12 grid grid-cols-2 gap-x-8 gap-y-6 border-y border-line py-7 md:grid-cols-4">
            {[
              { label: 'Models healthy', value: `${data.totals.healthy} / ${data.totals.models}`, tone: data.totals.healthy === data.totals.models ? 'ok' : 'warn', icon: <Activity className="size-3" /> },
              { label: 'Chips', value: String(data.totals.chips), icon: <Cpu className="size-3" /> },
              { label: 'Calls served', value: calls, icon: null },
              { label: 'Vision frame (3 models)', value: visionP50 != null ? fmtMs(visionP50) : '–', icon: null },
            ].map((s) => (
              <div key={s.label}>
                <Stat label={s.label} icon={s.icon} tone={(s.tone as Tone) ?? 'neutral'} value={typeof s.value === 'number' ? <Ticker value={s.value} format={fmtInt} /> : s.value} />
              </div>
            ))}
          </div>
          <ChipMap box={data} selected={selected} onSelect={(id) => setSelected((s) => (s === id ? null : id))} />
          <div className="mt-20 grid items-start gap-x-14 gap-y-16 lg:grid-cols-2">
            {data.chips.map((c) => (
              <ChipPanel key={c.id} c={c} hist={hist} highlight={selected === c.id} queue={data.speech_queue} />
            ))}
          </div>
        </>
      )}
    </Page>
  )
}
